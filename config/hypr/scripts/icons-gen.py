#!/usr/bin/env python3
"""Folder icons in the theme's accent colour.

Builds ~/.local/share/icons/NeonIcons, a thin theme on top of Papirus-Dark (Papirus-Light for light themes)
whose folder and home icons point at Papirus' variant nearest to the palette's accent. Dolphin and the other
KDE/Qt apps pick it up through kdeglobals (apps-extra.py writes that).
"""
import configparser
import os
import re
import sys

H = os.path.expanduser("~")
T = os.environ.get("THEME_DIR", f"{H}/.config/themes")
OUT = os.environ.get("ICONS_OUT", f"{H}/.local/share/icons/NeonIcons")
SRC_ROOT = os.environ.get("ICONS_SRC", "/usr/share/icons")
name = sys.argv[1] if len(sys.argv) > 1 else open(f"{T}/.current").read().strip()
P = {}
for line in open(f"{T}/{name}.sh"):
    m = re.match(r'^([A-Z0-9_]+)=(.*)$', line.strip())
    if m:
        P[m.group(1)] = m.group(2).strip('"')
light = P.get("MODE") == "light"
base = "Papirus-Light" if light else "Papirus-Dark"
SRC = f"{SRC_ROOT}/{base}"
if not os.path.isdir(SRC):
    sys.exit(f"{base} is not installed (papirus-icon-theme)")

COLORS = {"blue": (33, 150, 243), "bluegrey": (96, 125, 139), "brown": (121, 85, 72), "carmine": (198, 40, 40),
          "cyan": (0, 188, 212), "darkcyan": (0, 131, 143), "deeporange": (255, 87, 34), "green": (76, 175, 80),
          "indigo": (63, 81, 181), "magenta": (171, 71, 188), "orange": (255, 152, 0), "pink": (233, 30, 99),
          "red": (244, 67, 54), "teal": (0, 150, 136), "violet": (149, 117, 205), "yellow": (255, 193, 7)}
acc = tuple(int(P["A1"][i:i + 2], 16) for i in (0, 2, 4))
color = min(COLORS, key=lambda c: sum((a - b) ** 2 for a, b in zip(acc, COLORS[c])))

# start clean: only remove symlinks and index files this script made
if os.path.isdir(OUT):
    for root, dirs, files in os.walk(OUT, topdown=False):
        for f in files:
            fp = os.path.join(root, f)
            if os.path.islink(fp) or f == "index.theme":
                os.unlink(fp)
        for d in dirs:
            try:
                os.rmdir(os.path.join(root, d))
            except OSError:
                pass

pat = re.compile(rf"^(folder|user)-{color}(-(.+))?\.svg$")
made, sections = 0, []
idx = configparser.RawConfigParser(strict=False)
idx.optionxform = str
idx.read(f"{SRC}/index.theme")
for sec in idx.sections():
    if not sec.endswith("/places"):
        continue
    pdir = f"{SRC}/{sec}"
    if not os.path.isdir(pdir):
        continue
    os.makedirs(f"{OUT}/{sec}", exist_ok=True)
    got = False
    for fn in os.listdir(pdir):
        m = pat.match(fn)
        if not m:
            continue
        kind, rest = m.group(1), m.group(3)
        new = f"{kind}.svg" if rest is None else f"{kind}-{rest}.svg"
        os.symlink(f"{pdir}/{fn}", f"{OUT}/{sec}/{new}")
        made += 1
        got = True
    base_folder = f"{pdir}/folder-{color}.svg"
    if os.path.exists(base_folder):  # plain directories are looked up as inode-directory
        os.symlink(base_folder, f"{OUT}/{sec}/inode-directory.svg")
        made += 1
        got = True
    if got:
        sections.append(sec)

with open(f"{OUT}/index.theme", "w") as f:
    f.write(f"[Icon Theme]\nName=NeonIcons\nComment=Papirus with {color} folders ({name})\n"
            f"Inherits={base},breeze-dark,hicolor\nDirectories={','.join(sections)}\n")
    for sec in sections:
        f.write(f"\n[{sec}]\n")
        for k in ("Size", "Scale", "Context", "Type", "MinSize", "MaxSize"):
            if idx.has_option(sec, k):
                f.write(f"{k}={idx.get(sec, k)}\n")
print(f"icons: {color} folders on {base} ({made} links)")
