#!/usr/bin/env bash
# usage: vdesk.sh go N | next | prev | grow | shrink | movenext | moveprev
# Hyprland 0.55+ (Lua manager): `hyprctl dispatch` / `--batch dispatch` take Lua
# expressions (hl.dsp.*), not the old "workspace 3" strings.
LEFT="eDP-1"
RIGHT="HDMI-A-1"
OFFSET=10
STATE="$HOME/.cache/vdesk_max"
mkdir -p "$HOME/.cache"
[ -f "$STATE" ] || echo 6 > "$STATE"
MAX=$(cat "$STATE")

monitors=$(hyprctl monitors -j)
has() { jq -e --arg m "$1" 'any(.[]; .name==$m)' <<<"$monitors" >/dev/null; }

focused=$(jq -r '.[]|select(.focused)|.name' <<<"$monitors")
id=$(jq -r '.[]|select(.focused)|.activeWorkspace.id' <<<"$monitors")
cur=$(( (id - 1) % OFFSET + 1 ))

# Lua dispatcher helpers
fmon() { printf 'dispatch hl.dsp.focus({ monitor = "%s" })' "$1"; }
fws()  { printf 'dispatch hl.dsp.focus({ workspace = "%s" })' "$1"; }

goto() {
  d=$1
  if has "$LEFT" && has "$RIGHT"; then
    hyprctl --batch "$(fmon "$LEFT") ; $(fws "$d") ; $(fmon "$RIGHT") ; $(fws "$((d+OFFSET))") ; $(fmon "$focused")" >/dev/null
  elif has "$LEFT"; then
    hyprctl dispatch "hl.dsp.focus({ workspace = \"$d\" })" >/dev/null
  else
    hyprctl dispatch "hl.dsp.focus({ workspace = \"$((d+OFFSET))\" })" >/dev/null
  fi
}

move_to() {
  d=$1
  if [ "$focused" = "$RIGHT" ]; then t=$((d + OFFSET)); else t=$d; fi
  hyprctl dispatch "hl.dsp.window.move({ workspace = $t, follow = true })" >/dev/null
  goto "$d"
}

case "$1" in
  go)       goto "$2" ;;
  next)     goto $(( cur % MAX + 1 )) ;;
  prev)     goto $(( (cur + MAX - 2) % MAX + 1 )) ;;
  movenext) move_to $(( cur % MAX + 1 )) ;;
  moveprev) move_to $(( (cur + MAX - 2) % MAX + 1 )) ;;
  grow)     [ "$MAX" -lt 10 ] && echo $((MAX+1)) > "$STATE"; goto $((MAX+1 > 10 ? 10 : MAX+1)) ;;
  shrink)   [ "$MAX" -gt 1 ] && echo $((MAX-1)) > "$STATE"; goto 1 ;;
esac
