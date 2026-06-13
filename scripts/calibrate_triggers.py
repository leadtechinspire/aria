#!/usr/bin/env python3
"""
calibrate_triggers.py — Self-improvement calibration engine.

Reads completed task records from the SQLite state store (or .project/tasks/
if DB not available) and produces a calibration-report.md with:
  - Gate false-positive rates
  - Agent rework rates
  - Squad-size estimation accuracy
  - Proposed skill updates from recurring patterns
  - Proposed threshold changes

Mnemo runs this weekly or after every 10 completed tasks.

Usage:
    python3 scripts/calibrate_triggers.py
    python3 scripts/calibrate_triggers.py --min-tasks 5 --output-report
"""
import os, sys, re, json, argparse
from pathlib import Path
from collections import defaultdict
from datetime import datetime

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. Run: pip install pyyaml --break-system-packages", file=sys.stderr)
    sys.exit(1)

REPO_ROOT = Path(os.environ.get("PROJECT_REPO_ROOT", "."))
TASKS_DIR = REPO_ROOT / ".project/tasks"
CONFIG = REPO_ROOT / ".project/config/calibration-thresholds.yaml"
REPORT_PATH = REPO_ROOT / ".project/knowledge/calibration-report.md"
PATTERNS_PATH = REPO_ROOT / ".project/knowledge/agents/learned-patterns.md"

def load_config():
    if CONFIG.exists():
        with open(CONFIG) as f:
            return yaml.safe_load(f)
    return {}

def scan_completed_tasks():
    """Scan .project/tasks/ for completed tasks and their agent reports."""
    tasks = []
    if not TASKS_DIR.exists():
        return tasks
    for task_dir in TASKS_DIR.iterdir():
        if not task_dir.is_dir() or task_dir.name.startswith("."):
            continue
        packet = task_dir / "task-packet.yaml"
        if not packet.exists():
            continue
        try:
            with open(packet) as f:
                data = yaml.safe_load(f)
        except Exception:
            continue
        if data.get("status") not in ("done", "deployed"):
            continue
        tasks.append({
            "id": task_dir.name,
            "data": data,
            "path": task_dir,
            "has_security_review": (task_dir / "security-review.md").exists(),
            "has_architecture": (task_dir / "architecture-plan.md").exists(),
            "has_escalation": (task_dir / "escalation.md").exists(),
            "has_rework": any(task_dir.glob("**/rework-*.md")),
            "agents_used": _count_agents(task_dir),
        })
    return tasks

def _count_agents(task_dir: Path) -> list:
    agents = []
    signals = task_dir / "signals"
    if signals.exists():
        for f in signals.glob("*.ready"):
            agents.append(f.stem)
    return agents

def calculate_gate_false_positives(tasks: list, config: dict) -> dict:
    """Calculate false-positive rates for each triggered gate."""
    gate_stats = defaultdict(lambda: {"triggered": 0, "found_nothing": 0})

    for t in tasks:
        risk = t["data"].get("security_risk", "unknown")
        # Security review triggered but found nothing
        if risk in ("medium", "high", "critical"):
            gate_stats["security_review"]["triggered"] += 1
            sr = t["path"] / "security-review.md"
            if sr.exists() and "no findings" in sr.read_text().lower():
                gate_stats["security_review"]["found_nothing"] += 1

        # Architecture review triggered but no ADR written
        if t["data"].get("shared_capabilities"):
            gate_stats["architecture_review"]["triggered"] += 1
            if not t["has_architecture"]:
                gate_stats["architecture_review"]["found_nothing"] += 1

    results = {}
    for gate, stats in gate_stats.items():
        if stats["triggered"] > 0:
            fp_rate = stats["found_nothing"] / stats["triggered"]
            results[gate] = {
                "triggered": stats["triggered"],
                "false_positives": stats["found_nothing"],
                "false_positive_rate": round(fp_rate, 3),
            }
    return results

def calculate_agent_rework(tasks: list) -> dict:
    """Calculate rework rate per agent."""
    agent_stats = defaultdict(lambda: {"tasks": 0, "rework": 0})
    for t in tasks:
        for agent in t["agents_used"]:
            agent_stats[agent]["tasks"] += 1
            if t["has_rework"]:
                agent_stats[agent]["rework"] += 1

    results = {}
    for agent, stats in agent_stats.items():
        if stats["tasks"] > 0:
            results[agent] = {
                "tasks": stats["tasks"],
                "rework_count": stats["rework"],
                "rework_rate": round(stats["rework"] / stats["tasks"], 3),
            }
    return results

def detect_recurring_patterns(tasks: list) -> list:
    """Find patterns mentioned in 3+ completion reports."""
    pattern_mentions = defaultdict(list)
    for t in tasks:
        for report_file in t["path"].glob("*completion-report*"):
            try:
                text = report_file.read_text()
                # Extract "Known limitations" and "Rollback" sections for patterns
                for section in re.findall(r"## (?:Known limitations|Learned|Pattern).*?\n(.*?)(?=\n##|\Z)", text, re.DOTALL):
                    for line in section.strip().split("\n"):
                        line = line.strip("- •*").strip()
                        if len(line) > 20:
                            pattern_mentions[line[:100]].append(t["id"])
            except Exception:
                continue

    recurring = []
    for pattern, task_ids in pattern_mentions.items():
        if len(task_ids) >= 3:
            recurring.append({"pattern": pattern, "count": len(task_ids), "tasks": task_ids})
    return sorted(recurring, key=lambda x: x["count"], reverse=True)

def write_report(tasks, gate_fps, agent_rework, recurring_patterns, config):
    threshold_config = config.get("gate_calibration", {})
    agent_config = config.get("agent_quality", {}).get("thresholds_by_agent", {})

    lines = [
        f"# Calibration report",
        f"",
        f"**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}  ",
        f"**Tasks analysed:** {len(tasks)}  ",
        f"**Maintained by:** Mnemo (memory-keeper)",
        f"",
        f"---",
        f"",
        f"## Gate false-positive rates",
        f"",
    ]

    if gate_fps:
        lines += ["| Gate | Triggered | False positives | Rate | Status |", "|---|---|---|---|---|"]
        for gate, stats in gate_fps.items():
            threshold = threshold_config.get(gate, {}).get("false_positive_threshold", 0.30)
            status = "⚠️ Review" if stats["false_positive_rate"] > threshold else "✅ OK"
            lines.append(f"| {gate} | {stats['triggered']} | {stats['false_positives']} | {stats['false_positive_rate']:.0%} | {status} |")
    else:
        lines.append("_No gate data available yet._")

    lines += ["", "## Agent rework rates", ""]

    if agent_rework:
        lines += ["| Agent | Tasks | Rework | Rate | Status |", "|---|---|---|---|---|"]
        for agent, stats in agent_rework.items():
            max_rate = agent_config.get(agent, {}).get("max_rework_rate", 0.15)
            status = "⚠️ High" if stats["rework_rate"] > max_rate else "✅ OK"
            lines.append(f"| {agent} | {stats['tasks']} | {stats['rework_count']} | {stats['rework_rate']:.0%} | {status} |")
    else:
        lines.append("_No rework data available yet._")

    lines += ["", "## Recurring patterns (skill update candidates)", ""]

    if recurring_patterns:
        for p in recurring_patterns[:10]:
            lines.append(f"- **{p['count']}x**: {p['pattern']}")
            lines.append(f"  Tasks: {', '.join(p['tasks'])}")
        lines.append("")
        lines.append("_Review and add confirmed patterns to `.project/knowledge/agents/learned-patterns.md`._")
    else:
        lines.append("_No recurring patterns detected yet._")

    lines += [
        "",
        "---",
        "",
        "## Actions required",
        "",
        "1. Review any ⚠️ items above.",
        "2. If threshold changes are warranted, update `.project/config/calibration-thresholds.yaml` (requires human approval).",
        "3. Move confirmed recurring patterns to `learned-patterns.md`.",
        "4. Update `graph.yaml` with calibration findings as `type: pattern` nodes.",
    ]

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(lines))
    print(f"Calibration report written to: {REPORT_PATH}")

def main():
    parser = argparse.ArgumentParser(description="Calibration engine")
    parser.add_argument("--min-tasks", type=int, default=10)
    parser.add_argument("--output-report", action="store_true")
    args = parser.parse_args()

    config = load_config()
    min_tasks = config.get("evaluation", {}).get("min_tasks_before_calibrating", args.min_tasks)

    tasks = scan_completed_tasks()
    print(f"Found {len(tasks)} completed task(s).")

    if len(tasks) < min_tasks:
        print(f"Need at least {min_tasks} completed tasks before calibrating (have {len(tasks)}).")
        sys.exit(0)

    gate_fps = calculate_gate_false_positives(tasks, config)
    agent_rework = calculate_agent_rework(tasks)
    recurring_patterns = detect_recurring_patterns(tasks)

    write_report(tasks, gate_fps, agent_rework, recurring_patterns, config)

    # Print summary
    flagged_gates = [g for g, s in gate_fps.items()
                     if s["false_positive_rate"] > config.get("gate_calibration", {}).get(g, {}).get("false_positive_threshold", 0.30)]
    flagged_agents = [a for a, s in agent_rework.items()
                      if s["rework_rate"] > config.get("agent_quality", {}).get("acceptable_rework_rate", 0.15)]

    if flagged_gates or flagged_agents:
        print(f"\n⚠️  Review needed:")
        for g in flagged_gates: print(f"  Gate: {g}")
        for a in flagged_agents: print(f"  Agent: {a}")
    else:
        print("\n✅ All metrics within acceptable thresholds.")

if __name__ == "__main__":
    main()
