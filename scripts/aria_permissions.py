#!/usr/bin/env python3
"""
aria_permissions.py — Aria reviews and decides agent permission requests (rule 20).

Agents file requests with scripts/request_permission.sh. Only Aria runs this to
grant or deny. Default posture is deny: an agent proceeds only after its request
shows status 'granted'. Every decision is appended to the task's permission ledger.

Usage:
  python3 scripts/aria_permissions.py --task <TASK-ID> --list
  python3 scripts/aria_permissions.py --task <TASK-ID> --grant <request-id> [--note "..."]
  python3 scripts/aria_permissions.py --task <TASK-ID> --deny  <request-id> [--note "..."]
"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECIDER = "Aria (orchestrator)"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(path: Path) -> dict:
    data = {}
    for line in path.read_text().splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            data[k.strip()] = v.strip()
    return data


def _write(path: Path, data: dict) -> None:
    order = ["id", "agent", "permission", "reason", "status",
             "requested_at", "decided_by", "decided_at", "note"]
    keys = order + [k for k in data if k not in order]
    path.write_text("\n".join(f"{k}: {data.get(k, '')}" for k in keys) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="Aria's permission decisions.")
    ap.add_argument("--task", required=True, help="Task ID, e.g. TASK-1001")
    ap.add_argument("--list", action="store_true", help="List all requests")
    ap.add_argument("--grant", metavar="REQUEST_ID", help="Grant a request")
    ap.add_argument("--deny", metavar="REQUEST_ID", help="Deny a request")
    ap.add_argument("--note", default="", help="Decision note (recorded in the ledger)")
    args = ap.parse_args()

    perm_dir = ROOT / ".project" / "tasks" / args.task / "permissions"
    if not perm_dir.exists():
        print(f"No permission requests for {args.task} ({perm_dir} does not exist).")
        return 0 if args.list else 1

    if args.list or (not args.grant and not args.deny):
        reqs = sorted(perm_dir.glob("*.request"))
        if not reqs:
            print(f"No permission requests for {args.task}.")
            return 0
        print(f"Permission requests for {args.task}:\n")
        for r in reqs:
            d = _parse(r)
            mark = {"pending": "⏳", "granted": "✅", "denied": "🚫"}.get(d.get("status"), "?")
            print(f"  {mark} {d.get('id')}  [{d.get('status')}]  {d.get('agent')} → {d.get('permission')}")
            if d.get("reason"):
                print(f"        reason: {d.get('reason')}")
            if d.get("decided_by"):
                print(f"        decided by {d.get('decided_by')} at {d.get('decided_at')}  {d.get('note','')}")
        return 0

    req_id = args.grant or args.deny
    decision = "granted" if args.grant else "denied"
    req_file = perm_dir / f"{req_id}.request"
    if not req_file.exists():
        print(f"ERROR: request '{req_id}' not found in {perm_dir}", file=sys.stderr)
        return 1

    d = _parse(req_file)
    if d.get("status") in ("granted", "denied"):
        print(f"Note: request {req_id} was already {d['status']}; updating to {decision}.")
    d["status"] = decision
    d["decided_by"] = DECIDER
    d["decided_at"] = _now()
    d["note"] = args.note
    _write(req_file, d)

    ledger = perm_dir / "ledger.md"
    if not ledger.exists():
        ledger.write_text(f"# Permission ledger — {args.task}\n\n| When | Request | Agent | Permission | Decision | Note |\n|---|---|---|---|---|---|\n")
    with ledger.open("a") as fh:
        fh.write(f"| {d['decided_at']} | {req_id} | {d.get('agent')} | {d.get('permission')} | {decision} | {args.note} |\n")

    print(f"{decision.upper()}: {req_id} ({d.get('agent')} → {d.get('permission')})")
    print(f"Ledger: {ledger.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
