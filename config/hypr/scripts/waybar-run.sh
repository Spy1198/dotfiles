#!/usr/bin/env bash
# Start Waybar with the layout of the current desktop (see desklook.py).
cfg=$(python3 "$(dirname "$(readlink -f "$0")")/desklook.py" config)
exec waybar -c "$cfg"
