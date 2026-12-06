#!/usr/bin/env python3
"""Cycle the wallpaper within the active theme.

  wallpaper.py next | prev     step through: the theme's own wallpaper, then six generated backdrops
  wallpaper.py reset           back to the theme's own wallpaper
  wallpaper.py sync            forget the position (theme.sh calls this after a theme switch)

Backdrops come from backdrop.py and are cached in ~/.cache/desk-backdrops, so after the first round
each step is instant.
"""
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
THEMES = os.environ.get("THEME_DIR", f"{HOME}/.config/themes")
CACHE = f"{HOME}/.cache/desk-backdrops"
STATE = f"{HOME}/.cache/wallpaper.state"
HERE = os.path.dirname(os.path.realpath(__file__))
DESKS = (5, 6, 7, 8, 9, 10)


def theme():
    try:
        return open(f"{THEMES}/.current").read().strip()
    except OSError:
        return "cyberpunk"


def hero(t):
    for line in open(f"{THEMES}/{t}.sh"):
        m = re.match(r'^WALL=(.*)$', line.strip())
        if m:
            return f"{HOME}/Pictures/Wallpapers/" + m.group(1).strip('"\'')
    return None


def path_for(t, i):
    if i == 0:
        return hero(t)
    n = DESKS[i - 1]
    p = f"{CACHE}/{t}-{n}.jpg"
    if not os.path.exists(p):
        subprocess.run([sys.executable, f"{HERE}/backdrop.py", "desk", t, str(n)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return p


def index(t):
    try:
        name, i = open(STATE).read().split()
        return int(i) if name == t else 0
    except (OSError, ValueError):
        return 0


def show(t, i):
    p = path_for(t, i)
    if p and os.path.exists(p):
        subprocess.run(["awww", "img", "--resize", "crop", "--transition-type", "fade", "--transition-duration", "0.5", p],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(STATE, "w") as f:
        f.write(f"{t} {i}")


def main(cmd):
    t = theme()
    n = len(DESKS) + 1
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    if cmd == "next":
        show(t, (index(t) + 1) % n)
    elif cmd == "prev":
        show(t, (index(t) - 1) % n)
    elif cmd == "reset":
        show(t, 0)
    elif cmd == "sync":
        with open(STATE, "w") as f:
            f.write(f"{t} 0")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
