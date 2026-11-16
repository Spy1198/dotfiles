#!/bin/bash

STATE="$HOME/.cache/hypr-show-desktop"
mkdir -p "$HOME/.cache"

if [ -f "$STATE" ]; then
    while IFS='|' read -r addr workspace; do
        hyprctl dispatch "hl.dsp.window.move({ workspace = \"$workspace\", follow = false, window = \"address:$addr\" })" >/dev/null
    done < "$STATE"

    rm -f "$STATE"
else
    : > "$STATE"

    hyprctl clients -j | jq -r '
        .[]
        | select(.workspace.name != "special:desktop")
        | select(.workspace.id >= 1)
        | "\(.address)|\(.workspace.name)"
    ' > "$STATE"

    while IFS='|' read -r addr workspace; do
        hyprctl dispatch "hl.dsp.window.move({ workspace = \"special:desktop\", follow = false, window = \"address:$addr\" })" >/dev/null
    done < "$STATE"
fi
