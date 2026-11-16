#!/bin/bash

STATE="$HOME/.cache/hypr-minimized"
mkdir -p "$HOME/.cache"

if [ -s "$STATE" ]; then
    LINE=$(tail -n 1 "$STATE")
    ADDR="${LINE%%|*}"
    WORKSPACE="${LINE#*|}"

    sed -i '$d' "$STATE"

    hyprctl dispatch "hl.dsp.window.move({ workspace = \"$WORKSPACE\", follow = false, window = \"address:$ADDR\" })" >/dev/null
else
    WINDOW=$(hyprctl activewindow -j)
    ADDR=$(echo "$WINDOW" | jq -r '.address')
    WORKSPACE=$(echo "$WINDOW" | jq -r '.workspace.name')

    if [ -n "$ADDR" ] && [ "$ADDR" != "0x0" ]; then
        echo "$ADDR|$WORKSPACE" >> "$STATE"
        hyprctl dispatch "hl.dsp.window.move({ workspace = \"special:minimized\", follow = false, window = \"address:$ADDR\" })" >/dev/null
    fi
fi
