#!/usr/bin/env bash
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"

command -v rsync >/dev/null || { echo "Install rsync first: sudo pacman -S rsync"; exit 1; }

# The repo has moved to hyprland.lua. Until it is installed, a sync would delete it (rsync
# --delete) and bring the old hyprlang-era scripts back.
if [ -f "$REPO/config/hypr/hyprland.lua" ] && [ ! -f "$CONF/hypr/hyprland.lua" ]; then
  echo "Refusing to sync: the repo has config/hypr/hyprland.lua but $CONF/hypr/hyprland.lua does not exist." >&2
  echo "Syncing now would delete the Lua config and new scripts from the repo." >&2
  echo "Install first (./install.sh --configs, then log out and in), then run sync.sh again." >&2
  exit 1
fi

for dir in "$REPO"/config/*/; do
  name="$(basename "$dir")"
  if [ ! -d "$CONF/$name" ]; then
    echo "skip $name (not found in $CONF)"
    continue
  fi
  rsync -a --delete \
    --exclude='*.bak' --exclude='*.bak[0-9]*' --exclude='*.pre-cleanup' --exclude='*.bak*' \
    --exclude='*.kvconfig.txt' --exclude='*.log' --exclude='backup/' \
    --exclude='.current' --exclude='theme.lua' --exclude='rain-color' --exclude='fx' \
    "$CONF/$name/" "$dir"
done

grep -rIl --null "$HOME" "$REPO/config" | xargs -0 -r sed -i "s|$HOME|__HOME__|g"

echo "Synced. Review with: git -C $REPO status --short"
