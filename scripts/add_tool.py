#!/usr/bin/env python3
"""
add_tool.py — Register a new tool (MCP server) in .cursor/mcp.json.

Use this whenever an agent needs a tool the fleet does not yet expose (rule 20).
A timestamped backup of mcp.json is written before any change.

Usage:
  python3 scripts/add_tool.py <server-name> --command <cmd> [--args "<arg string>"] \
      [--env KEY=VALUE ...] [--comment "what this tool is for"]

  --args takes one shell-quoted string (so leading-dash args are fine), e.g.
  --args "-y @some/postgres-mcp".

Example:
  python3 scripts/add_tool.py postgres-mcp --command npx --args "-y @some/postgres-mcp" \
      --env DATABASE_URL=postgres://localhost/app --comment "Read-only DB query tool"
"""
import argparse
import json
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MCP = ROOT / ".cursor" / "mcp.json"


def main() -> int:
    ap = argparse.ArgumentParser(description="Register an MCP server (tool) in .cursor/mcp.json.")
    ap.add_argument("name", help="server key, e.g. postgres-mcp")
    ap.add_argument("--command", required=True, help="launch command, e.g. npx or python3")
    ap.add_argument("--args", default="", help="command arguments as one shell-quoted string, e.g. \"-y @some/mcp\"")
    ap.add_argument("--env", nargs="*", default=[], help="environment as KEY=VALUE pairs")
    ap.add_argument("--comment", default="", help="human-readable purpose")
    ap.add_argument("--force", action="store_true", help="overwrite if the server already exists")
    args = ap.parse_args()

    cfg = json.loads(MCP.read_text())
    servers = cfg.setdefault("mcpServers", {})

    if args.name in servers and not args.force:
        print(f"ERROR: MCP server '{args.name}' already exists (use --force to overwrite)", file=sys.stderr)
        return 1

    env = {}
    for pair in args.env:
        if "=" not in pair:
            print(f"ERROR: --env entry must be KEY=VALUE (got '{pair}')", file=sys.stderr)
            return 2
        k, v = pair.split("=", 1)
        env[k] = v

    entry = {}
    if args.comment:
        entry["_comment"] = args.comment
    entry["command"] = args.command
    entry["args"] = shlex.split(args.args) if args.args else []
    if env:
        entry["env"] = env
    servers[args.name] = entry

    backup = MCP.with_suffix(f".json.bak-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}")
    backup.write_text(MCP.read_text())
    MCP.write_text(json.dumps(cfg, indent=2) + "\n")
    print(f"backup   {backup.relative_to(ROOT)}")
    print(f"updated  {MCP.relative_to(ROOT)} (+mcpServers.{args.name})")
    print("\nRestart/reload Cursor MCP for agents to see the new tool.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
