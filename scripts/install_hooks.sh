#!/usr/bin/env bash
# Installs git hooks into .git/hooks/
set -euo pipefail
GREEN='\033[0;32m'; NC='\033[0m'
HOOKS_SRC="scripts/hooks"
HOOKS_DEST=".git/hooks"

if [ ! -d "$HOOKS_DEST" ]; then
  echo "ERROR: .git/hooks not found. Run from the repo root." >&2
  exit 1
fi

for hook in "$HOOKS_SRC"/*; do
  name=$(basename "$hook")
  dest="$HOOKS_DEST/$name"
  cp "$hook" "$dest"
  chmod +x "$dest"
  echo -e "${GREEN}[hooks]${NC} Installed: $name → $dest"
done

echo -e "\n${GREEN}[hooks]${NC} All git hooks installed."
