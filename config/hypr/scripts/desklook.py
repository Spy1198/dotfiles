#!/usr/bin/env python3
"""Per-desktop look. Desktops 1-4 keep the theme wallpaper and the normal Waybar; desktops 5-10 each get a
generated backdrop (backdrop.py) and a rearranged Waybar.

  desklook.py            listen on Hyprland's event socket and follow the focused desktop
  desklook.py apply      apply the look for the current desktop once (used after a theme switch)
  desklook.py config     (re)write the Waybar config for the current desktop, print its path (used by waybar-run.sh)
"""
import copy
import json
import os
import socket
import subprocess
import sys

HOME = os.path.expanduser("~")
THEMES = os.environ.get("THEME_DIR", f"{HOME}/.config/themes")
BASE = f"{HOME}/.config/waybar/config"
CACHE = f"{HOME}/.cache/desk-backdrops"
ACTIVE = f"{HOME}/.cache/waybar-active.json"
STATE = f"{HOME}/.cache/desklook.state"
HERE = os.path.dirname(os.path.realpath(__file__))


def theme():
    try:
        return open(f"{THEMES}/.current").read().strip()
    except OSError:
        return "cyberpunk"


def wall_of(t):
    try:
        for line in open(f"{THEMES}/{t}.sh"):
            if line.startswith("WALL="):
                return f"{HOME}/Pictures/Wallpapers/" + line.split("=", 1)[1].strip().strip('"\'')
    except OSError:
        pass
    return None


CATS = {"stats": ("cpu", "memory"), "clock": ("clock",), "audio": ("custom/cava", "group/audio"),
        "sys": ("custom/notifications", "network", "battery"), "tray": ("tray",)}

# Theme-level Waybar layouts (BAR= in the theme file; styles live in theme-gen.py).
# arr = (left, center, right) as lists of categories; pos top/bottom; h height; m margins (top, side); sp spacing.
BARS = {
    "pills":     dict(arr=(["stats"], ["clock"], ["audio", "sys", "tray"])),
    "menubar":   dict(arr=(["stats"], [], ["audio", "sys", "tray", "clock"]), h=28, m=(0, 0), sp=4),
    "slab":      dict(arr=(["clock", "stats"], [], ["audio", "sys", "tray"]), h=34, m=(8, 12), sp=6),
    "terminal":  dict(arr=(["audio", "sys", "tray"], ["clock"], ["stats"]), pos="bottom", h=30, m=(6, 10), sp=4),
    "soft":      dict(arr=(["clock"], ["stats"], ["audio", "sys", "tray"]), h=36, m=(10, 16), sp=8),
    "neon":      dict(arr=(["tray", "sys"], ["clock"], ["audio", "stats"]), h=36, m=(8, 14), sp=10),
    "underline": dict(arr=(["clock"], ["audio"], ["stats", "sys", "tray"]), h=32, m=(6, 14), sp=4),
    "crt":       dict(arr=(["audio", "sys", "tray"], [], ["stats", "clock"]), h=26, m=(0, 0), sp=0),
    "glass":     dict(arr=([], ["stats", "audio", "clock", "sys", "tray"], []), pos="bottom", h=38, m=(10, 24), sp=8),
    "bubble":    dict(arr=(["sys", "audio"], ["clock"], ["tray", "stats"]), h=40, m=(12, 20), sp=10),
}


def bar_of(t):
    try:
        for line in open(f"{THEMES}/{t}.sh"):
            if line.startswith("BAR="):
                return line.split("=", 1)[1].strip().strip('"\'')
    except OSError:
        pass
    return "pills"


def split(cfg):
    """module names grouped by category (keeping every module the base config has)."""
    allm = cfg["modules-left"] + cfg["modules-center"] + cfg["modules-right"]
    return {k: [m for m in allm if m in v] for k, v in CATS.items()}


def apply_arrangement(c, arr, pos=None, h=None, m=None, sp=None):
    g = split(c)
    flat = lambda names: [x for n in names for x in g[n]]
    c["modules-left"], c["modules-center"], c["modules-right"] = (flat(x) for x in arr)
    if pos and pos != c.get("position", "top"):
        c["position"] = pos   # the bar's outer margin follows it to the other edge
        c["margin-top"], c["margin-bottom"] = c.get("margin-bottom", 0), c.get("margin-top", 0)
    if h:
        c["height"] = h
    if sp is not None:
        c["spacing"] = sp
    if m:
        top, side = m
        c["margin-top"] = top if c.get("position", "top") == "top" else 0
        c["margin-bottom"] = top if c.get("position") == "bottom" else 0
        c["margin-left"] = c["margin-right"] = side


def layout(d, cfg, theme_bar="pills"):
    """Waybar config for desktop d under the theme's bar design. Same modules everywhere, so the generated
    CSS covers every variant; desktops 5-10 then rearrange it on top."""
    c = copy.deepcopy(cfg)
    spec = BARS.get(theme_bar, BARS["pills"])
    apply_arrangement(c, **spec)
    if d < 5:
        return c
    g = split(c)
    stats, clock, audio, sys_, tray = g["stats"], g["clock"], g["audio"], g["sys"], g["tray"]
    L, C, R = c["modules-left"], c["modules-center"], c["modules-right"]
    flat = lambda *n: [x for k in n for x in g[k]]
    if d == 5:      # mirrored, bottom
        apply_arrangement(c, (["audio", "sys", "tray"], ["clock"], ["stats"]), pos="bottom")
    elif d == 6:    # clock on the left, audio in the middle
        apply_arrangement(c, (["clock"], ["audio"], ["stats", "sys", "tray"]), pos="top")
    elif d == 7:    # bottom, system cluster left, clock right
        apply_arrangement(c, (["sys", "tray"], ["audio"], ["clock", "stats"]), pos="bottom")
    elif d == 8:    # compact, stats centred
        apply_arrangement(c, (["clock"], ["stats"], ["audio", "sys", "tray"]), pos="top", h=30, sp=4)
    elif d == 9:    # everything left, clock alone right
        apply_arrangement(c, (["tray", "sys", "audio", "stats"], [], ["clock"]), pos="top")
    elif d == 10:   # bottom dock-like, clock centred
        apply_arrangement(c, (["stats", "tray"], ["clock"], ["audio", "sys"]), pos="bottom", sp=14)
    return c


def desk_of(ws_id):
    return (ws_id - 1) % 10 + 1


def current_desk():
    try:
        out = subprocess.run(["hyprctl", "-j", "monitors"], capture_output=True, text=True, timeout=3).stdout
        for m in json.loads(out):
            if m.get("focused"):
                i = m["activeWorkspace"]["id"]
                return desk_of(i) if i > 0 else 1
    except Exception:
        pass
    return 1


def write_config(d):
    try:
        cfg = json.load(open(BASE))
    except (OSError, ValueError):
        return None
    os.makedirs(os.path.dirname(ACTIVE), exist_ok=True)
    tmp = ACTIVE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(layout(d, cfg, bar_of(theme())), f, indent=2)
    os.replace(tmp, ACTIVE)
    return ACTIVE


def wallpaper(d):
    t = theme()
    if d >= 5:
        p = f"{CACHE}/{t}-{d}.jpg"
        if not os.path.exists(p):
            subprocess.run([sys.executable, f"{HERE}/backdrop.py", "desk", t, str(d)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(p):
            return p
    return wall_of(t)


def apply(d, force=False):
    last = None
    try:
        last = open(STATE).read().split()
    except OSError:
        pass
    new_layout = write_config(d)
    key = lambda dd, tt: f"{tt}:{dd if dd >= 5 else 0}"
    changed_layout = not last or len(last) < 2 or key(int(last[0]), last[1]) != key(d, theme())
    w = wallpaper(d)
    if w and os.path.exists(w):
        subprocess.run(["awww", "img", "--resize", "crop", "--transition-type", "fade", "--transition-duration", "0.6", w],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if new_layout and (changed_layout or force):
        subprocess.run(["pkill", "-SIGUSR2", "-x", "waybar"])
    with open(STATE, "w") as f:
        f.write(f"{d} {theme()}")


def listen():
    sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    rt = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    s = socket.socket(socket.AF_UNIX)
    s.connect(f"{rt}/hypr/{sig}/.socket2.sock")
    shown = None
    buf = b""
    while True:
        data = s.recv(4096)
        if not data:
            return
        buf += data
        *lines, buf = buf.split(b"\n")
        for line in lines:
            if line.startswith(b"workspacev2>>"):
                try:
                    ws = int(line.split(b">>", 1)[1].split(b",")[0])
                except ValueError:
                    continue
                if ws <= 0:
                    continue
                d = desk_of(ws)
                if d != shown:
                    shown = d
                    apply(d)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "listen"
    if mode == "config":
        print(write_config(current_desk()) or BASE)
    elif mode == "apply":
        apply(current_desk(), force=True)
    else:
        apply(current_desk())
        listen()
