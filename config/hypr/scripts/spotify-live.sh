#!/usr/bin/env bash
# Kept only so an old ~/.local/share/applications/spotify-launcher.desktop that still points
# here keeps working. It used to start `spicetify watch -s` 8 s after launch; that command
# restarts Spotify itself and the restart does not come back, so Spotify closed ~10 s after
# starting (reproduced from a terminal and from the compositor). Live CSS reload is gone;
# theme.sh applies the theme with `spicetify apply`, which takes effect on the next start.
exec spotify-launcher "$@"
