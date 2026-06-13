#!/usr/bin/env bash
# =============================================================================
# setup_model_routing.sh
# Validates and populates .project/config/model-routing.yaml with real Cursor
# model IDs. Docker-aware: reads PROJECT_ENV to detect container context.
# =============================================================================
set -euo pipefail

ROUTING_FILE=".project/config/model-routing.yaml"
PLACEHOLDER="REPLACE_WITH_CURSOR_MODEL_ID"

# ── Colour helpers ────────────────────────────────────────────────────────────
RED='\033[0;31m'; YELLOW='\033[1;33m'; GREEN='\033[0;32m'; NC='\033[0m'
info()  { echo -e "${GREEN}[setup]${NC} $*"; }
warn()  { echo -e "${YELLOW}[warn]${NC}  $*"; }
error() { echo -e "${RED}[error]${NC} $*"; }

# ── Environment detection ─────────────────────────────────────────────────────
PROJECT_ENV="${PROJECT_ENV:-local}"
IN_DOCKER=false
if [ -f /.dockerenv ] || grep -qa "docker\|containerd" /proc/1/cgroup 2>/dev/null; then
  IN_DOCKER=true
fi

info "Model routing setup"
info "Environment : $PROJECT_ENV"
info "In Docker   : $IN_DOCKER"
echo

# ── Preflight ─────────────────────────────────────────────────────────────────
if [ ! -f "$ROUTING_FILE" ]; then
  error "Cannot find $ROUTING_FILE. Run this script from the repository root."
  exit 1
fi

if ! command -v python3 &>/dev/null; then
  error "python3 is required. Install it and re-run."
  exit 1
fi

# ── Count remaining placeholders ─────────────────────────────────────────────
REMAINING=$(grep -c "$PLACEHOLDER" "$ROUTING_FILE" || true)
if [ "$REMAINING" -eq 0 ]; then
  info "All model IDs are already set. Nothing to do."
  python3 scripts/validate_agent_package.py
  exit 0
fi

warn "$REMAINING placeholder(s) found in $ROUTING_FILE."
echo

# ── Model ID reference ────────────────────────────────────────────────────────
cat <<'REF'
─────────────────────────────────────────────────────────────────────────────
CURSOR MODEL ID REFERENCE (as of June 2026 — verify in your Cursor account)
─────────────────────────────────────────────────────────────────────────────
Anthropic
  Claude Opus 4.8       →  claude-opus-4-8
  Claude Sonnet 4.6     →  claude-sonnet-4-6
  Claude Haiku 4.5      →  claude-haiku-4-5-20251001

OpenAI
  GPT-4o                →  gpt-4o
  GPT-4o mini           →  gpt-4o-mini
  o3                    →  o3
  o4-mini               →  o4-mini

Google
  Gemini 2.5 Pro        →  gemini-2.5-pro
  Gemini 2.5 Flash      →  gemini-2.5-flash

NOTE: Cursor internal identifiers may differ from the above.
      Verify in Cursor Settings → Models before setting critical roles.
─────────────────────────────────────────────────────────────────────────────
REF
echo

# ── Role groups to configure ──────────────────────────────────────────────────
declare -A GROUPS=(
  ["opus (orchestration, architecture, security)"]="opus"
  ["sonnet (product, content, documentation)"]="sonnet"
  ["gpt_backend (backend, platform, infra, release)"]="gpt_backend"
  ["gpt_utility (small fixes, unit tests, contracts)"]="gpt_utility"
  ["gemini_qa (QA strategy, visual, accessibility)"]="gemini_qa"
  ["gemini_bulk (browser exploration, repetitive QA)"]="gemini_bulk"
  ["gemini_research (market research, keyword analysis)"]="gemini_research"
  ["composer (routine frontend, repetitive refactors)"]="composer"
)

declare -A IDS

# ── Interactive prompt ────────────────────────────────────────────────────────
echo "Enter the Cursor model ID for each role group."
echo "Press Enter to skip a group (leaves placeholder — that group won't be usable)."
echo

for label in \
  "opus (orchestration, architecture, security)" \
  "sonnet (product, content, documentation)" \
  "gpt_backend (backend, platform, infra, release)" \
  "gpt_utility (small fixes, unit tests, contracts)" \
  "gemini_qa (QA strategy, visual, accessibility)" \
  "gemini_bulk (browser exploration, repetitive QA)" \
  "gemini_research (market research, keyword analysis)" \
  "composer (routine frontend, repetitive refactors)"
do
  key="${GROUPS[$label]}"
  read -rp "  $label: " id
  if [ -n "$id" ]; then
    IDS[$key]="$id"
    info "  → $key = $id"
  else
    warn "  → $key skipped"
  fi
done

echo

# ── Apply substitutions using Python (avoids sed escaping issues) ─────────────
python3 - <<PYEOF
import re, sys

routing_file = "$ROUTING_FILE"
ids = {$(for k in "${!IDS[@]}"; do echo "    '$k': '${IDS[$k]}',"; done)}

with open(routing_file) as f:
    content = f.read()

for key, model_id in ids.items():
    # Replace only the cursor_model_id line inside the matching model block
    # Pattern: find the model key block, then its cursor_model_id line
    pattern = r'(  ' + re.escape(key) + r':.*?cursor_model_id: )' + re.escape("$PLACEHOLDER")
    replacement = r'\g<1>' + model_id
    content = re.sub(pattern, replacement, content, flags=re.DOTALL)

with open(routing_file, "w") as f:
    f.write(content)

remaining = content.count("$PLACEHOLDER")
if remaining > 0:
    print(f"WARNING: {remaining} placeholder(s) still remain in {routing_file}.")
    sys.exit(0)
else:
    print("All requested placeholders replaced.")
PYEOF

echo
info "Validating package..."
python3 scripts/validate_agent_package.py

echo
if $IN_DOCKER; then
  info "Docker environment detected."
  info "If agents run as containers, set CURSOR_MODEL_ID_<ROLE> env vars in docker-compose.yml"
  info "to override model IDs without editing the YAML. See .project/config/docker-environment.yaml."
fi

info "Setup complete. Commit $ROUTING_FILE if the IDs are finalised for your team."
