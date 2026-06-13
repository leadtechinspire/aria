#!/usr/bin/env python3
"""
fleet_status.py — One-glance situational awareness for Aria.

Reports what the fleet currently is: agents, skills, tools, rules, scripts, the
active runtime + provider (and whether its API key is set), and any open tasks.
So Aria always knows the whole fleet before assigning work.

Usage:  python3 scripts/fleet_status.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import select_model as sm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _count(glob_pat, base=ROOT):
    return len(list(base.glob(glob_pat)))


def main() -> int:
    c = sm.cfgs()
    runtime = sm.resolve_runtime(None, c)
    rt = c["runtimes"]["runtimes"].get(runtime, {})
    provider = rt.get("provider", "none")

    agents = sorted(p.stem for p in (ROOT / ".cursor/agents").glob("*.md"))
    skills = sorted(p.name for p in (ROOT / ".cursor/skills").glob("*/"))
    rules = _count(".cursor/rules/*.mdc")
    scripts = _count("scripts/*.sh") + _count("scripts/*.py")
    import json
    mcp = json.loads((ROOT / ".cursor/mcp.json").read_text()).get("mcpServers", {})
    tasks = [p.name for p in (ROOT / ".project/tasks").glob("*/") if not p.name.startswith(".")]

    print("=== FLEET STATUS ===")
    print(f"Agents:  {len(agents)}")
    print(f"Skills:  {len(skills)}")
    print(f"Tools:   {len(mcp)} MCP server(s): {', '.join(sorted(mcp)) or '(none)'}")
    print(f"Rules:   {rules}    Scripts: {scripts}")
    print(f"Tasks:   {len(tasks)}: {', '.join(sorted(tasks)) or '(none)'}")
    print(f"\nActive runtime: {runtime}   provider: {provider}")
    if provider not in ("cursor", "none"):
        key = ((c['providers'].get('providers') or {}).get(provider) or {}).get('api_key_env')
        if key:
            print(f"API key {key}: {'set ✅' if os.environ.get(key) else 'NOT set ⚠ (export it to launch headlessly)'}")
    elif provider == "cursor":
        print("Cursor model ids: run scripts/setup_model_routing.sh / set CURSOR_MODEL_ID_*")
    print("\nModel plan: python3 scripts/plan_models.py")
    print("Capabilities are complete when every required role/skill/tool exists — "
          "create missing ones with new_agent.py / new_skill.py / add_tool.py (rule 20).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
