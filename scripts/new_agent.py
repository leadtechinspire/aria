#!/usr/bin/env python3
"""
new_agent.py — Create a new fleet agent and register it so Aria is aware of it.

Scaffolds .cursor/agents/<slug>.md from .project/templates/agent.md and adds the
role -> model mapping to .project/config/model-routing.yaml (role_assignments).

Use this whenever no existing agent fits a required specification (rule 20).

Usage:
  python3 scripts/new_agent.py <slug> --name <Name> --model <profile> \
      --role "<one-line role>" [--title "<Title>"] [--write]

Example:
  python3 scripts/new_agent.py data-pipeline-engineer --name Flux \
      --model gpt_backend --role "Owns streaming/ETL pipeline implementation" --write
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTS_DIR = ROOT / ".cursor" / "agents"
TEMPLATE = ROOT / ".project" / "templates" / "agent.md"
ROUTING = ROOT / ".project" / "config" / "model-routing.yaml"

VALID_PROFILES = {
    "opus", "sonnet", "gpt_backend", "gpt_utility",
    "gemini_qa", "gemini_bulk", "gemini_research", "composer",
}


def main() -> int:
    ap = argparse.ArgumentParser(description="Create and register a new fleet agent.")
    ap.add_argument("slug", help="kebab-case agent slug, e.g. data-pipeline-engineer")
    ap.add_argument("--name", required=True, help="Short agent name, e.g. Flux")
    ap.add_argument("--model", required=True, help=f"Model profile: {', '.join(sorted(VALID_PROFILES))}")
    ap.add_argument("--role", required=True, help="One-line role / description")
    ap.add_argument("--title", default="", help="Display title (defaults to a title-cased slug)")
    ap.add_argument("--write", action="store_true", help="Agent is write-capable (default: read-only)")
    ap.add_argument("--force", action="store_true", help="Overwrite if the agent file already exists")
    args = ap.parse_args()

    slug = args.slug.strip()
    if not re.fullmatch(r"[a-z][a-z0-9-]+", slug):
        print(f"ERROR: slug must be kebab-case (got '{slug}')", file=sys.stderr)
        return 2
    if args.model not in VALID_PROFILES:
        print(f"ERROR: unknown model profile '{args.model}'. Valid: {', '.join(sorted(VALID_PROFILES))}", file=sys.stderr)
        return 2

    agent_file = AGENTS_DIR / f"{slug}.md"
    if agent_file.exists() and not args.force:
        print(f"ERROR: {agent_file} already exists (use --force to overwrite)", file=sys.stderr)
        return 1

    title = args.title or slug.replace("-", " ").title()
    body = TEMPLATE.read_text()
    body = (body
            .replace("{{SLUG}}", slug)
            .replace("{{NAME}}", args.name)
            .replace("{{TITLE}}", title)
            .replace("{{ROLE}}", args.role)
            .replace("{{MODEL}}", args.model)
            .replace("{{READONLY}}", "false" if args.write else "true"))
    agent_file.write_text(body)
    print(f"created  {agent_file.relative_to(ROOT)}")

    # Register in model-routing.yaml role_assignments (idempotent).
    routing = ROUTING.read_text()
    entry_re = re.compile(rf"^\s*{re.escape(slug)}:\s", re.MULTILINE)
    if entry_re.search(routing):
        print(f"skipped  model-routing.yaml already has '{slug}'")
    else:
        header = "  # ── Added by new_agent.py ──"
        new_lines = "" if header in routing else f"\n{header}\n"
        new_lines += f"  {slug}: {args.model}  # {args.name}\n"
        # Append under role_assignments (the last top-level block in the file).
        routing = routing.rstrip("\n") + "\n" + new_lines
        ROUTING.write_text(routing)
        print(f"updated  model-routing.yaml (+{slug}: {args.model})")

    print(f"\nDone. Aria can now assign '{slug}'. Validate with: python3 scripts/validate_agent_package.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
