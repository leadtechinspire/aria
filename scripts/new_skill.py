#!/usr/bin/env python3
"""
new_skill.py — Create a new reusable skill.

Scaffolds .cursor/skills/<slug>/SKILL.md from .project/templates/skill.md.
Use this whenever a repeatable procedure has no existing skill (rule 20).

Usage:
  python3 scripts/new_skill.py <slug> --description "<one-line description>" [--title "<Title>"]

Example:
  python3 scripts/new_skill.py incident-postmortem \
      --description "Structured blameless postmortem with timeline and actions"
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / ".cursor" / "skills"
TEMPLATE = ROOT / ".project" / "templates" / "skill.md"


def main() -> int:
    ap = argparse.ArgumentParser(description="Create a new reusable skill.")
    ap.add_argument("slug", help="kebab-case skill slug, e.g. incident-postmortem")
    ap.add_argument("--description", required=True, help="One-line skill description")
    ap.add_argument("--title", default="", help="Display title (defaults to a title-cased slug)")
    ap.add_argument("--force", action="store_true", help="Overwrite if the skill already exists")
    args = ap.parse_args()

    slug = args.slug.strip()
    if not re.fullmatch(r"[a-z][a-z0-9-]+", slug):
        print(f"ERROR: slug must be kebab-case (got '{slug}')", file=sys.stderr)
        return 2

    skill_file = SKILLS_DIR / slug / "SKILL.md"
    if skill_file.exists() and not args.force:
        print(f"ERROR: {skill_file} already exists (use --force to overwrite)", file=sys.stderr)
        return 1

    title = args.title or slug.replace("-", " ").title()
    body = (TEMPLATE.read_text()
            .replace("{{SLUG}}", slug)
            .replace("{{TITLE}}", title)
            .replace("{{DESCRIPTION}}", args.description))
    skill_file.parent.mkdir(parents=True, exist_ok=True)
    skill_file.write_text(body)
    print(f"created  {skill_file.relative_to(ROOT)}")
    print(f"\nDone. Validate with: python3 scripts/validate_agent_package.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
