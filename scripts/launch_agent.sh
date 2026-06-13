#!/usr/bin/env bash
# =============================================================================
# launch_agent.sh — Runtime-agnostic, dual-mode agent launcher.
#
# Runs any agent (Aria or the team) on whatever harness is active — Cursor,
# Claude Code, Codex, Kimi, or "manual" — and picks the cheapest capable model
# for that runtime's provider (select_model.py). One command, every runtime.
#
#   PROJECT_AGENT_MODE=ide  (default)  Print the opening prompt + chosen model +
#                                      worktree to open by hand.
#   PROJECT_AGENT_MODE=cli             Launch headlessly via the active runtime's
#                                      CLI (assembled by runtime_cmd.py from
#                                      .project/config/runtimes.yaml).
#
#   PROJECT_RUNTIME=auto|cursor|claude-code|codex|kimi|manual   (default: auto)
#
# Usage:
#   scripts/launch_agent.sh <TASK-ID> <agent-slug> [extra-prompt]
#   PROJECT_AGENT_MODE=cli PROJECT_RUNTIME=claude-code scripts/launch_agent.sh TASK-1001 backend-lead
#
# Other env:
#   PROJECT_DRY_RUN=true    Print the assembled command; don't execute.
#   PROJECT_AGENT_CMD=...   Escape hatch: override the launch command entirely
#                           ({MODEL} is substituted, prompt appended as last arg).
# =============================================================================
set -uo pipefail

TASK_ID="${1:-}"
AGENT_SLUG="${2:-}"
EXTRA_PROMPT="${3:-}"

if [ -z "$TASK_ID" ] || [ -z "$AGENT_SLUG" ]; then
  echo "Usage: $0 <TASK-ID> <agent-slug> [extra-prompt]" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT_DIR="$ROOT/scripts"
cd "$ROOT"

MODE="${PROJECT_AGENT_MODE:-ide}"
DRY_RUN="${PROJECT_DRY_RUN:-false}"

GREEN='\033[0;32m'; CYAN='\033[0;36m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
info() { echo -e "${GREEN}[launch]${NC} $*"; }
warn() { echo -e "${YELLOW}[launch]${NC} $*"; }
err()  { echo -e "${RED}[launch]${NC} $*" >&2; }

# Accept a slug, a persona name, or an @-mention (e.g. @aria, forge).
RESOLVED="$(python3 "$SCRIPT_DIR/resolve_agent.py" "$AGENT_SLUG" 2>/dev/null || true)"
[ -n "$RESOLVED" ] && AGENT_SLUG="$RESOLVED"
AGENT_FILE=".cursor/agents/${AGENT_SLUG}.md"
[ -f "$AGENT_FILE" ] || { err "Unknown agent '$AGENT_SLUG' — $AGENT_FILE not found."; exit 1; }
TASK_DIR=".project/tasks/$TASK_ID"
[ -d "$TASK_DIR" ] || { err "Task '$TASK_ID' not found. Create it: python3 scripts/new_task.py $TASK_ID 'Title'"; exit 1; }

grep -qiE '^readonly:[[:space:]]*false' "$AGENT_FILE" && WRITE_CAPABLE=true || WRITE_CAPABLE=false

# Resolve the active runtime once.
RUNTIME="$(bash "$SCRIPT_DIR/detect_runtime.sh" 2>/dev/null || echo manual)"
MODEL_EXPLAIN="$(python3 "$SCRIPT_DIR/select_model.py" "$AGENT_SLUG" --runtime "$RUNTIME" --explain 2>&1 || true)"

# Warm-start the session (prepares brief/control/heartbeat/impact).
if [ "$MODE" = "cli" ]; then
  bash "$SCRIPT_DIR/warm_start_agent.sh" "$TASK_ID" "$AGENT_SLUG" >/dev/null 2>&1 || true
else
  bash "$SCRIPT_DIR/warm_start_agent.sh" "$TASK_ID" "$AGENT_SLUG"
fi

# Build the self-contained opening prompt.
SIGNALS_DIR="$TASK_DIR/signals"
CONTROL_FILE="$SIGNALS_DIR/control/${AGENT_SLUG}.signal"
BRIEF=".project/knowledge/agents/context-briefs/${TASK_ID}-${AGENT_SLUG}.md"
SCOPE_LOCK="$TASK_DIR/scope-locks/${AGENT_SLUG}.lock"

read -r -d '' PROMPT <<PROMPT_EOF || true
You are **${AGENT_SLUG}** working on task **${TASK_ID}** (repo root: ${ROOT}).

Start by reading, in order:
1. Context brief: ${BRIEF}
2. Control signal: ${CONTROL_FILE} — if it says STOP or PAUSE, halt and acknowledge.
3. Task packet: ${TASK_DIR}/task-packet.yaml
4. Orchestration plan: ${TASK_DIR}/orchestration-plan.md
5. Impact radius: ${TASK_DIR}/impact-radius.md (if present)

Then:
- Declare your scope lock by writing ${SCOPE_LOCK}.
- Follow rule 17 (resilience) and rule 20 (governance): reach Aria for permissions, never self-grant, stay in scope, escalate rather than guess.
- Obey the constitution in AGENTS.md and all .cursor/rules/.

Finish by writing:
- Completion report: ${TASK_DIR}/${AGENT_SLUG}-completion-report.md
- Ready signal:      ${SIGNALS_DIR}/${AGENT_SLUG}.ready
${EXTRA_PROMPT:+
Additional instructions: ${EXTRA_PROMPT}}
PROMPT_EOF

# ── IDE MODE — print instructions ─────────────────────────────────────────────
if [ "$MODE" != "cli" ]; then
  echo
  echo "════════════════════════════════════════════════════════════════"
  echo "  OPEN IN CURSOR / IDE (mode: ide, runtime: $RUNTIME)"
  echo "════════════════════════════════════════════════════════════════"
  info "Agent:  $AGENT_SLUG ($([ "$WRITE_CAPABLE" = true ] && echo write || echo read-only))"
  info "Model:  $MODEL_EXPLAIN"
  if [ "$WRITE_CAPABLE" = true ]; then
    info "Worktree: .worktrees/${TASK_ID}/${AGENT_SLUG} (scripts/create_agent_worktree.sh $TASK_ID $AGENT_SLUG)"
  fi
  echo
  echo "Paste this as the agent's first message:"
  echo "----------------------------------------------------------------"
  echo "$PROMPT"
  echo "----------------------------------------------------------------"
  exit 0
fi

# ── CLI MODE — assemble + run via the active runtime adapter ──────────────────
PROMPT_FILE="$(mktemp)"; printf '%s' "$PROMPT" > "$PROMPT_FILE"
trap 'rm -f "$PROMPT_FILE"' EXIT

META="$(python3 "$SCRIPT_DIR/runtime_cmd.py" --task "$TASK_ID" --agent "$AGENT_SLUG" --prompt-file "$PROMPT_FILE" --runtime "$RUNTIME")"
read -r MANUAL MODEL ISOLATE PROVIDER < <(python3 -c "import json,sys;d=json.loads(sys.argv[1]);print(d['manual'],d['model'],d['isolate_worktree'],d['provider'])" "$META")
[ "$MODEL" = "None" ] && MODEL=""

info "Agent:  $AGENT_SLUG ($([ "$WRITE_CAPABLE" = true ] && echo write || echo read-only))"
info "Runtime: $RUNTIME   Provider: $PROVIDER   Model: ${MODEL}"

# Manual runtime (no headless CLI): print the prompt to run by hand.
if [ "$MANUAL" = "True" ]; then
  warn "No headless CLI for runtime '$RUNTIME'. Run this prompt by hand with model: ${MODEL}"
  echo "----------------------------------------------------------------"
  echo "$PROMPT"
  echo "----------------------------------------------------------------"
  exit 0
fi

# Assemble argv (NUL-delimited so the multi-line prompt stays one argument).
ARGV=()
while IFS= read -r -d '' a; do ARGV+=("$a"); done \
  < <(python3 -c "import json,sys;sys.stdout.write(''.join(x+'\0' for x in json.loads(sys.argv[1])['argv']))" "$META")

# Escape-hatch override.
if [ -n "${PROJECT_AGENT_CMD:-}" ]; then
  CMD_TEMPLATE="${PROJECT_AGENT_CMD//\{MODEL\}/${MODEL}}"
  # shellcheck disable=SC2206
  ARGV=( $CMD_TEMPLATE "$PROMPT" )
fi

# Worktree isolation for write-capable agents.
RUN_DIR="$ROOT"
if [ "$ISOLATE" = "True" ]; then
  WT=".worktrees/${TASK_ID}/${AGENT_SLUG}"
  if git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if [ ! -d "$WT" ] && [ "$DRY_RUN" != true ]; then
      bash "$SCRIPT_DIR/create_agent_worktree.sh" "$TASK_ID" "$AGENT_SLUG" >/dev/null
    fi
    [ -d "$WT" ] && RUN_DIR="$ROOT/$WT"
  else
    warn "Not a git repo — running in repo root without worktree isolation."
  fi
fi
info "Run in: $RUN_DIR"

if [ "$DRY_RUN" = true ]; then
  printf '[dry-run] (cd %s) &&' "$RUN_DIR"; printf ' %q' "${ARGV[@]}"; echo
  exit 0
fi

if ! command -v "${ARGV[0]}" >/dev/null 2>&1; then
  err "'${ARGV[0]}' not found on PATH. Install the '$RUNTIME' CLI or set PROJECT_RUNTIME to an installed runtime."
  exit 127
fi

# Default: stream the agent (exec). Opt-in: capture output to record actual spend.
if [ "${PROJECT_RECORD_COST:-false}" != true ]; then
  ( cd "$RUN_DIR" && exec "${ARGV[@]}" )
fi

OUT="$(cd "$RUN_DIR" && "${ARGV[@]}")"; RC=$?
printf '%s\n' "$OUT"
COST_USD="$(printf '%s' "$OUT" | python3 -c "
import sys, json
data = sys.stdin.read()
cost = ''
for cand in [data] + list(reversed(data.splitlines())):
    cand = cand.strip()
    if not cand:
        continue
    try:
        d = json.loads(cand)
        if isinstance(d, dict) and d.get('total_cost_usd') is not None:
            cost = d['total_cost_usd']; break
    except Exception:
        pass
print(cost)" 2>/dev/null)"
if [ -n "$COST_USD" ]; then
  python3 "$SCRIPT_DIR/record_cost.py" --task "$TASK_ID" --agent "$AGENT_SLUG" --runtime "$RUNTIME" \
    --provider "$PROVIDER" --model "$MODEL" --cost-usd "$COST_USD" --source reported >/dev/null || true
  info "Recorded spend \$$COST_USD to .project/tasks/$TASK_ID/cost-ledger.jsonl"
else
  python3 "$SCRIPT_DIR/record_cost.py" --task "$TASK_ID" --agent "$AGENT_SLUG" --runtime "$RUNTIME" \
    --provider "$PROVIDER" --model "$MODEL" --source estimate >/dev/null || true
  info "No machine-readable cost from '$RUNTIME'; recorded a rank estimate."
fi
exit $RC
