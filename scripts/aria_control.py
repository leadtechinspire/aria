#!/usr/bin/env python3
"""
aria_control.py — Aria's control plane CLI for Cursor agents.

Aria uses this to send control signals to running agent sessions mid-flight.
Agents poll their signal file (rule 19) and respond to commands.

Commands:
  message   — inject a message the agent must read and acknowledge
  redirect  — change the agent's scope or priority
  pause     — hold the agent at its next checkpoint
  stop      — terminate the agent's session (with optional work preservation)
  status    — read the current signal + heartbeat for an agent
  resume    — clear a pause signal and let the agent continue
  broadcast — send a command to all agents on a task simultaneously

Usage:
  python3 scripts/aria_control.py --task TASK-1001 --agent forge --message "Use FilterChip"
  python3 scripts/aria_control.py --task TASK-1001 --agent nova --pause --reason "Waiting on contract"
  python3 scripts/aria_control.py --task TASK-1001 --agent shift --stop --preserve-work
  python3 scripts/aria_control.py --task TASK-1001 --agent forge --status
  python3 scripts/aria_control.py --task TASK-1001 --all --stop --reason "Emergency"
  python3 scripts/aria_control.py --task TASK-1001 --list
"""
import os, sys, json, argparse
from pathlib import Path
from datetime import datetime, timezone

try:
    import yaml
except ImportError:
    # Fallback: simple YAML read/write without pyyaml
    yaml = None

REPO_ROOT = Path(os.environ.get("PROJECT_REPO_ROOT", "."))
TASKS_DIR = REPO_ROOT / ".project/tasks"

RED    = '\033[0;31m'
GREEN  = '\033[0;32m'
YELLOW = '\033[1;33m'
CYAN   = '\033[0;36m'
BOLD   = '\033[1m'
NC     = '\033[0m'

def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def err(msg):  print(f"{RED}[aria]  ERROR  {NC} {msg}", file=sys.stderr)
def ok(msg):   print(f"{GREEN}[aria]  OK     {NC} {msg}")
def info(msg): print(f"{CYAN}[aria]         {NC} {msg}")
def warn(msg): print(f"{YELLOW}[aria]  WARN   {NC} {msg}")

# ── Simple YAML-ish writer (no pyyaml dependency required) ────────────────────
def write_signal(path: Path, data: dict):
    """Write a signal file. Uses pyyaml if available, otherwise hand-crafted YAML."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if yaml:
        path.write_text(yaml.dump(data, default_flow_style=False, allow_unicode=True))
    else:
        lines = [f"# Agent control signal — written by aria_control.py\n"]
        for k, v in data.items():
            if v is None:
                lines.append(f"{k}: null\n")
            elif isinstance(v, bool):
                lines.append(f"{k}: {str(v).lower()}\n")
            elif isinstance(v, str) and ("\n" in v or ":" in v):
                lines.append(f'{k}: "{v}"\n')
            else:
                lines.append(f"{k}: {v}\n")
        path.write_text("".join(lines))

def read_signal(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        if yaml:
            return yaml.safe_load(path.read_text()) or {}
        # Simple key: value parser
        result = {}
        for line in path.read_text().splitlines():
            line = line.strip()
            if line.startswith("#") or ":" not in line:
                continue
            k, _, v = line.partition(":")
            result[k.strip()] = v.strip().strip('"')
        return result
    except Exception:
        return {}

def get_signal_path(task_id: str, agent_slug: str) -> Path:
    return TASKS_DIR / task_id / "signals" / "control" / f"{agent_slug}.signal"

def get_heartbeat_path(task_id: str, agent_slug: str) -> Path:
    return TASKS_DIR / task_id / "signals" / f"{agent_slug}.heartbeat"

def get_all_agents(task_id: str) -> list[str]:
    """Find all agents with signal files for a task."""
    control_dir = TASKS_DIR / task_id / "signals" / "control"
    if not control_dir.exists():
        return []
    return [f.stem for f in control_dir.glob("*.signal")]

def log_control_action(task_id: str, agent: str, command: str, detail: str):
    """Append to the task control log."""
    log = TASKS_DIR / task_id / "control-log.md"
    entry = f"| {now()} | aria | {agent} | {command} | {detail} |\n"
    if not log.exists():
        log.write_text("# Control log\n\n| Time | From | To | Command | Detail |\n|---|---|---|---|---|\n")
    with open(log, "a") as f:
        f.write(entry)

# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_message(task_id: str, agent: str, message: str):
    path = get_signal_path(task_id, agent)
    existing = read_signal(path)
    if existing.get("command") in ("stop", "pause"):
        warn(f"{agent} already has a '{existing['command']}' signal — message queued but won't be seen until resumed")

    write_signal(path, {
        "status": "message",
        "command": "message",
        "message": message,
        "from": "aria",
        "sent_at": now(),
        "acknowledged_at": None,
        "acknowledged_by": None,
        "action_taken": None,
    })
    ok(f"Message sent → {agent}: \"{message[:60]}{'…' if len(message)>60 else ''}\"")
    log_control_action(task_id, agent, "message", message[:80])


def cmd_redirect(task_id: str, agent: str, new_scope: str, reason: str = ""):
    path = get_signal_path(task_id, agent)
    write_signal(path, {
        "status": "redirect",
        "command": "redirect",
        "new_scope": new_scope,
        "reason": reason or "Scope updated by Aria",
        "from": "aria",
        "sent_at": now(),
        "acknowledged_at": None,
        "action_taken": None,
    })
    ok(f"Redirect sent → {agent}: \"{new_scope[:60]}\"")
    log_control_action(task_id, agent, "redirect", new_scope[:80])


def cmd_pause(task_id: str, agent: str, reason: str, resume_condition: str = ""):
    path = get_signal_path(task_id, agent)
    write_signal(path, {
        "status": "pause",
        "command": "pause",
        "reason": reason,
        "resume_condition": resume_condition or "Aria sends resume command",
        "from": "aria",
        "sent_at": now(),
        "acknowledged_at": None,
    })
    ok(f"Pause sent → {agent}: \"{reason[:60]}\"")
    log_control_action(task_id, agent, "pause", reason[:80])


def cmd_stop(task_id: str, agent: str, reason: str, preserve_work: bool = True):
    path = get_signal_path(task_id, agent)
    write_signal(path, {
        "status": "stop",
        "command": "stop",
        "reason": reason,
        "preserve_work": preserve_work,
        "from": "aria",
        "sent_at": now(),
        "acknowledged_at": None,
        "action_taken": None,
    })
    ok(f"STOP sent → {agent}: \"{reason[:60]}\" (preserve_work={preserve_work})")
    log_control_action(task_id, agent, "stop", f"preserve={preserve_work} | {reason[:60]}")


def cmd_resume(task_id: str, agent: str):
    path = get_signal_path(task_id, agent)
    existing = read_signal(path)
    prev_cmd = existing.get("command", "none")
    write_signal(path, {
        "status": "ready",
        "command": "none",
        "resumed_from": prev_cmd,
        "from": "aria",
        "sent_at": now(),
    })
    ok(f"Resume sent → {agent} (was: {prev_cmd})")
    log_control_action(task_id, agent, "resume", f"cleared {prev_cmd}")


def cmd_status(task_id: str, agent: str):
    signal_path = get_signal_path(task_id, agent)
    hb_path = get_heartbeat_path(task_id, agent)

    print(f"\n{BOLD}── {agent} / {task_id} ─────────────────────────────────────{NC}")

    if signal_path.exists():
        sig = read_signal(signal_path)
        print(f"  Signal     : {sig.get('command','none').upper()}")
        print(f"  Status     : {sig.get('status','unknown')}")
        if sig.get("message"):   print(f"  Message    : {sig['message'][:80]}")
        if sig.get("reason"):    print(f"  Reason     : {sig['reason'][:80]}")
        if sig.get("sent_at"):   print(f"  Sent       : {sig['sent_at']}")
        if sig.get("acknowledged_at"):
            print(f"  Ack'd      : {sig['acknowledged_at']} by {sig.get('acknowledged_by','?')}")
            print(f"  Action     : {sig.get('action_taken','—')[:80]}")
        else:
            warn("  NOT YET ACKNOWLEDGED by agent")
    else:
        warn(f"  No signal file at: {signal_path}")

    if hb_path.exists():
        last = hb_path.read_text().strip().splitlines()
        last_hb = last[-1] if last else "(empty)"
        print(f"  Heartbeat  : {last_hb[:100]}")
    else:
        warn("  No heartbeat file")

    print()


def cmd_list(task_id: str):
    agents = get_all_agents(task_id)
    hb_dir = TASKS_DIR / task_id / "signals"

    print(f"\n{BOLD}── Agents on {task_id} ───────────────────────────────────{NC}")
    if not agents:
        warn("No agents found (no signal files)")
        return

    for agent in sorted(agents):
        sig = read_signal(get_signal_path(task_id, agent))
        hb_path = get_heartbeat_path(task_id, agent)
        hb = "(no heartbeat)"
        if hb_path.exists():
            lines = hb_path.read_text().strip().splitlines()
            hb = lines[-1][:60] if lines else "(empty)"

        cmd = sig.get("command", "none")
        ack = "✓" if sig.get("acknowledged_at") else ("—" if cmd == "none" else "⏳")
        color = GREEN if cmd == "none" else (RED if cmd == "stop" else YELLOW)
        print(f"  {color}{agent:<32}{NC} [{cmd:<9}] {ack}  {hb}")
    print()


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Aria control plane — send signals to running Cursor agents",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 scripts/aria_control.py --task TASK-1001 --agent forge --message "Use FilterChip not custom"
  python3 scripts/aria_control.py --task TASK-1001 --agent nova --pause --reason "Waiting on contract"
  python3 scripts/aria_control.py --task TASK-1001 --agent shift --redirect "Focus on additive migration only"
  python3 scripts/aria_control.py --task TASK-1001 --agent bridge --stop --reason "Conflict detected" --preserve-work
  python3 scripts/aria_control.py --task TASK-1001 --agent forge --resume
  python3 scripts/aria_control.py --task TASK-1001 --agent nova --status
  python3 scripts/aria_control.py --task TASK-1001 --list
  python3 scripts/aria_control.py --task TASK-1001 --all --stop --reason "Production incident"
        """
    )

    parser.add_argument("--task",          required=True, help="Task ID (e.g. TASK-1001)")
    parser.add_argument("--agent",         help="Agent slug (e.g. backend-lead, forge)")
    parser.add_argument("--all",           action="store_true", help="Apply command to all agents on the task")
    parser.add_argument("--list",          action="store_true", help="List all agents and their signal status")
    parser.add_argument("--status",        action="store_true", help="Show signal and heartbeat for agent")

    # Commands
    parser.add_argument("--message",       help="Send a message the agent must read and acknowledge")
    parser.add_argument("--redirect",      help="Redirect agent to new scope/priority")
    parser.add_argument("--pause",         action="store_true", help="Pause agent at next checkpoint")
    parser.add_argument("--stop",          action="store_true", help="Stop agent session")
    parser.add_argument("--resume",        action="store_true", help="Resume a paused agent")

    # Options
    parser.add_argument("--reason",        default="", help="Reason for pause/stop/redirect")
    parser.add_argument("--resume-condition", default="", help="Condition for agent to check before resuming")
    parser.add_argument("--preserve-work", action="store_true", default=True, help="Preserve work on stop (default: true)")
    parser.add_argument("--discard-work",  action="store_true", help="Discard work on stop")

    args = parser.parse_args()

    task_id = args.task
    task_dir = TASKS_DIR / task_id
    if not task_dir.exists():
        err(f"Task directory not found: {task_dir}")
        sys.exit(1)

    # --list
    if args.list:
        cmd_list(task_id)
        return

    # Resolve target agents
    if args.all:
        targets = get_all_agents(task_id)
        if not targets:
            err("No agents found for this task. Have you run warm_start_agent.sh?")
            sys.exit(1)
        info(f"Broadcasting to {len(targets)} agents: {', '.join(targets)}")
    elif args.agent:
        targets = [args.agent]
    else:
        err("Specify --agent <slug> or --all")
        sys.exit(1)

    preserve = not args.discard_work

    for agent in targets:
        if args.status:
            cmd_status(task_id, agent)
        elif args.message:
            cmd_message(task_id, agent, args.message)
        elif args.redirect:
            cmd_redirect(task_id, agent, args.redirect, args.reason)
        elif args.pause:
            cmd_pause(task_id, agent, args.reason or "Paused by Aria", args.resume_condition)
        elif args.stop:
            cmd_stop(task_id, agent, args.reason or "Stopped by Aria", preserve)
        elif args.resume:
            cmd_resume(task_id, agent)
        else:
            err("No command specified. Use --message, --redirect, --pause, --stop, --resume, --status, or --list")
            parser.print_help()
            sys.exit(1)


if __name__ == "__main__":
    main()
