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


def layout(d, cfg):
    """Return the Waybar config for desktop d (1-4: unchanged). Same modules everywhere, so the generated
    CSS still covers every variant; only placement, spacing and the bar's edge change."""
    c = copy.deepcopy(cfg)
    L, C, R = (c["modules-left"], c["modules-center"], c["modules-right"])
    stats = [m for m in L]          # cpu, memory
    clock = [m for m in C]
    tail = [m for m in R if m != "tray"]
    tray = [m for m in R if m == "tray"]
    audio = [m for m in tail if m in ("custom/cava", "group/audio")]
    sys_ = [m for m in tail if m not in audio]
    if d == 5:      # bar at the bottom, everything mirrored
        c["position"] = "bottom"
        c["modules-left"], c["modules-center"], c["modules-right"] = audio + sys_ + tray, clock, stats
    elif d == 6:    # clock on the left, audio in the middle, stats on the right
        c["modules-left"], c["modules-center"], c["modules-right"] = clock, audio, stats + sys_ + tray
    elif d == 7:    # bottom, system cluster left, clock right
        c["position"] = "bottom"
        c["modules-left"], c["modules-center"], c["modules-right"] = sys_ + tray, audio, clock + stats
    elif d == 8:    # compact: stats centred, everything else to the right, tighter spacing
        c["spacing"] = 4
        c["height"] = 30
        c["modules-left"], c["modules-center"], c["modules-right"] = clock, stats, audio + sys_ + tray
    elif d == 9:    # all on the left, clock alone on the right
        c["modules-left"], c["modules-center"], c["modules-right"] = tray + sys_ + audio + stats, [], clock
    elif d == 10:   # bottom, roomy, clock centred
        c["position"] = "bottom"
        c["spacing"] = 14
        c["modules-left"], c["modules-center"], c["modules-right"] = stats + tray, clock, audio + sys_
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
        json.dump(layout(d, cfg) if d >= 5 else cfg, f, indent=2)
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
    changed_layout = not last or (last[0] >= "5") != (d >= 5) or (d >= 5 and last[0] != str(d))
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
