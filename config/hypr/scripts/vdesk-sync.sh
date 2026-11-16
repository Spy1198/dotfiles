#!/usr/bin/env bash
LEFT="eDP-1"
RIGHT="HDMI-A-1"
OFFSET=10
SOCK="$XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket2.sock"
LOCK="${XDG_RUNTIME_DIR:-/tmp}/vdesk-sync.lock"
# 0.55+ (Lua manager): dispatch args are Lua expressions; the socket2 events are unchanged.
fmon() { printf 'dispatch hl.dsp.focus({ monitor = "%s" })' "$1"; }
fws()  { printf 'dispatch hl.dsp.focus({ workspace = "%s" })' "$1"; }

sync() {
  sleep 0.15
  json=$(hyprctl monitors -j)
  focused=$(jq -r '.[]|select(.focused)|.name' <<<"$json")
  id=$(jq -r '.[]|select(.focused)|.activeWorkspace.id' <<<"$json")
  [ "$id" -gt 0 ] 2>/dev/null || return
  d=$(( (id - 1) % OFFSET + 1 ))
  if [ "$focused" = "$LEFT" ]; then other=$RIGHT; t=$((d + OFFSET))
  elif [ "$focused" = "$RIGHT" ]; then other=$LEFT; t=$d
  else return; fi
  oid=$(jq -r --arg m "$other" '.[]|select(.name==$m)|.activeWorkspace.id' <<<"$json")
  [ -z "$oid" ] && return
  [ "$oid" = "$t" ] && return
  hyprctl --batch "$(fmon "$other") ; $(fws "$t") ; $(fmon "$focused")" >/dev/null
}

socat -U - "UNIX-CONNECT:$SOCK" | while read -r line; do
  case "$line" in
    workspacev2*) ( flock -n 9 && sync ) 9>"$LOCK" & ;;
  esac
done
