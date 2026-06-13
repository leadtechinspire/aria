#!/usr/bin/env python3
"""
select_model.py — Pick the cheapest capable model for a role on the active runtime.

The orchestrator is model-aware and token-thrifty: every role has a capability
TIER (model-routing.yaml: profile_tiers), and for whatever runtime/provider is in
use we choose the lowest-cost model whose tiers include that tier
(providers.yaml). Small jobs get small models; flagships are reserved for `deep`.

Library API (imported by plan_models.py / fleet_status.py / runtime_cmd.py):
    cfgs()                      -> loaded config dict
    resolve_runtime(name)       -> concrete runtime name ('auto' detects installed CLI)
    role_tier(role)             -> capability tier for a role
    select(role, runtime)       -> dict(runtime, provider, tier, model, cost_rank,
                                        resolved: bool, source, note)

CLI:
    python3 scripts/select_model.py <role> [--runtime R] [--explain] [--json]
Exit: 0 resolved · 3 unresolved placeholder (use account default) · 2 error.
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("PyYAML required: pip install pyyaml --break-system-packages", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / ".project" / "config"


def cfgs() -> dict:
    return {
        "routing": yaml.safe_load((CFG / "model-routing.yaml").read_text()),
        "providers": yaml.safe_load((CFG / "providers.yaml").read_text()),
        "runtimes": yaml.safe_load((CFG / "runtimes.yaml").read_text()),
    }


def resolve_runtime(name: str | None = None, c: dict | None = None) -> str:
    c = c or cfgs()
    rts = c["runtimes"]
    name = name or os.environ.get("PROJECT_RUNTIME") or rts.get("default_runtime", "auto")
    if name != "auto":
        return name
    for rt in rts.get("detect_order", []):
        binary = (rts["runtimes"].get(rt) or {}).get("detect_bin")
        if binary and shutil.which(binary):
            return rt
    return "manual"


def role_profile(role: str, c: dict) -> str | None:
    return (c["routing"].get("role_assignments") or {}).get(role)


def role_tier(role: str, c: dict | None = None) -> str | None:
    c = c or cfgs()
    profile = role_profile(role, c)
    if not profile:
        return None
    return (c["routing"].get("profile_tiers") or {}).get(profile)


def _cursor_model(profile: str, c: dict) -> tuple[str | None, bool]:
    m = (c["routing"].get("models") or {}).get(profile, {})
    env_key = m.get("env_override")
    val = os.environ.get(env_key) if env_key else None
    mid = val or m.get("cursor_model_id") or ""
    if not mid or mid.startswith("REPLACE_WITH"):
        return (None, False)
    return (mid, True)


def select(role: str, runtime: str | None = None, c: dict | None = None,
           tier_override: str | None = None) -> dict:
    c = c or cfgs()
    runtime = resolve_runtime(runtime, c)
    rt = (c["runtimes"]["runtimes"].get(runtime) or {})
    provider = rt.get("provider", "none")
    profile = role_profile(role, c)
    tier = (c["routing"].get("profile_tiers") or {}).get(profile) if profile else None
    # Lite triage: the orchestrator (aria) may be downshifted for light, low-risk
    # work via PROJECT_TRIAGE_TIER (set by start_orchestrator.sh) — never below a
    # safe tier, and only for aria. An explicit --tier override always wins.
    if tier_override:
        tier = tier_override
    elif role == "aria" and os.environ.get("PROJECT_TRIAGE_TIER"):
        tier = os.environ["PROJECT_TRIAGE_TIER"]
    out = {"role": role, "runtime": runtime, "provider": provider, "profile": profile,
           "tier": tier, "model": None, "cost_rank": None, "resolved": False,
           "source": None, "note": ""}
    if not profile:
        out["note"] = f"no role assignment for '{role}'"
        return out

    if provider == "cursor":
        mid, ok = _cursor_model(profile, c)
        out.update(model=mid, resolved=ok, source="model-routing.yaml (cursor id)")
        if not ok:
            out["note"] = f"cursor id unset for profile '{profile}' — run setup_model_routing.sh"
        return out

    if provider == "none":
        out.update(source="manual", note="no headless runtime — assign model by hand")
        return out

    # Env override: MODEL_<PROVIDER>_<TIER>
    override = os.environ.get(f"MODEL_{provider.upper()}_{(tier or '').upper()}")
    if override:
        out.update(model=override, resolved=True, source="env override")
        return out

    models = ((c["providers"].get("providers") or {}).get(provider) or {}).get("models", [])
    capable = [m for m in models if tier in (m.get("tiers") or [])]
    chosen = None
    if capable:
        chosen = min(capable, key=lambda m: m.get("cost_rank", 9999))
        out["source"] = "cheapest capable in tier"
    elif models:
        # No model lists this tier — escalate to the most capable (highest cost_rank).
        chosen = max(models, key=lambda m: m.get("cost_rank", 0))
        out["source"] = "fallback: most capable in provider"
        out["note"] = f"no model tagged '{tier}'; escalated"
    if chosen:
        out.update(model=chosen.get("id"), cost_rank=chosen.get("cost_rank"), resolved=True)
    else:
        out["note"] = f"no models for provider '{provider}'"
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Select the cheapest capable model for a role/runtime.")
    ap.add_argument("role", help="agent slug, e.g. backend-lead")
    ap.add_argument("--runtime", default=None, help="cursor|claude-code|codex|kimi|manual|auto")
    ap.add_argument("--tier", default=None, help="override the capability tier (e.g. balanced for lite triage)")
    ap.add_argument("--explain", action="store_true", help="explain the choice")
    ap.add_argument("--json", action="store_true", help="emit the full decision as JSON")
    args = ap.parse_args()

    info = select(args.role, args.runtime, tier_override=args.tier)
    if args.json:
        print(json.dumps(info)); return 0 if info["resolved"] or info["provider"] == "none" else 3
    if info["profile"] is None:
        print(info["note"], file=sys.stderr); return 2
    if args.explain:
        print(f"role={info['role']} runtime={info['runtime']} provider={info['provider']} "
              f"tier={info['tier']} -> model={info['model'] or '(account default)'} "
              f"[{info['source']}{', rank '+str(info['cost_rank']) if info['cost_rank'] else ''}]"
              f"{'  ('+info['note']+')' if info['note'] else ''}")
        return 0 if info["resolved"] or info["provider"] == "none" else 3
    if info["model"]:
        print(info["model"]); return 0
    # Unresolved (placeholder/manual): emit hint on stderr.
    print(f"{info['provider']}:{info['tier']}\t{info['note']}", file=sys.stderr)
    return 0 if info["provider"] == "none" else 3


if __name__ == "__main__":
    sys.exit(main())
