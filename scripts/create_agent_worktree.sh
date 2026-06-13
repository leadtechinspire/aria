#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 TASK-1234 agent-name" >&2
  exit 2
fi

TASK_ID="$1"
AGENT="$2"
BRANCH="agent/${TASK_ID}/${AGENT}"
ROOT="$(git rev-parse --show-toplevel)"
WORKTREE_ROOT="${ROOT}/.worktrees/${TASK_ID}"
TARGET="${WORKTREE_ROOT}/${AGENT}"

mkdir -p "$WORKTREE_ROOT"
if git show-ref --verify --quiet "refs/heads/${BRANCH}"; then
  git worktree add "$TARGET" "$BRANCH"
else
  git worktree add -b "$BRANCH" "$TARGET"
fi

echo "Worktree: $TARGET"
echo "Branch:   $BRANCH"
