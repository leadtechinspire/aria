#!/usr/bin/env bash
# =============================================================================
# sync_runtime.sh — Make the single canonical fleet usable by another runtime.
#
# The fleet is authored once under .cursor/ + AGENTS.md. Different harnesses look
# in different places, so this script mirrors the canonical sources into the
# layout each runtime expects (symlinks where possible, copies otherwise). Run it
# once per machine/runtime; it is idempotent.
#
#   cursor       native — nothing to do.
#   claude-code  CLAUDE.md -> AGENTS.md, .claude/{agents,skills,commands} -> .cursor/*,
#                .mcp.json -> .cursor/mcp.json
#   codex        AGENTS.md is already the native config (nothing to mirror).
#   kimi         AGENTS.md + .mcp.json mirror (kimi reads MCP + agent context).
#
# Usage:
#   scripts/sync_runtime.sh [runtime]     # defaults to the detected runtime
#   scripts/sync_runtime.sh --all         # set up every runtime
#   scripts/sync_runtime.sh --dry-run [runtime]
# =============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

DRY=false
ARGS=()
for a in "$@"; do [ "$a" = "--dry-run" ] && DRY=true || ARGS+=("$a"); done
TARGET="${ARGS[0]:-}"
[ -z "$TARGET" ] && TARGET="$(bash scripts/detect_runtime.sh 2>/dev/null || echo manual)"

GREEN='\033[0;32m'; CYAN='\033[0;36m'; NC='\033[0m'
say()  { echo -e "${GREEN}[sync]${NC} $*"; }
note() { echo -e "${CYAN}[sync]${NC} $*"; }

link() {  # link <src> <dest>
  local src="$1" dest="$2"
  if [ "$DRY" = true ]; then echo "  would link $dest -> $src"; return; fi
  [ -e "$dest" ] || [ -L "$dest" ] && rm -rf "$dest"
  ln -s "$src" "$dest" 2>/dev/null || cp -R "$src" "$dest"
  echo "  $dest -> $src"
}

sync_claude_code() {
  say "claude-code layout"
  link "AGENTS.md" "CLAUDE.md"
  [ "$DRY" = true ] || mkdir -p .claude
  link "../.cursor/agents"   ".claude/agents"
  link "../.cursor/skills"   ".claude/skills"
  link "../.cursor/commands" ".claude/commands"
  link ".cursor/mcp.json"    ".mcp.json"
  note "Claude Code reads CLAUDE.md, .claude/* and .mcp.json. Rules live in .cursor/rules (referenced from CLAUDE.md/AGENTS.md)."
}

sync_codex() {
  say "codex layout"
  note "Codex reads AGENTS.md at the repo root natively — already present. MCP via Codex config (see docs)."
}

sync_kimi() {
  say "kimi layout"
  link ".cursor/mcp.json" ".mcp.json"
  note "Kimi reads AGENTS.md for project context and .mcp.json for tools."
}

sync_one() {
  case "$1" in
    cursor)      say "cursor is the native layout — nothing to do." ;;
    claude-code) sync_claude_code ;;
    codex)       sync_codex ;;
    kimi)        sync_kimi ;;
    manual)      note "manual runtime — agents are launched by hand; no layout to sync." ;;
    *) echo "Unknown runtime: $1 (cursor|claude-code|codex|kimi|manual|--all)" >&2; exit 2 ;;
  esac
}

if [ "$TARGET" = "--all" ]; then
  for r in cursor claude-code codex kimi; do sync_one "$r"; done
else
  sync_one "$TARGET"
fi
say "Done${DRY:+ (dry-run)}."
