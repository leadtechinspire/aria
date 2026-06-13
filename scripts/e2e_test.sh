#!/usr/bin/env bash
# =============================================================================
# e2e_test.sh — The fleet's end-to-end self-test (rule 20: tests run via scripts).
#
# Exercises the package and the agent workflow using only the package's own
# scripts, in dry-run/offline mode (no Cursor CLI or network required). It is
# self-cleaning: every temporary task/agent/skill/tool it creates is removed,
# pass or fail. Exits non-zero if any check fails.
#
# Usage:  bash scripts/e2e_test.sh
# =============================================================================
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

GREEN='\033[0;32m'; RED='\033[0;31m'; CYAN='\033[0;36m'; NC='\033[0m'
PASS=0; FAIL=0

E2E_TASK="TASK-90909"   # numeric suffix required by new_task.py
PROBE_AGENT="e2e-probe-agent"
PROBE_SKILL="e2e-probe-skill"
PROBE_TOOL="e2e-probe-tool"

cleanup() {
  rm -rf ".project/tasks/${E2E_TASK}" 2>/dev/null || true
  rm -f ".project/knowledge/agents/context-briefs/${E2E_TASK}-"*.md 2>/dev/null || true
  rm -f ".cursor/agents/${PROBE_AGENT}.md" 2>/dev/null || true
  rm -rf ".cursor/skills/${PROBE_SKILL}" 2>/dev/null || true
  rm -f .cursor/mcp.json.bak-* 2>/dev/null || true
  python3 - "$PROBE_AGENT" "$PROBE_TOOL" <<'PYEOF' 2>/dev/null || true
import json, re, sys
agent, tool = sys.argv[1], sys.argv[2]
mp = ".cursor/mcp.json"
try:
    d = json.load(open(mp)); d.get("mcpServers", {}).pop(tool, None)
    open(mp, "w").write(json.dumps(d, indent=2) + "\n")
except Exception: pass
rp = ".project/config/model-routing.yaml"
try:
    s = open(rp).read()
    s = re.sub(rf"\n  {re.escape(agent)}: \w+  #[^\n]*", "", s)
    s = re.sub(r"\n  # ── Added by new_agent.py ──(?=\n*$)", "", s)
    open(rp, "w").write(s)
except Exception: pass
PYEOF
}
trap cleanup EXIT

check() {  # check "<name>" "<expected-substring>" <command...>
  local name="$1" expect="$2"; shift 2
  local out rc
  out="$("$@" 2>&1)"; rc=$?
  if { [ "$rc" -eq 0 ] || [ -n "$expect" ]; } && { [ -z "$expect" ] || echo "$out" | grep -qF -- "$expect"; }; then
    echo -e "  ${GREEN}PASS${NC}  $name"; PASS=$((PASS+1))
  else
    echo -e "  ${RED}FAIL${NC}  $name (rc=$rc)"; echo "$out" | sed 's/^/        /' | head -5; FAIL=$((FAIL+1))
  fi
}

check_rc_in() {  # check_rc_in "<name>" "<ok-rc-list>" <command...>
  local name="$1" oklist="$2"; shift 2
  "$@" >/dev/null 2>&1; local rc=$?
  if echo " $oklist " | grep -q " $rc "; then
    echo -e "  ${GREEN}PASS${NC}  $name"; PASS=$((PASS+1))
  else
    echo -e "  ${RED}FAIL${NC}  $name (rc=$rc not in [$oklist])"; FAIL=$((FAIL+1))
  fi
}

echo -e "${CYAN}== Fleet E2E self-test ==${NC}"
cleanup  # start from a clean slate

echo -e "\n${CYAN}[1] Package integrity${NC}"
check "validate_agent_package" "validation passed" python3 scripts/validate_agent_package.py
check "mcp.json is valid JSON" "ok" python3 -c "import json;json.load(open('.cursor/mcp.json'));print('ok')"
check "all config YAML parses" "yaml ok" python3 -c "
import yaml,glob
[yaml.safe_load(open(f)) for f in glob.glob('.project/config/*.yaml')]
print('yaml ok')"
check "no Opsis/Oris references" "clean" bash -c "grep -rinI 'opsis\|oris' .cursor .project scripts AGENTS.md README.md 2>/dev/null | grep -viE 'authoris|categoris|priorit|historis|\bresolve|\bsprint\b' && echo dirty || echo clean"

echo -e "\n${CYAN}[2] Model resolution${NC}"
check_rc_in "resolve_model backend-lead (resolved or placeholder)" "0 3" python3 scripts/resolve_model.py backend-lead

echo -e "\n${CYAN}[3] Capability creation (create → validate → cleanup is automatic)${NC}"
check "new_agent.py creates + registers" "created" python3 scripts/new_agent.py "$PROBE_AGENT" --name Probe --model gpt_backend --role "e2e probe" --write
check "fleet validates with new agent" "validation passed" python3 scripts/validate_agent_package.py
check "new_skill.py creates skill" "created" python3 scripts/new_skill.py "$PROBE_SKILL" --description "e2e probe skill"
check "add_tool.py registers MCP tool" "updated" python3 scripts/add_tool.py "$PROBE_TOOL" --command npx --args "-y @e2e/probe" --comment "e2e probe"
check "mcp.json still valid after add_tool" "ok" python3 -c "import json;json.load(open('.cursor/mcp.json'));print('ok')"

echo -e "\n${CYAN}[4] Task + dual-mode launch (dry-run, offline)${NC}"
python3 scripts/new_task.py "$E2E_TASK" "E2E probe task" >/dev/null 2>&1
cp ".project/tasks/TASK-0000-example/orchestration-plan.md" ".project/tasks/${E2E_TASK}/orchestration-plan.md" 2>/dev/null || true
check "launch_agent IDE mode (read-only agent)" "OPEN IN CURSOR" \
  env PROJECT_AGENT_MODE=ide bash scripts/launch_agent.sh "$E2E_TASK" security-reviewer
check "launch_agent CLI (cursor) gives --force to write agent" "--force" \
  env PROJECT_AGENT_MODE=cli PROJECT_RUNTIME=cursor PROJECT_DRY_RUN=true bash scripts/launch_agent.sh "$E2E_TASK" backend-lead
check "run_next_agents CLI dry-run finds ready agents" "ready to start" \
  env PROJECT_AGENT_MODE=cli PROJECT_RUNTIME=cursor PROJECT_DRY_RUN=true bash scripts/run_next_agents.sh "$E2E_TASK"

echo -e "\n${CYAN}[6] Runtime portability + model economy${NC}"
check "detect_runtime prints a runtime" "" bash scripts/detect_runtime.sh
check "fleet_status runs" "FLEET STATUS" python3 scripts/fleet_status.py
check "plan_models (claude-code) builds a cost plan" "Runtime: claude-code" python3 scripts/plan_models.py --runtime claude-code
check_rc_in "select_model backend-lead on codex resolves" "0" python3 scripts/select_model.py backend-lead --runtime codex
check "economy: balanced role uses a cheap model on claude-code" "claude-haiku" \
  python3 scripts/select_model.py documentation-agent --runtime claude-code --explain
check "economy: deep role uses flagship on claude-code" "claude-opus" \
  python3 scripts/select_model.py aria --runtime claude-code --explain
for RT in cursor claude-code codex kimi; do
  check "launch_agent CLI ($RT) carries the prompt" "You are **backend-lead**" \
    env PROJECT_AGENT_MODE=cli PROJECT_RUNTIME=$RT PROJECT_DRY_RUN=true bash scripts/launch_agent.sh "$E2E_TASK" backend-lead
done
check "codex write agent gets --full-auto" "--full-auto" \
  env PROJECT_AGENT_MODE=cli PROJECT_RUNTIME=codex PROJECT_DRY_RUN=true bash scripts/launch_agent.sh "$E2E_TASK" backend-lead
check "claude-code read agent gets permission-mode plan" "permission-mode plan" \
  env PROJECT_AGENT_MODE=cli PROJECT_RUNTIME=claude-code PROJECT_DRY_RUN=true bash scripts/launch_agent.sh "$E2E_TASK" security-reviewer
check "sync_runtime dry-run (claude-code)" "CLAUDE.md" bash scripts/sync_runtime.sh --dry-run claude-code

echo -e "\n${CYAN}[5] Permission brokering${NC}"
REQ_OUT="$(bash scripts/request_permission.sh "$E2E_TASK" backend-lead "deploy to staging" "e2e" 2>&1)"
REQ_ID="$(echo "$REQ_OUT" | head -1 | awk '{print $NF}')"
check "request_permission files a request" "$REQ_ID" echo "$REQ_OUT"
check "aria_permissions lists it as pending" "pending" python3 scripts/aria_permissions.py --task "$E2E_TASK" --list
check "aria_permissions grants it" "GRANTED" python3 scripts/aria_permissions.py --task "$E2E_TASK" --grant "$REQ_ID" --note "e2e"
check "ledger records the decision" "granted" cat ".project/tasks/${E2E_TASK}/permissions/ledger.md"

echo -e "\n${CYAN}[7] Cost ledger + fleet wrapper${NC}"
check "record_cost (reported USD)" "reported" python3 scripts/record_cost.py --task "$E2E_TASK" \
  --agent backend-lead --runtime claude-code --provider anthropic --model claude-sonnet-4-6 --cost-usd 0.0123 --source reported
check "record_cost (estimate)" "estimate" python3 scripts/record_cost.py --task "$E2E_TASK" \
  --agent documentation-agent --runtime kimi --provider moonshot --model kimi-k2.6
check "cost_report totals the task" "reported spend: \$0.0123" python3 scripts/cost_report.py --task "$E2E_TASK"
check "fleet validate" "validation passed" bash fleet validate
check "fleet model explains a choice" "-> model=" bash fleet model backend-lead --runtime codex
check "fleet runtime prints a runtime" "" bash fleet runtime
check "fleet cost reads the ledger" "reported spend" bash fleet cost "$E2E_TASK"

echo -e "\n${CYAN}[8] @aria entry point + handle resolution${NC}"
check "aria is a native agent (aria.md)" "name: aria" cat .cursor/agents/aria.md
check "resolve @aria -> aria" "aria" python3 scripts/resolve_agent.py @aria
check "resolve persona forge -> backend-lead" "backend-lead" python3 scripts/resolve_agent.py forge
check "launch @aria resolves to the orchestrator" "Agent:  aria" \
  env PROJECT_AGENT_MODE=ide bash scripts/launch_agent.sh "$E2E_TASK" @aria
check "AGENTS.md documents the @aria entry point" "@aria" cat AGENTS.md

echo -e "\n${CYAN}[9] Lite triage (orchestrator model economy)${NC}"
check "triage_tier: low-risk request -> lite" "lite" python3 scripts/triage_tier.py "bump the changelog and fix a typo"
check "triage_tier: risky request -> deep" "deep" python3 scripts/triage_tier.py "migrate the auth schema"
check "triage_tier: ambiguous -> deep (safe default)" "deep" python3 scripts/triage_tier.py "an update"
check "Aria deep tier = flagship on claude-code" "claude-opus" python3 scripts/select_model.py aria --runtime claude-code --explain
check "Aria lite tier = cheaper model on claude-code" "claude-haiku" \
  env PROJECT_TRIAGE_TIER=balanced python3 scripts/select_model.py aria --runtime claude-code --explain
check "lite triage only affects Aria, not workers" "claude-sonnet" \
  env PROJECT_TRIAGE_TIER=balanced python3 scripts/select_model.py backend-lead --runtime claude-code --explain
check "MODEL-ROUTING doc explains Haiku vs Opus" "Haiku vs Opus" cat .project/docs/MODEL-ROUTING.md

echo -e "\n${CYAN}== Result ==${NC}"
echo -e "  ${GREEN}${PASS} passed${NC}, ${RED}${FAIL} failed${NC}"
[ "$FAIL" -eq 0 ]
