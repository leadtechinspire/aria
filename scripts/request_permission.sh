#!/usr/bin/env bash
# =============================================================================
# request_permission.sh — An agent asks Aria for a permission (rule 20).
#
# Agents never self-grant. To use a tool, touch a path outside their scope lock,
# perform a destructive/production action, or change model, an agent files a
# request here; Aria decides with scripts/aria_permissions.py. Default is deny.
#
# Usage:
#   scripts/request_permission.sh <TASK-ID> <agent-slug> <permission> ["reason"]
#
# Example:
#   scripts/request_permission.sh TASK-1001 backend-lead \
#     "run db/migrations against staging" "need to verify the backfill on real data"
# =============================================================================
set -euo pipefail

TASK_ID="${1:-}"
AGENT="${2:-}"
PERMISSION="${3:-}"
REASON="${4:-}"

if [ -z "$TASK_ID" ] || [ -z "$AGENT" ] || [ -z "$PERMISSION" ]; then
  echo "Usage: $0 <TASK-ID> <agent-slug> <permission> [\"reason\"]" >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TASK_DIR="$ROOT/.project/tasks/$TASK_ID"
if [ ! -d "$TASK_DIR" ]; then
  echo "ERROR: task '$TASK_ID' not found ($TASK_DIR)" >&2
  exit 1
fi

PERM_DIR="$TASK_DIR/permissions"
mkdir -p "$PERM_DIR"

TS="$(date -u +"%Y%m%dT%H%M%SZ")"
REQ_ID="${AGENT}-${TS}"
REQ_FILE="$PERM_DIR/${REQ_ID}.request"

cat > "$REQ_FILE" <<EOF
id: ${REQ_ID}
agent: ${AGENT}
permission: ${PERMISSION}
reason: ${REASON}
status: pending
requested_at: $(date -u +"%Y-%m-%dT%H:%M:%SZ")
decided_by:
decided_at:
note:
EOF

echo "Permission request filed: ${REQ_ID}"
echo "  $REQ_FILE"
echo "Aria decides with:"
echo "  python3 scripts/aria_permissions.py --task $TASK_ID --list"
echo "  python3 scripts/aria_permissions.py --task $TASK_ID --grant $REQ_ID --note \"...\""
echo "Do not proceed until status is 'granted'."
