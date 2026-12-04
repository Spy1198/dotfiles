#!/usr/bin/env bash
# Toggle: disable every monitor except the focused one; run again to restore.
# Needs the Lua manager (hyprland.lua): `hyprctl keyword` is not available there.
state="${XDG_RUNTIME_DIR:-/tmp}/hypr-gamemode"
if [ -f "$state" ]; then
  hyprctl reload >/dev/null # re-reads hyprland.lua, which brings the monitors back
  rm -f "$state"
  notify-send "Game mode OFF"
else
  for m in $(hyprctl monitors -j | jq -r '.[] | select(.focused==false) | .name'); do
    out=$(hyprctl eval "hl.monitor({ output = \"$m\", disabled = true })" 2>&1)
    if [ "$out" != "ok" ]; then
      notify-send "Game mode failed" "$m: $out"
      echo "gamemode-toggle: $m: $out" >&2
      exit 1
    fi
  done
  touch "$state"
  notify-send "Game mode ON"
fi
