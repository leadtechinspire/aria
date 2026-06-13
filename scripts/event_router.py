#!/usr/bin/env python3
"""
event_router.py — Autonomous event-to-task converter.

Receives an event payload (JSON via stdin or --payload flag), matches it
against .project/config/event-triggers.yaml, and writes a task packet to
.project/tasks/AUTO-<timestamp>-<slug>/ if the trigger conditions are met.

Also writes .project/tasks/pending-triage.signal so the next Aria session
picks up the new task automatically.

Usage:
    echo '{"type":"ci_failure","branch":"feature/TASK-123","workflow_name":"CI","status":"failed"}' \
        | python3 scripts/event_router.py

    python3 scripts/event_router.py --payload '{"type":"dependency_vulnerability",...}'
    python3 scripts/event_router.py --file event.json

Environment:
    EVENT_ROUTER_DRY_RUN=true   Log only, don't write files.
    PROJECT_REPO_ROOT             Override repo root (default: cwd).
"""
import json
import os
import sys
import argparse
import datetime
import re
import time
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. Run: pip install pyyaml --break-system-packages", file=sys.stderr)
    sys.exit(1)

# ── Config ────────────────────────────────────────────────────────────────────

REPO_ROOT = Path(os.environ.get("PROJECT_REPO_ROOT", "."))
TRIGGERS_FILE = REPO_ROOT / ".project/config/event-triggers.yaml"
TASKS_DIR = REPO_ROOT / ".project/tasks"
DRY_RUN = os.environ.get("EVENT_ROUTER_DRY_RUN", "").lower() == "true"

# ── Helpers ───────────────────────────────────────────────────────────────────

def load_triggers():
    with open(TRIGGERS_FILE) as f:
        return yaml.safe_load(f)

def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]

def task_id() -> str:
    ts = datetime.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    return f"AUTO-{ts}"

def check_cooldown(trigger_name: str, cooldown_minutes: int) -> bool:
    """Returns True if cooldown has passed (safe to create task)."""
    marker = TASKS_DIR / f".cooldown-{trigger_name}"
    if marker.exists():
        elapsed = time.time() - marker.stat().st_mtime
        if elapsed < cooldown_minutes * 60:
            remaining = int((cooldown_minutes * 60 - elapsed) / 60)
            print(f"  [cooldown] {trigger_name} — {remaining}m remaining, skipping.")
            return False
    return True

def stamp_cooldown(trigger_name: str):
    marker = TASKS_DIR / f".cooldown-{trigger_name}"
    marker.touch()

def match_trigger(event: dict, trigger_name: str, trigger: dict) -> bool:
    """Returns True if the event matches the trigger's condition."""
    if event.get("type") != trigger_name:
        return False
    condition = trigger.get("condition", {})
    for key, expected in condition.items():
        actual = event.get(key)
        if actual is None:
            return False
        if isinstance(expected, list):
            if actual not in expected:
                return False
        elif isinstance(expected, str) and expected.startswith("^"):
            if not re.match(expected, str(actual)):
                return False
        elif actual != expected:
            return False
    return True

def resolve_agent(event: dict, auto_assign: list) -> str:
    """Pick the first matching agent from the auto_assign list."""
    for rule in auto_assign:
        pattern = rule.get("pattern", ".*")
        # Match pattern against all string values in the event
        for v in event.values():
            if isinstance(v, str) and re.search(pattern, v, re.IGNORECASE):
                return rule["agent"]
    # Fallback: last entry
    return auto_assign[-1]["agent"] if auto_assign else "aria"

def render_title(template: str, event: dict) -> str:
    for k, v in event.items():
        template = template.replace(f"{{{k}}}", str(v))
    return template

def write_task_packet(tid: str, title: str, trigger: dict, event: dict):
    task_dir = TASKS_DIR / tid
    task_dir.mkdir(parents=True, exist_ok=True)
    (task_dir / "evidence").mkdir(exist_ok=True)

    agent = resolve_agent(event, trigger["task"].get("auto_assign", []))
    risk = trigger["task"].get("risk", "medium")
    security_gates = trigger["task"].get("security_gates", False)
    mandatory_approval = trigger["task"].get("mandatory_human_approval", False)

    attach_keys = trigger["task"].get("attach", [])
    source_material = []
    for k in attach_keys:
        if k in event:
            source_material.append(f"  - {k}: {event[k]}")

    packet = f"""task_id: {tid}
title: "{title}"
status: new
requester: event_router
trigger_type: {event.get('type', 'unknown')}

problem_statement: >-
  Automatically generated from event: {event.get('type', 'unknown')}.
  {title}. Assign to {agent} for triage and resolution.

products: []
shared_capabilities: []
personas: []

acceptance_criteria:
  - Root cause identified and documented.
  - Resolution applied and verified.
  - Completion report filed.

permission_requirements: []
data_impact: unknown
migration_impact: unknown
seo_impact: none
security_risk: {risk}
mandatory_human_approval: {str(mandatory_approval).lower()}

source_material:
{chr(10).join(source_material) if source_material else "  []"}

auto_assigned_to: {agent}
out_of_scope: []
human_decisions_required: []

# Raw event payload (for agent reference)
_event_payload:
  {json.dumps(event, indent=2).replace(chr(10), chr(10) + "  ")}
"""
    packet_path = task_dir / "task-packet.yaml"
    if DRY_RUN:
        print(f"  [dry-run] Would write: {packet_path}")
        print(packet)
    else:
        packet_path.write_text(packet)
        print(f"  [created] {packet_path}")

def write_triage_signal(tid: str):
    signal = TASKS_DIR / "pending-triage.signal"
    existing = signal.read_text().strip() if signal.exists() else ""
    entries = [e for e in existing.split("\n") if e.strip()]
    entries.append(tid)
    content = "\n".join(entries) + "\n"
    if DRY_RUN:
        print(f"  [dry-run] Would append {tid} to pending-triage.signal")
    else:
        signal.write_text(content)
        print(f"  [signal] {tid} added to pending-triage.signal")

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Event router")
    parser.add_argument("--payload", help="JSON event payload string")
    parser.add_argument("--file", help="Path to JSON event file")
    args = parser.parse_args()

    if args.payload:
        event = json.loads(args.payload)
    elif args.file:
        event = json.loads(Path(args.file).read_text())
    elif not sys.stdin.isatty():
        event = json.loads(sys.stdin.read())
    else:
        print("ERROR: Provide event via --payload, --file, or stdin.", file=sys.stderr)
        sys.exit(1)

    if not TRIGGERS_FILE.exists():
        print(f"ERROR: {TRIGGERS_FILE} not found. Run from the repo root.", file=sys.stderr)
        sys.exit(1)

    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    config = load_triggers()
    triggers = config.get("triggers", {})

    event_type = event.get("type")
    if not event_type:
        print("ERROR: Event payload must include 'type' field.", file=sys.stderr)
        sys.exit(1)

    trigger = triggers.get(event_type)
    if not trigger:
        print(f"  [skip] No trigger defined for event type: {event_type}")
        sys.exit(0)

    if not match_trigger(event, event_type, trigger):
        print(f"  [skip] Event did not match trigger conditions for: {event_type}")
        sys.exit(0)

    cooldown = trigger.get("cooldown_minutes", 0)
    if not check_cooldown(event_type, cooldown):
        sys.exit(0)

    tid = task_id()
    title_tpl = trigger["task"].get("title_template", f"Auto-task: {event_type}")
    title = render_title(title_tpl, event)

    print(f"\nMatched trigger: {event_type}")
    print(f"Task ID        : {tid}")
    print(f"Title          : {title}")
    print(f"Dry run        : {DRY_RUN}\n")

    write_task_packet(tid, title, trigger, event)
    write_triage_signal(tid)

    if not DRY_RUN:
        stamp_cooldown(event_type)
        print(f"\nDone. Aria will pick up {tid} on next session start.")

if __name__ == "__main__":
    main()
