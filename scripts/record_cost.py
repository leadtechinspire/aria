#!/usr/bin/env python3
"""
record_cost.py — Append one run's spend to a task's cost ledger.

Writes .project/tasks/<TASK>/cost-ledger.jsonl (one JSON object per run) and
mirrors a human row into cost-ledger.md. Actual USD is recorded when the runtime
reports it (e.g. Claude Code / Codex JSON `total_cost_usd`); otherwise a relative
cost-rank estimate from providers.yaml is recorded and clearly marked.

Usage:
  python3 scripts/record_cost.py --task TASK-1001 --agent backend-lead \
      --runtime claude-code --provider anthropic --model claude-sonnet-4-6 \
      [--cost-usd 0.0123] [--tokens 4210] [--source reported|estimate]

If --cost-usd is omitted the entry is an estimate (cost_rank from select_model).
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import select_model as sm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description="Record an agent run's cost.")
    ap.add_argument("--task", required=True)
    ap.add_argument("--agent", required=True)
    ap.add_argument("--runtime", required=True)
    ap.add_argument("--provider", default="")
    ap.add_argument("--model", default="")
    ap.add_argument("--cost-usd", type=float, default=None)
    ap.add_argument("--tokens", type=int, default=None)
    ap.add_argument("--source", choices=["reported", "estimate"], default=None)
    args = ap.parse_args()

    task_dir = ROOT / ".project" / "tasks" / args.task
    if not task_dir.exists():
        print(f"ERROR: task '{args.task}' not found ({task_dir})", file=sys.stderr)
        return 1

    # Estimate cost rank if we have no reported USD.
    cost_rank = None
    try:
        cost_rank = sm.select(args.agent, args.runtime).get("cost_rank")
    except Exception:
        pass
    source = args.source or ("reported" if args.cost_usd is not None else "estimate")

    entry = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "task": args.task,
        "agent": args.agent,
        "runtime": args.runtime,
        "provider": args.provider,
        "model": args.model,
        "cost_usd": args.cost_usd,
        "tokens": args.tokens,
        "cost_rank": cost_rank,
        "source": source,
    }

    jsonl = task_dir / "cost-ledger.jsonl"
    with jsonl.open("a") as fh:
        fh.write(json.dumps(entry) + "\n")

    md = task_dir / "cost-ledger.md"
    if not md.exists():
        md.write_text(f"# Cost ledger — {args.task}\n\n"
                      "| When | Agent | Runtime | Model | USD | Tokens | Rank | Source |\n"
                      "|---|---|---|---|---|---|---|---|\n")
    usd = f"${args.cost_usd:.4f}" if args.cost_usd is not None else "—"
    with md.open("a") as fh:
        fh.write(f"| {entry['ts']} | {args.agent} | {args.runtime} | {args.model} | "
                 f"{usd} | {args.tokens if args.tokens is not None else '—'} | "
                 f"{cost_rank if cost_rank is not None else '—'} | {source} |\n")

    print(f"recorded: {args.agent} / {args.runtime} / {args.model} "
          f"-> {usd} ({source})  [{jsonl.relative_to(ROOT)}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
