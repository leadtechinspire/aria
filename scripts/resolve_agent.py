#!/usr/bin/env python3
"""
resolve_agent.py — Resolve any handle to a canonical agent slug (filename stem).

Accepts a slug (`backend-lead`), a persona name (`forge`, from the agent's
display_name / name), or an @-mention (`@aria`). Prints the canonical slug, so
the same fleet responds to friendly handles everywhere — including `@aria`, the
human's single entry point.

Usage:
  python3 scripts/resolve_agent.py @aria      -> aria
  python3 scripts/resolve_agent.py forge      -> backend-lead
Exit: 0 found · 1 not found.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / ".cursor" / "agents"


def _meta(path: Path) -> dict:
    m = {}
    text = path.read_text(encoding="utf-8")
    if text.startswith("---\n"):
        block = text.split("---\n", 2)[1]
        for line in block.splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                m[k.strip()] = v.strip().strip('"').strip("'")
    return m


def resolve(token: str) -> str | None:
    t = token.strip().lstrip("@").strip().lower()
    if not t:
        return None
    if (AGENTS / f"{t}.md").exists():
        return t
    for path in AGENTS.glob("*.md"):
        meta = _meta(path)
        names = {path.stem.lower(), (meta.get("name", "")).lower()}
        dn = meta.get("display_name", "")
        if dn:
            names.add(dn.split("—")[0].split("-")[0].strip().lower())  # persona before the dash
        if t in {n for n in names if n}:
            return path.stem
    return None


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: resolve_agent.py <handle|@handle|slug>", file=sys.stderr)
        return 1
    slug = resolve(sys.argv[1])
    if not slug:
        print(f"no agent matches '{sys.argv[1]}'", file=sys.stderr)
        return 1
    print(slug)
    return 0


if __name__ == "__main__":
    sys.exit(main())
