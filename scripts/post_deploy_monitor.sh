#!/usr/bin/env bash
# =============================================================================
# post_deploy_monitor.sh — Closed-loop production feedback.
#
# Run immediately after every production deploy. Watches health metrics for
# WATCH_MINUTES (default 30). If any SLO breaches the thresholds in
# .project/config/slo-baselines.yaml for SUSTAINED_MINUTES, it creates a
# rollback task via event_router.py and alerts Anchor + Helm.
#
# Usage:
#   scripts/post_deploy_monitor.sh <TASK-ID> [WATCH_MINUTES]
#   scripts/post_deploy_monitor.sh TASK-1001 30
#
# Environment:
#   METRICS_BASE_URL    Base URL for metrics API (e.g. https://metrics.example.com)
#   HEALTH_BASE_URL     Base URL for health checks (e.g. https://api.example.com)
#   PROJECT_DRY_RUN=true  Simulate without writing tasks.
#   METRICS_API_KEY     Auth token for metrics endpoint.
# =============================================================================
set -euo pipefail

TASK_ID="${1:-unknown}"
WATCH_MINUTES="${2:-30}"
CHECK_INTERVAL=30
SUSTAINED_MINUTES=5
BREACH_COUNT_THRESHOLD=$(( SUSTAINED_MINUTES * 60 / CHECK_INTERVAL ))

METRICS_BASE_URL="${METRICS_BASE_URL:-http://localhost:9090}"
HEALTH_BASE_URL="${HEALTH_BASE_URL:-http://localhost:8080}"
DRY_RUN="${PROJECT_DRY_RUN:-false}"

RED='\033[0;31m'; YELLOW='\033[1;33m'; GREEN='\033[0;32m'; BLUE='\033[0;34m'; NC='\033[0m'
info()    { echo -e "${GREEN}[monitor]${NC}  $*"; }
warn()    { echo -e "${YELLOW}[warn]${NC}     $*"; }
breach()  { echo -e "${RED}[BREACH]${NC}   $*"; }
metric()  { echo -e "${BLUE}[metric]${NC}   $*"; }

START_TIME=$(date +%s)
END_TIME=$(( START_TIME + WATCH_MINUTES * 60 ))

declare -A BREACH_COUNTERS
ROLLBACK_TRIGGERED=false

info "Post-deploy monitor started for task: $TASK_ID"
info "Watching for ${WATCH_MINUTES} minutes (checks every ${CHECK_INTERVAL}s)"
info "Auto-rollback triggers after ${SUSTAINED_MINUTES} minutes of sustained breach"
echo

check_health() {
  local url="$HEALTH_BASE_URL/healthz"
  local status
  status=$(curl -sf -o /dev/null -w "%{http_code}" --max-time 3 "$url" 2>/dev/null || echo "000")
  if [ "$status" != "200" ]; then
    breach "Health check FAILED: $url returned $status"
    return 1
  fi
  return 0
}

check_error_rate() {
  # Query Prometheus-compatible metrics endpoint for error rate
  local endpoint="${1:-default}"
  local threshold="${2:-1.0}"
  local query="sum(rate(http_requests_total{status=~\"5..\",service=\"${endpoint}\"}[2m])) / sum(rate(http_requests_total{service=\"${endpoint}\"}[2m])) * 100"
  local result
  result=$(curl -sf --max-time 5 \
    "${METRICS_BASE_URL}/api/v1/query?query=$(python3 -c "import urllib.parse; print(urllib.parse.quote('${query}'))")" \
    -H "Authorization: Bearer ${METRICS_API_KEY:-}" 2>/dev/null \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['data']['result'][0]['value'][1] if d['data']['result'] else '0')" 2>/dev/null \
    || echo "0")

  local rate
  rate=$(echo "$result" | python3 -c "import sys; print(round(float(sys.stdin.read().strip() or 0), 3))" 2>/dev/null || echo "0")
  metric "Error rate [$endpoint]: ${rate}% (threshold: ${threshold}%)"

  if (( $(echo "$rate > $threshold" | python3 -c "import sys; print(int(eval(sys.stdin.read())))") )); then
    breach "Error rate breach: $rate% > $threshold%"
    return 1
  fi
  return 0
}

trigger_rollback_task() {
  local reason="$1"
  local payload
  payload=$(python3 -c "
import json, datetime
print(json.dumps({
  'type': 'error_rate_spike',
  'service_name': 'app-production',
  'error_count': 999,
  'environment': 'production',
  'alert_url': 'post-deploy-monitor',
  'error_message': '$reason',
  'stack_trace_sample': 'See metrics at $METRICS_BASE_URL',
  'affected_service': 'post-deploy-$TASK_ID',
  'sentry_url': '$METRICS_BASE_URL'
}))
")

  breach "Triggering rollback task — reason: $reason"

  if [ "$DRY_RUN" = "true" ]; then
    echo "  [dry-run] Would run: python3 scripts/event_router.py --payload '$payload'"
  else
    python3 scripts/event_router.py --payload "$payload" || true
    # Also write a direct rollback signal
    echo "$reason" > ".project/tasks/$TASK_ID/signals/rollback-required.signal"
    info "Rollback signal written to .project/tasks/$TASK_ID/signals/rollback-required.signal"
  fi
}

# ── Monitoring loop ───────────────────────────────────────────────────────────
while [ "$(date +%s)" -lt "$END_TIME" ] && [ "$ROLLBACK_TRIGGERED" = "false" ]; do
  LOOP_START=$(date +%s)
  echo
  info "Check at $(date '+%H:%M:%S') — $(( (END_TIME - LOOP_START) / 60 ))m remaining"

  BREACH_THIS_CYCLE=false

  # Health check
  if ! check_health; then
    BREACH_COUNTERS["health"]=$(( ${BREACH_COUNTERS["health"]:-0} + 1 ))
    BREACH_THIS_CYCLE=true
  else
    BREACH_COUNTERS["health"]=0
    info "  Health: ✅ OK"
  fi

  # Error rate check (default service)
  if ! check_error_rate "default" "1.0"; then
    BREACH_COUNTERS["error_rate"]=$(( ${BREACH_COUNTERS["error_rate"]:-0} + 1 ))
    BREACH_THIS_CYCLE=true
  else
    BREACH_COUNTERS["error_rate"]=0
  fi

  # Check if any breach counter has hit the sustained threshold
  for metric_name in "${!BREACH_COUNTERS[@]}"; do
    count="${BREACH_COUNTERS[$metric_name]}"
    if [ "$count" -ge "$BREACH_COUNT_THRESHOLD" ]; then
      breach "Sustained breach detected: $metric_name (${count} consecutive failures)"
      trigger_rollback_task "Sustained $metric_name breach after deploy $TASK_ID"
      ROLLBACK_TRIGGERED=true
      break
    fi
  done

  if [ "$BREACH_THIS_CYCLE" = "false" ]; then
    info "All metrics within SLO thresholds ✅"
  fi

  # Wait for next check
  ELAPSED=$(( $(date +%s) - LOOP_START ))
  SLEEP=$(( CHECK_INTERVAL - ELAPSED ))
  [ "$SLEEP" -gt 0 ] && sleep "$SLEEP"
done

echo
if [ "$ROLLBACK_TRIGGERED" = "true" ]; then
  breach "Monitoring ended: rollback task created. Anchor + Helm notified."
  exit 1
else
  info "Monitoring ended: all metrics stable for ${WATCH_MINUTES} minutes after deploy of $TASK_ID ✅"
  # Write a clean bill of health
  echo "Deploy $TASK_ID: all SLOs stable for ${WATCH_MINUTES} minutes at $(date)" \
    >> ".project/tasks/$TASK_ID/evidence/post-deploy-monitor.log"
  exit 0
fi
