#!/usr/bin/env python3
"""
resolve_model.py — Resolve an agent slug to its Cursor model id.

Reads .project/config/model-routing.yaml:
  role_assignments.<slug>          -> model profile (opus, gpt_backend, ...)
  models.<profile>.cursor_model_id -> the Cursor model id
  models.<profile>.env_override    -> env var that overrides the id at runtime

Resolution order for the id: env override > cursor_model_id.

Output:
  - Resolved:   prints the model id to stdout, exit 0.
  - Unresolved: prints "<profile>\t<display_name>" to stderr, exit 3
                (the id is still a REPLACE_WITH_* placeholder and no env override
                is set — the caller should fall back to the account default model
                and tell the user which profile to pin).
  - Unknown slug / bad config: exit 2.

Usage:
  python3 scripts/resolve_model.py <agent-slug>
"""
import os
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("PyYAML is required: pip install pyyaml --break-system-packages", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / ".project" / "config" / "model-routing.yaml"


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: resolve_model.py <agent-slug>", file=sys.stderr)
        return 2

    slug = sys.argv[1]
    cfg = yaml.safe_load(CFG.read_text())

    profile = (cfg.get("role_assignments") or {}).get(slug)
    if not profile:
        print(f"No role assignment for '{slug}' in {CFG}", file=sys.stderr)
        return 2

    model = (cfg.get("models") or {}).get(profile, {})
    env_key = model.get("env_override")
    value = os.environ.get(env_key) if env_key else None
    model_id = value or model.get("cursor_model_id") or ""

    if not model_id or model_id.startswith("REPLACE_WITH"):
        # Unresolved — emit profile + human-readable name for the caller to display.
        print(f"{profile}\t{model.get('display_name', profile)}", file=sys.stderr)
        return 3

    print(model_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
