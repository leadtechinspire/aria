#!/usr/bin/env bash
# =============================================================================
# start_orchestrator.sh — Kick off Aria (orchestrator) for a task.
#
# Works in both surfaces, exactly like the rest of the team:
#   PROJECT_AGENT_MODE=ide  (default)  prints the prompt + model to open in Cursor
#   PROJECT_AGENT_MODE=cli             runs Aria headlessly via the Cursor CLI
#
# Aria triages the task, writes triage.md and orchestration-plan.md, then you
# (or the pipeline) advance the team with scripts/run_next_agents.sh.
#
# Usage:
#   scripts/start_orchestrator.sh <TASK-ID> ["optional task title to create it"]
#   PROJECT_AGENT_MODE=cli scripts/start_orchestrator.sh TASK-1001
# =============================================================================
set -euo pipefail

TASK_ID="${1:-}"
TITLE="${2:-}"

if [ -z "$TASK_ID" ]; then
  echo "Usage: $0 <TASK-ID> [\"task title\"]" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# Create the task workspace on the fly if a title was supplied and it's missing.
if [ ! -d ".project/tasks/$TASK_ID" ] && [ -n "$TITLE" ]; then
  python3 scripts/new_task.py "$TASK_ID" "$TITLE"
fi

# ── Lite triage: downshift Aria's model for light, low-risk requests ──────────
# Classify the request (title, else the task-packet title). Lite -> cheaper model;
# deep/ambiguous/risky -> Aria's full model. Override anytime with PROJECT_TRIAGE_TIER.
if [ -z "${PROJECT_TRIAGE_TIER:-}" ]; then
  REQ_TEXT="${TITLE:-$(grep -m1 '^title:' ".project/tasks/$TASK_ID/task-packet.yaml" 2>/dev/null | sed 's/title:[[:space:]]*//; s/"//g')}"
  if [ -n "$REQ_TEXT" ] && python3 scripts/triage_tier.py "$REQ_TEXT" >/dev/null 2>&1; then
    LITE_TIER="$(python3 -c "import yaml;print((yaml.safe_load(open('.project/config/model-routing.yaml')).get('orchestration') or {}).get('lite_tier','balanced'))" 2>/dev/null || echo balanced)"
    export PROJECT_TRIAGE_TIER="$LITE_TIER"
    echo "[orchestrator] lite triage ($(python3 scripts/triage_tier.py --explain "$REQ_TEXT")) → Aria on '$LITE_TIER' tier"
  else
    echo "[orchestrator] deep triage → Aria on full model"
  fi
fi

ORCH_PROMPT="Act as the orchestrator. Classify this change, identify the affected \
product areas and shared capabilities (.project/config/product-map.yaml), assemble the \
minimum required squad, and write triage.md and orchestration-plan.md under \
.project/tasks/$TASK_ID/. Do not modify production code. If this was lite-triaged but \
turns out risky or ambiguous, stop and re-triage at the deep tier. When the plan is \
ready, the team is advanced with: scripts/run_next_agents.sh $TASK_ID"

exec bash "$(dirname "$0")/launch_agent.sh" "$TASK_ID" aria "$ORCH_PROMPT"
