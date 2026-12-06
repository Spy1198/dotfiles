#!/usr/bin/env bash
# Waybar custom module: prints the current desktop number (1-10, both monitors share them) as JSON
# whenever the workspace changes.
SOCK="$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock"
emit() {
  id=$(hyprctl -j monitors | jq -r '.[]|select(.focused)|.activeWorkspace.id')
  [ "$id" -gt 0 ] 2>/dev/null || return
  d=$(( (id - 1) % 10 + 1 ))
  printf '{"text":"%s","tooltip":"Desktop %s","class":"desk%s"}\n' "$d" "$d" "$d"
}
emit
socat -U - "UNIX-CONNECT:$SOCK" | while read -r line; do
  case "$line" in workspacev2*|focusedmon*) emit ;; esac
done
