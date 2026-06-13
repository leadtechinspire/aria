#!/usr/bin/env python3
"""
dashboard_api.py — Live dashboard API server.

Serves JSON data for the dashboard on http://localhost:7432
The dashboard polls these endpoints every 10 seconds.

Endpoints:
  GET /api/agents       — all agents with status, runtime, token estimates
  GET /api/tasks        — pipeline tasks (active, recent)
  GET /api/memory       — knowledge graph summary + recent decisions
  GET /api/code-graph   — full code dependency graph (for D3.js)
  GET /api/metrics      — overall system metrics
  GET /api/health       — liveness check
  POST /api/agent-event — receive agent state updates (from agent containers)

Usage:
    python3 scripts/dashboard_api.py              # default port 7432
    python3 scripts/dashboard_api.py --port 8080
    PROJECT_REPO_ROOT=/path/to/your-repo python3 scripts/dashboard_api.py
"""
import json, os, sys, time, argparse, sqlite3, threading
from pathlib import Path
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from collections import defaultdict

REPO_ROOT = Path(os.environ.get("PROJECT_REPO_ROOT", "."))
DB_PATH   = Path(os.environ.get("DATABASE_PATH", "/data/agent-tasks.db"))
TASKS_DIR = REPO_ROOT / ".project/tasks"
KNOWLEDGE_DIR = REPO_ROOT / ".project/knowledge"
GRAPH_FILE = REPO_ROOT / ".project/knowledge/code-graph/graph.json"
AGENTS_DIR = REPO_ROOT / ".cursor/agents"

# In-memory agent state store (updated via POST /api/agent-event)
_agent_state: dict = {}
_agent_state_lock = threading.Lock()

# ── Agent definitions (from .cursor/agents/) ─────────────────────────────────
AGENT_ROSTER = {
    "aria":          {"name": "Aria",   "role": "Chief Orchestrator",        "model": "opus",    "color": "#6366f1"},
    "portfolio-product-director":  {"name": "Vera",   "role": "Product Director",           "model": "opus",    "color": "#8b5cf6"},
    "human-liaison":               {"name": "Sage",   "role": "Human Liaison",              "model": "sonnet",  "color": "#a78bfa"},
    "memory-keeper":               {"name": "Mnemo",  "role": "Memory Keeper",              "model": "sonnet",  "color": "#7c3aed"},
    "chief-solution-architect":    {"name": "Atlas",  "role": "Solution Architect",         "model": "opus",    "color": "#2563eb"},
    "identity-rbac-architect":     {"name": "Cipher", "role": "RBAC Architect",             "model": "opus",    "color": "#1d4ed8"},
    "data-architect":              {"name": "Nexus",  "role": "Data Architect",             "model": "opus",    "color": "#1e40af"},
    "ux-design-architect":         {"name": "Canvas", "role": "UX Architect",               "model": "opus",    "color": "#0891b2"},
    "frontend-lead":               {"name": "Nova",   "role": "Frontend Lead",              "model": "opus",    "color": "#059669"},
    "elite-frontend-experience":   {"name": "Lumis",  "role": "Elite Frontend",             "model": "opus",    "color": "#10b981"},
    "elite-homepage-design":       {"name": "Apex",   "role": "Homepage Design",            "model": "opus",    "color": "#34d399"},
    "frontend-worker":             {"name": "Pixel",  "role": "Frontend Worker",            "model": "composer","color": "#6ee7b7"},
    "backend-lead":                {"name": "Forge",  "role": "Backend Lead",               "model": "gpt",     "color": "#d97706"},
    "platform-engineer":           {"name": "Bedrock","role": "Platform Engineer",          "model": "gpt",     "color": "#b45309"},
    "database-migration-engineer": {"name": "Shift",  "role": "DB Migration",               "model": "gpt",     "color": "#92400e"},
    "integration-manager":         {"name": "Bridge", "role": "Integration Manager",        "model": "gpt",     "color": "#78350f"},
    "infrastructure-sre":          {"name": "Anchor", "role": "Infrastructure SRE",         "model": "gpt",     "color": "#dc2626"},
    "performance-engineer":        {"name": "Blaze",  "role": "Performance Engineer",       "model": "gpt",     "color": "#ef4444"},
    "qa-lead":                     {"name": "Scout",  "role": "QA Lead",                    "model": "gemini",  "color": "#16a34a"},
    "browser-exploration-qa":      {"name": "Rover",  "role": "Browser Exploration",        "model": "gemini",  "color": "#15803d"},
    "rbac-persona-qa":             {"name": "Prism",  "role": "RBAC Persona QA",            "model": "gemini",  "color": "#166534"},
    "visual-accessibility-qa":     {"name": "Lens",   "role": "Visual & A11y QA",           "model": "gemini",  "color": "#14532d"},
    "security-reviewer":           {"name": "Shield", "role": "Security Reviewer",          "model": "opus",    "color": "#dc2626"},
    "release-manager":             {"name": "Helm",   "role": "Release Manager",            "model": "gpt",     "color": "#9f1239"},
    "seo-director":                {"name": "Beacon", "role": "SEO Director",               "model": "sonnet",  "color": "#c2410c"},
    "technical-seo":               {"name": "Trace",  "role": "Technical SEO",              "model": "gpt",     "color": "#ea580c"},
    "content-strategist":          {"name": "Quill",  "role": "Content Strategist",         "model": "sonnet",  "color": "#d97706"},
    "market-researcher":           {"name": "Pulse",  "role": "Market Researcher",          "model": "gemini",  "color": "#a16207"},
    "ai-visibility":               {"name": "Signal", "role": "AI Visibility",              "model": "gemini",  "color": "#854d0e"},
    "documentation-agent":         {"name": "Scribe", "role": "Documentation",              "model": "sonnet",  "color": "#92400e"},
}

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

# ── Data readers ──────────────────────────────────────────────────────────────
def read_tasks_from_files() -> list:
    tasks = []
    if not TASKS_DIR.exists():
        return tasks
    for task_dir in sorted(TASKS_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
        if not task_dir.is_dir() or task_dir.name.startswith("."):
            continue
        packet = task_dir / "task-packet.yaml"
        if not packet.exists():
            continue
        try:
            import re
            text = packet.read_text()
            def yval(key):
                m = re.search(rf"^{key}:\s*(.+)$", text, re.MULTILINE)
                return m.group(1).strip().strip('"\'') if m else None

            task = {
                "id": yval("task_id") or task_dir.name,
                "title": yval("title") or task_dir.name,
                "status": yval("status") or "unknown",
                "risk": yval("risk") or yval("security_risk") or "medium",
                "has_escalation": (task_dir / "escalation.md").exists(),
                "has_security_review": (task_dir / "security-review.md").exists(),
                "has_orchestration_plan": (task_dir / "orchestration-plan.md").exists(),
                "agents_ready": [f.stem for f in (task_dir / "signals").glob("*.ready")] if (task_dir / "signals").exists() else [],
                "agents_blocked": [f.stem.replace(".blocked","") for f in (task_dir / "signals").glob("*.blocked")] if (task_dir / "signals").exists() else [],
                "last_updated": datetime.fromtimestamp(packet.stat().st_mtime, tz=timezone.utc).isoformat(),
            }
            tasks.append(task)
        except Exception:
            continue
    return tasks[:20]  # return 20 most recent


def read_agents_state() -> list:
    with _agent_state_lock:
        state_copy = dict(_agent_state)

    agents = []
    for slug, info in AGENT_ROSTER.items():
        live = state_copy.get(slug, {})
        agents.append({
            "slug": slug,
            "name": info["name"],
            "role": info["role"],
            "model": info["model"],
            "color": info["color"],
            "status": live.get("status", "idle"),
            "task_id": live.get("task_id"),
            "current_action": live.get("current_action"),
            "started_at": live.get("started_at"),
            "runtime_seconds": live.get("runtime_seconds", 0),
            "tokens_in": live.get("tokens_in", 0),
            "tokens_out": live.get("tokens_out", 0),
            "tokens_total": live.get("tokens_total", 0),
            "last_seen": live.get("last_seen"),
        })
    return agents


def read_memory_summary() -> dict:
    summary = {
        "graph_nodes": 0,
        "graph_edges": 0,
        "products": [],
        "recent_decisions": [],
        "learned_patterns": [],
        "task_summaries": [],
        "last_updated": None,
    }

    graph_file = KNOWLEDGE_DIR / "graph.yaml"
    if graph_file.exists():
        import re
        text = graph_file.read_text()
        m = re.search(r"node_count:\s*(\d+)", text)
        if m: summary["graph_nodes"] = int(m.group(1))
        m = re.search(r"last_updated:\s*(.+)", text)
        if m: summary["last_updated"] = m.group(1).strip()

    decisions_dir = KNOWLEDGE_DIR / "tasks/decisions"
    if decisions_dir.exists():
        for f in sorted(decisions_dir.glob("*.yaml"), key=lambda p: p.stat().st_mtime, reverse=True)[:5]:
            try:
                import re
                text = f.read_text()
                def yval(key):
                    m = re.search(rf"^{key}:\s*(.+)$", text, re.MULTILINE)
                    return m.group(1).strip().strip('"\'') if m else None
                summary["recent_decisions"].append({
                    "id": yval("decision_id"),
                    "question": yval("question"),
                    "answer": yval("answer"),
                    "task": yval("task"),
                    "date": yval("date"),
                })
            except Exception:
                continue

    patterns_file = KNOWLEDGE_DIR / "agents/learned-patterns.md"
    if patterns_file.exists():
        import re
        text = patterns_file.read_text()
        patterns = re.findall(r"### (.+?)\n\*\*Discovered by:\*\* (.+?)\n", text)
        summary["learned_patterns"] = [{"title": t, "agent": a} for t, a in patterns[:10]]

    summaries_dir = KNOWLEDGE_DIR / "tasks/completed-summaries"
    if summaries_dir.exists():
        for f in sorted(summaries_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[:5]:
            summary["task_summaries"].append({
                "task_id": f.stem,
                "preview": f.read_text()[:200].strip(),
            })

    products_dir = KNOWLEDGE_DIR / "products"
    if products_dir.exists():
        summary["products"] = [f.stem for f in products_dir.glob("*.md")]

    return summary


def read_code_graph() -> dict:
    if GRAPH_FILE.exists():
        try:
            data = json.loads(GRAPH_FILE.read_text())
            # Limit to 2000 nodes for dashboard performance
            nodes = data.get("nodes", [])
            edges = data.get("edges", [])
            if len(nodes) > 2000:
                # Prioritize: files, api routes, then functions
                priority = {"file": 0, "api_route": 1, "api_call": 2, "class": 3, "function": 4, "component": 4, "package": 5}
                nodes.sort(key=lambda n: priority.get(n["type"], 9))
                keep_ids = {n["id"] for n in nodes[:2000]}
                nodes = nodes[:2000]
                edges = [e for e in edges if e["source"] in keep_ids and e["target"] in keep_ids]
            return {
                "nodes": nodes,
                "edges": edges,
                "meta": data.get("meta", {}),
            }
        except Exception as e:
            return {"nodes": [], "edges": [], "meta": {"error": str(e)}}
    return {
        "nodes": [],
        "edges": [],
        "meta": {"status": "not_built", "message": "Run: python3 scripts/build_code_graph.py"},
    }


def read_metrics() -> dict:
    tasks = read_tasks_from_files()
    status_counts = defaultdict(int)
    for t in tasks:
        status_counts[t["status"]] += 1

    graph_meta = {}
    meta_file = REPO_ROOT / ".project/knowledge/code-graph/meta.json"
    if meta_file.exists():
        try:
            graph_meta = json.loads(meta_file.read_text())
        except Exception:
            pass

    with _agent_state_lock:
        active_agents = sum(1 for s in _agent_state.values() if s.get("status") == "running")
        total_tokens = sum(s.get("tokens_total", 0) for s in _agent_state.values())

    return {
        "timestamp": now_iso(),
        "tasks": dict(status_counts),
        "active_agents": active_agents,
        "total_tokens_consumed": total_tokens,
        "code_graph": graph_meta,
        "knowledge_files": len(list(KNOWLEDGE_DIR.rglob("*.md"))) if KNOWLEDGE_DIR.exists() else 0,
    }


# ── HTTP handler ──────────────────────────────────────────────────────────────
class DashboardHandler(BaseHTTPRequestHandler):

    def _respond(self, data: dict | list, status: int = 200):
        body = json.dumps(data, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        routes = {
            "/api/health":     lambda: {"status": "ok", "timestamp": now_iso()},
            "/api/agents":     read_agents_state,
            "/api/tasks":      read_tasks_from_files,
            "/api/memory":     read_memory_summary,
            "/api/code-graph": read_code_graph,
            "/api/metrics":    read_metrics,
        }

        if path in routes:
            try:
                data = routes[path]()
                self._respond(data)
            except Exception as e:
                self._respond({"error": str(e)}, 500)
        else:
            self._respond({"error": f"Unknown endpoint: {path}"}, 404)

    def do_POST(self):
        if self.path == "/api/agent-event":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                event = json.loads(body)
                slug = event.get("agent_slug")
                if slug:
                    with _agent_state_lock:
                        current = _agent_state.get(slug, {})
                        current.update({k: v for k, v in event.items() if k != "agent_slug"})
                        current["last_seen"] = now_iso()
                        if current.get("status") == "running" and not current.get("started_at"):
                            current["started_at"] = now_iso()
                        _agent_state[slug] = current
                self._respond({"ok": True})
            except Exception as e:
                self._respond({"error": str(e)}, 400)
        else:
            self._respond({"error": "Unknown POST endpoint"}, 404)

    def log_message(self, fmt, *args):
        # Suppress noisy access logs; only log errors
        if str(args[1]) not in ("200", "204"):
            print(f"[api] {fmt % args}")


def main():
    parser = argparse.ArgumentParser(description="Dashboard API server")
    parser.add_argument("--port", type=int, default=7432)
    parser.add_argument("--host", default="0.0.0.0")
    args = parser.parse_args()

    server = HTTPServer((args.host, args.port), DashboardHandler)
    print(f"\n[api] Dashboard API running on http://localhost:{args.port}")
    print(f"[api] Repo root : {REPO_ROOT}")
    print(f"[api] Endpoints : /api/agents  /api/tasks  /api/memory  /api/code-graph  /api/metrics")
    print(f"[api] Dashboard : open .project/dashboard/index.html in your browser\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[api] Stopped.")

if __name__ == "__main__":
    main()
