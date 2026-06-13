#!/usr/bin/env bash
# =============================================================================
# launch_dashboard.sh — Start the agent dashboard.
#
# 1. Runs the code dependency graph builder (full or incremental)
# 2. Starts the dashboard API server on port 7432
# 3. Opens the dashboard in the default browser
#
# Usage:
#   scripts/launch_dashboard.sh              # full graph scan + start
#   scripts/launch_dashboard.sh --incremental  # incremental scan
#   scripts/launch_dashboard.sh --no-scan      # skip graph build
#   scripts/launch_dashboard.sh --port 8080    # custom port
#
# Stop: Ctrl+C (kills both processes)
# =============================================================================
set -euo pipefail

PORT=7432
SCAN=true
INCREMENTAL=false

for arg in "$@"; do
  case $arg in
    --port=*)   PORT="${arg#*=}" ;;
    --port)     shift; PORT="$1" ;;
    --no-scan)  SCAN=false ;;
    --incremental) INCREMENTAL=true ;;
  esac
done

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
info()  { echo -e "${GREEN}[dashboard]${NC} $*"; }
step()  { echo -e "${CYAN}[dashboard]${NC} $*"; }
warn()  { echo -e "${YELLOW}[dashboard]${NC} $*"; }

DASHBOARD_HTML="$(pwd)/.project/dashboard/index.html"

echo ""
info "Agent Command Centre"
echo ""

# ── Step 1: Install dependencies ──────────────────────────────────────────────
step "Checking Python dependencies..."
python3 -c "import yaml" 2>/dev/null || pip install pyyaml --quiet --break-system-packages

# ── Step 2: Build code graph ───────────────────────────────────────────────────
if [ "$SCAN" = "true" ]; then
  if [ "$INCREMENTAL" = "true" ]; then
    step "Building code graph (incremental)..."
    python3 scripts/build_code_graph.py --incremental
  else
    step "Building code graph (full scan)..."
    python3 scripts/build_code_graph.py
  fi
fi

# ── Step 3: Kill any existing API server on the port ──────────────────────────
if lsof -ti tcp:"$PORT" >/dev/null 2>&1; then
  warn "Killing existing process on port $PORT..."
  lsof -ti tcp:"$PORT" | xargs kill -9 2>/dev/null || true
  sleep 1
fi

# ── Step 4: Start API server ───────────────────────────────────────────────────
step "Starting dashboard API on port $PORT..."
python3 scripts/dashboard_api.py --port "$PORT" &
API_PID=$!
echo "$API_PID" > .project/dashboard/.api.pid

# Wait for server to be ready
for i in $(seq 1 10); do
  if curl -sf "http://localhost:$PORT/api/health" >/dev/null 2>&1; then
    break
  fi
  sleep .5
done

info "API server running (PID $API_PID)"

# ── Step 5: Open browser ───────────────────────────────────────────────────────
step "Opening dashboard in browser..."
if command -v open >/dev/null 2>&1; then
  open "$DASHBOARD_HTML"                  # macOS
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$DASHBOARD_HTML"             # Linux
elif command -v start >/dev/null 2>&1; then
  start "$DASHBOARD_HTML"                # Windows WSL
else
  warn "Could not auto-open browser. Open manually: $DASHBOARD_HTML"
fi

echo ""
info "Dashboard ready:"
info "  API:       http://localhost:$PORT"
info "  Dashboard: $DASHBOARD_HTML"
info "  Refreshes: every 10 seconds"
echo ""
info "Press Ctrl+C to stop the API server."

# ── Cleanup on exit ────────────────────────────────────────────────────────────
trap 'echo ""; info "Shutting down..."; kill $API_PID 2>/dev/null; rm -f .project/dashboard/.api.pid; exit 0' INT TERM

# Keep running + trigger incremental graph rebuild every 60s
while true; do
  sleep 60
  if [ "$SCAN" = "true" ]; then
    python3 scripts/build_code_graph.py --incremental >/dev/null 2>&1 || true
  fi
done
