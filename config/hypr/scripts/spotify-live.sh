#!/usr/bin/env bash
# Start Spotify. A crashed or killed Spotify can leave a Chromium profile lock behind, and if the
# machine's hostname changed since (DHCP can hand out a transient one) Spotify then exits at once
# without a window. Remove the lock when the process that owns it is gone.
L="$HOME/.cache/spotify/SingletonLock"
if [ -L "$L" ]; then
  pid=$(readlink "$L"); pid=${pid##*-}
  if ! [ -d "/proc/$pid" ]; then
    unlink "$HOME/.cache/spotify/SingletonLock" 2>/dev/null
    unlink "$HOME/.cache/spotify/SingletonCookie" 2>/dev/null
    unlink "$HOME/.cache/spotify/SingletonSocket" 2>/dev/null
  fi
fi
# # Start Spotify with a localhost-only DevTools port so theme.sh can recolour it live (spotify-inject.py).
# CONF="$HOME/.config/spotify-launcher.conf"
# if [ -f "$CONF" ] && ! grep -q remote-debugging-port "$CONF"; then
#   sed -i 's|^extra_arguments = \[\(.*\)\]|extra_arguments = [\1, "--remote-debugging-port=9222"]|' "$CONF"
#   grep -q remote-debugging-port "$CONF" || printf 'extra_arguments = ["--no-proxy-config", "--remote-debugging-port=9222"]\n' >> "$CONF"
# elif [ ! -f "$CONF" ]; then
#   printf '[spotify]\nextra_arguments = ["--no-proxy-config", "--remote-debugging-port=9222"]\n' > "$CONF"
# fi
exec spotify-launcher "$@"
