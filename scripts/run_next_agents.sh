#!/usr/bin/env bash
# =============================================================================
# run_next_agents.sh — Self-coordinating pipeline launcher.
#
# Reads the orchestration-plan.md dependency graph for a task and starts
# agents whose upstream dependencies are all satisfied (completion reports
# exist and *.ready signal files are present).
#
# Agents signal readiness by writing:
#   .project/tasks/<TASK-ID>/signals/<agent-slug>.ready
#
# This script is designed to be called:
#   - By Aria at the start of each orchestration cycle
#   - By a CI/CD pipeline step after each agent completes
#   - By a cron job / Docker entrypoint for continuous operation
#
# Usage:
#   scripts/run_next_agents.sh <TASK-ID>
#   scripts/run_next_agents.sh TASK-1001
#
# Each ready agent is launched via scripts/launch_agent.sh, which works in both
# IDE and headless-CLI mode.
#
# Environment:
#   PROJECT_AGENT_MODE=cli|ide  How to launch each ready agent (default: ide).
#                               ide -> prints the prompt + model/worktree to open.
#                               cli -> runs the agent headlessly (cursor-agent).
#   PROJECT_DRY_RUN=true        Print what would run; don't start anything.
#   PROJECT_AGENT_CMD=<cmd>     Override the launch command (see launch_agent.sh).
# =============================================================================
set -euo pipefail

TASK_ID="${1:-}"
if [ -z "$TASK_ID" ]; then
  echo "Usage: $0 <TASK-ID>" >&2
  exit 1
fi

TASKS_DIR=".project/tasks"
TASK_DIR="$TASKS_DIR/$TASK_ID"
SIGNALS_DIR="$TASK_DIR/signals"
PLAN="$TASK_DIR/orchestration-plan.md"

DRY_RUN="${PROJECT_DRY_RUN:-false}"
AGENT_MODE="${PROJECT_AGENT_MODE:-ide}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

RED='\033[0;31m'; YELLOW='\033[1;33m'; GREEN='\033[0;32m'; NC='\033[0m'
info()  { echo -e "${GREEN}[pipeline]${NC} $*"; }
warn()  { echo -e "${YELLOW}[wait]${NC}    $*"; }
error() { echo -e "${RED}[blocked]${NC} $*"; }

# Map an owner token (an agent display name like "Forge", or an actual slug) to
# an agent slug that has a definition file. Returns 1 if it isn't a known agent
# (e.g. "Sage → human" gates), so callers can skip it.
resolve_slug() {
  local token slug
  token="$(echo "$1" | xargs)"
  [ -z "$token" ] && return 1
  slug="$(echo "$token" | tr '[:upper:]' '[:lower:]' | tr ' ' '-')"
  [ -f ".cursor/agents/$slug.md" ] && { echo "$slug"; return 0; }
  # Look up by display name in the AGENTS.md roster: | **Forge** | backend-lead | ...
  slug="$(grep -iE "^\| \*\*${token}\*\* \|" AGENTS.md 2>/dev/null | head -1 | awk -F'|' '{print $3}' | xargs)"
  [ -n "$slug" ] && [ -f ".cursor/agents/$slug.md" ] && { echo "$slug"; return 0; }
  return 1
}

# ── Preflight ─────────────────────────────────────────────────────────────────
if [ ! -d "$TASK_DIR" ]; then
  error "Task directory not found: $TASK_DIR"
  exit 1
fi

mkdir -p "$SIGNALS_DIR"

# ── Check for unresolved escalations ──────────────────────────────────────────
ESCALATION="$TASK_DIR/escalation.md"
if [ -f "$ESCALATION" ]; then
  # Check if it has a resolution section filled in
  if ! grep -q "^- \*\*Decided by:\*\*" "$ESCALATION" 2>/dev/null || \
     grep -q "^- \*\*Decided by:\*\*$" "$ESCALATION" 2>/dev/null; then
    error "Unresolved escalation at $ESCALATION — pipeline paused."
    error "Sage (human-liaison) must produce human-approval-request.md first."
    exit 1
  fi
fi

# ── Parse dependency graph from orchestration-plan.md ─────────────────────────
# Reads lines like: | task-0000-backend | Forge | services/filters/ |
# and extracts agent slug → assigned agent name mappings.
# Also looks for "## Gate status" table to find pending agents.

info "Task: $TASK_ID"
info "Plan: $PLAN"
echo

if [ ! -f "$PLAN" ]; then
  warn "No orchestration-plan.md found — Aria must create it first."
  exit 0
fi

# Extract agents in "pending" state from the gate status table
# Looks for lines like: | Build | ⏳ pending | Forge |
PENDING_AGENTS=()
while IFS= read -r line; do
  if echo "$line" | grep -q "⏳ pending\|⏳ blocked by"; then
    # Owner is the last non-empty column. Markdown tables have a trailing "|",
    # so the final awk field is empty — read the owner column ($(NF-1)).
    agent=$(echo "$line" | awk -F'|' '{print $(NF-1)}' | xargs)
    # A gate may list several owners (e.g. "Forge, Shift, Nova") — take each.
    if [ -n "$agent" ] && [ "$agent" != "---" ]; then
      for one in $(echo "$agent" | tr ',' '\n' | xargs -n1 2>/dev/null); do
        PENDING_AGENTS+=("$one")
      done
    fi
  fi
done < "$PLAN"

if [ ${#PENDING_AGENTS[@]} -eq 0 ]; then
  info "No pending agents found in gate status table."
  exit 0
fi

# ── Check which agents can start ──────────────────────────────────────────────
info "Checking readiness for ${#PENDING_AGENTS[@]} pending agent(s)..."
echo

READY_TO_START=()
for agent in "${PENDING_AGENTS[@]}"; do
  if ! agent_slug="$(resolve_slug "$agent")"; then
    warn "  ⤳ skipping non-agent owner: $agent"
    continue
  fi
  ready_file="$SIGNALS_DIR/${agent_slug}.ready"
  blocked_file="$SIGNALS_DIR/${agent_slug}.blocked"

  if [ -f "$ready_file" ]; then
    info "  ✅ $agent — already complete ($(cat "$ready_file"))"
    continue
  fi

  if [ -f "$blocked_file" ]; then
    error "  🚫 $agent — blocked: $(cat "$blocked_file")"
    continue
  fi

  # Check if upstream dependencies have their .ready files
  # Simple heuristic: look for "blocked by" in the plan for this agent
  blocked_by=$(grep -A1 "$agent" "$PLAN" | grep -o "blocked by [A-Za-z, ]*" | head -1 || true)
  if [ -n "$blocked_by" ]; then
    dep_agents=$(echo "$blocked_by" | sed 's/blocked by //')
    all_deps_ready=true
    for dep in $(echo "$dep_agents" | tr ',' '\n' | xargs); do
      dep_slug="$(resolve_slug "$dep")" || continue
      dep_ready="$SIGNALS_DIR/${dep_slug}.ready"
      if [ ! -f "$dep_ready" ]; then
        warn "  ⏳ $agent — waiting on dependency: $dep"
        all_deps_ready=false
        break
      fi
    done
    $all_deps_ready && READY_TO_START+=("$agent_slug")
  else
    READY_TO_START+=("$agent_slug")
  fi
done

# ── Start ready agents ────────────────────────────────────────────────────────
echo
if [ ${#READY_TO_START[@]} -eq 0 ]; then
  warn "No agents ready to start — all are blocked or waiting on dependencies."
  exit 0
fi

info "${#READY_TO_START[@]} agent(s) ready to start:"
for agent_slug in "${READY_TO_START[@]}"; do
  info "  → $agent_slug"

  # Delegate to the dual-mode launcher (handles warm-start, model, worktree,
  # and IDE-vs-CLI). PROJECT_AGENT_MODE / PROJECT_DRY_RUN flow through the env.
  if [ "$AGENT_MODE" = "cli" ]; then
    # Launch headlessly in the background so the whole ready set starts together.
    PROJECT_AGENT_MODE=cli PROJECT_DRY_RUN="$DRY_RUN" \
      bash "$SCRIPT_DIR/launch_agent.sh" "$TASK_ID" "$agent_slug" &
    info "  Launched $agent_slug (PID $!)"
  else
    # IDE mode: print the open-in-Cursor instructions for each ready agent.
    PROJECT_AGENT_MODE=ide PROJECT_DRY_RUN="$DRY_RUN" \
      bash "$SCRIPT_DIR/launch_agent.sh" "$TASK_ID" "$agent_slug"
  fi
done

[ "$AGENT_MODE" = "cli" ] && wait || true

echo
info "Pipeline cycle complete for $TASK_ID."
info "Re-run this script after agents complete to advance the next stage."
