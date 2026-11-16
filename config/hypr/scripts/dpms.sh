#!/usr/bin/env bash
# usage: dpms.sh on|off
# Turns the monitors on/off. Tries the Lua dispatcher first (Hyprland Lua manager,
# 0.55+); if the running session is still on the legacy hyprlang manager the Lua
# call does not return "ok", so fall back to the old "dispatch dpms" syntax.
# Used by hypridle.conf. The fallback can be deleted once everything runs Lua.
case "$1" in
  on)  action=enable;  legacy=on ;;
  off) action=disable; legacy=off ;;
  *)   echo "usage: ${0##*/} on|off" >&2; exit 2 ;;
esac

out=$(hyprctl dispatch "hl.dsp.dpms({ action = \"$action\" })" 2>&1)
if [ "$out" != "ok" ]; then
  hyprctl dispatch dpms "$legacy" >/dev/null
fi
