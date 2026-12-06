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
exec spotify-launcher "$@"
