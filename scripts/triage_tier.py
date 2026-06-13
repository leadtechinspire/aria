#!/usr/bin/env python3
"""
triage_tier.py — Decide whether a request needs DEEP triage or LITE triage.

Light, low-risk requests (a copy tweak, a version bump, a doc fix) don't need the
flagship orchestration model. This cheap, deterministic classifier lets Aria run
triage on a smaller model for those, while keeping the full deep model for
anything risky or ambiguous.

Policy (safe by design):
  - Any high-risk signal (auth, security, RBAC, tenancy, payments, migration,
    destructive/production actions, architecture/refactor) -> DEEP.
  - Otherwise, an explicit low-risk signal (typo, copy, docs, rename, version
    bump, dependency update, lint/format, changelog) -> LITE.
  - No signal either way (ambiguous) -> DEEP. We never under-power by guessing.
  - If lite triage is disabled in model-routing.yaml -> always DEEP.

Usage:
  python3 scripts/triage_tier.py "bump the changelog for v1.4"      -> lite
  python3 scripts/triage_tier.py "migrate the auth schema"          -> deep
  python3 scripts/triage_tier.py --explain "fix a typo on pricing"
Exit code mirrors the tier: 0 = lite, 10 = deep (so shells can branch on it too).
"""
import argparse
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("PyYAML required", file=sys.stderr); sys.exit(10)

ROOT = Path(__file__).resolve().parents[1]
ROUTING = ROOT / ".project" / "config" / "model-routing.yaml"

DEEP_SIGNALS = [
    "auth", "authz", "authn", "rbac", "permission", "security", "secure", "tenant",
    "tenancy", "isolation", "encrypt", "secret", "credential", "token", "oauth",
    "payment", "billing", "finance", "invoice", "charge", "refund",
    "migration", "migrate", "schema", "database", "backfill", "data loss",
    "delete", "destructive", "drop ", "production", "prod ", "deploy", "release",
    "architecture", "architectural", "redesign", "refactor", "breaking", "contract",
    "compliance", "audit", "incident", "cve", "vulnerab", "rollback", "remote device",
]
LITE_SIGNALS = [
    "typo", "copy", "wording", "label", "text change", "rename", "spelling",
    "doc", "docs", "readme", "comment", "changelog", "version bump", "bump",
    "dependency update", "dep update", "lint", "format", "style tweak", "tweak",
    "update the copy", "update copy", "small update", "minor update", "update text",
]


def lite_enabled() -> bool:
    try:
        cfg = yaml.safe_load(ROUTING.read_text()) or {}
        return bool((cfg.get("orchestration") or {}).get("lite_triage_enabled", False))
    except Exception:
        return False


def classify(text: str) -> tuple[str, str]:
    t = f" {text.lower().strip()} "
    hit = [s for s in DEEP_SIGNALS if re.search(r"\b" + re.escape(s.strip()), t)]
    if hit:
        return "deep", f"high-risk signal(s): {', '.join(sorted(set(hit))[:5])}"
    lite = [s for s in LITE_SIGNALS if s in t]
    if lite:
        return "lite", f"low-risk signal(s): {', '.join(sorted(set(lite))[:5])}"
    return "deep", "no clear low-risk signal — defaulting to deep (safe)"


def main() -> int:
    ap = argparse.ArgumentParser(description="Classify a request as lite or deep triage.")
    ap.add_argument("request", nargs="+", help="the request text")
    ap.add_argument("--explain", action="store_true")
    args = ap.parse_args()

    text = " ".join(args.request)
    if not lite_enabled():
        tier, why = "deep", "lite triage disabled in model-routing.yaml"
    else:
        tier, why = classify(text)
    if args.explain:
        print(f"{tier}  ({why})")
    else:
        print(tier)
    return 0 if tier == "lite" else 10


if __name__ == "__main__":
    sys.exit(main())
