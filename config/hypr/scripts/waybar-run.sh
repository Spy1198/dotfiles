#!/usr/bin/env bash
# Start Waybar with the config for the active theme (see barcfg.py).
cfg=$(python3 "$(dirname "$(readlink -f "$0")")/barcfg.py")
exec waybar -c "$cfg"
