#!/usr/bin/env python3
"""
plan_models.py — Show the model the fleet will use for each role on a runtime,
with relative cost, so the orchestrator can see (and minimise) spend up front.

Usage:
  python3 scripts/plan_models.py [--runtime cursor|claude-code|codex|kimi|manual|auto]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import select_model as sm  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Model plan for the active runtime.")
    ap.add_argument("--runtime", default=None)
    args = ap.parse_args()

    c = sm.cfgs()
    runtime = sm.resolve_runtime(args.runtime, c)
    rt = c["runtimes"]["runtimes"].get(runtime, {})
    provider = rt.get("provider", "none")
    roles = sorted((c["routing"].get("role_assignments") or {}).keys())

    print(f"Runtime: {runtime}   Provider: {provider}   Roles: {len(roles)}")
    if provider not in ("cursor", "none"):
        key = ((c["providers"].get("providers") or {}).get(provider) or {}).get("api_key_env")
        import os
        if key:
            print(f"API key: {key} {'set ✅' if os.environ.get(key) else 'NOT set ⚠'}")
    print(f"\n{'ROLE':28} {'TIER':10} {'MODEL':24} COST")
    print("-" * 72)
    total = 0
    counted = 0
    for role in roles:
        info = sm.select(role, runtime, c)
        cost = info["cost_rank"]
        if isinstance(cost, int):
            total += cost
            counted += 1
        model = info["model"] or "(account default)"
        print(f"{role:28} {str(info['tier']):10} {model:24} {cost if cost is not None else '-'}")
    if counted:
        print("-" * 72)
        print(f"Relative cost index (sum of ranks): {total} across {counted} priced roles "
              f"(lower = cheaper). Cheapest-capable selection is enforced per role.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
