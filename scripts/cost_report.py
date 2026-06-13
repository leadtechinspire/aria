#!/usr/bin/env python3
"""
cost_report.py — Summarise recorded spend from cost ledgers.

Usage:
  python3 scripts/cost_report.py --task TASK-1001   # one task
  python3 scripts/cost_report.py --all              # every task with a ledger
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / ".project" / "tasks"


def load(task_dir: Path) -> list:
    f = task_dir / "cost-ledger.jsonl"
    if not f.exists():
        return []
    out = []
    for line in f.read_text().splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def report(task_dir: Path) -> tuple[float, int, int]:
    rows = load(task_dir)
    if not rows:
        return (0.0, 0, 0)
    usd = sum(r["cost_usd"] for r in rows if isinstance(r.get("cost_usd"), (int, float)))
    reported = sum(1 for r in rows if isinstance(r.get("cost_usd"), (int, float)))
    rank = sum(r["cost_rank"] for r in rows if r.get("source") == "estimate" and isinstance(r.get("cost_rank"), int))
    print(f"\n{task_dir.name}: {len(rows)} run(s)")
    print(f"  {'AGENT':26} {'RUNTIME':12} {'MODEL':22} {'USD':>9}  SOURCE")
    for r in rows:
        u = f"${r['cost_usd']:.4f}" if isinstance(r.get("cost_usd"), (int, float)) else "—"
        print(f"  {r.get('agent',''):26} {r.get('runtime',''):12} {str(r.get('model','')):22} {u:>9}  {r.get('source','')}")
    print(f"  → reported spend: ${usd:.4f} across {reported} run(s); "
          f"estimate-only runs: {len(rows)-reported} (relative units: {rank})")
    return (usd, reported, len(rows) - reported)


def main() -> int:
    ap = argparse.ArgumentParser(description="Summarise agent run costs.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--task")
    g.add_argument("--all", action="store_true")
    args = ap.parse_args()

    if args.task:
        td = TASKS / args.task
        if not td.exists():
            print(f"No such task: {args.task}", file=sys.stderr)
            return 1
        report(td)
        return 0

    total_usd = 0.0
    dirs = [d for d in sorted(TASKS.glob("*/")) if (d / "cost-ledger.jsonl").exists()]
    if not dirs:
        print("No cost ledgers found yet. Run agents with PROJECT_RECORD_COST=true.")
        return 0
    for d in dirs:
        usd, _, _ = report(d)
        total_usd += usd
    print(f"\n=== FLEET TOTAL reported spend: ${total_usd:.4f} across {len(dirs)} task(s) ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
