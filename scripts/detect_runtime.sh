#!/usr/bin/env bash
# =============================================================================
# detect_runtime.sh — Print the active agent runtime.
#
# Honors PROJECT_RUNTIME; otherwise (auto) detects which agent CLI is installed,
# in the order defined in .project/config/runtimes.yaml (detect_order). Falls
# back to "manual" if none is found.
#
# Usage:  scripts/detect_runtime.sh
# =============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 -c "import sys; sys.path.insert(0, '${ROOT}/scripts'); import select_model as s; print(s.resolve_runtime())"
