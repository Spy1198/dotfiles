#!/usr/bin/env python3
"""Build the Kvantum theme (Dolphin and every other Qt app) from the active palette.

Base is KvLibadwaita: rounded, roomy, flat, with overlay scrollbars. Its SVG carries fixed greys and a
blue accent, so those are remapped onto the palette instead of only overriding the colour list.
"""
import os
import re
import sys

H = os.path.expanduser("~")
T = os.environ.get("THEME_DIR", f"{H}/.config/themes")
OUT = os.environ.get("KVANTUM_HOME", f"{H}/.config/Kvantum")
name = sys.argv[1] if len(sys.argv) > 1 else open(f"{T}/.current").read().strip()
P = {}
for line in open(f"{T}/{name}.sh"):
    m = re.match(r'^([A-Z0-9_]+)=(.*)$', line.strip())
    if m:
        P[m.group(1)] = m.group(2).strip('"')
light = P.get("MODE") == "light"
g = lambda k, f: P.get(k, P[f])
VIEW, SIDE, RAISED = g("VD_BG", "BG"), g("VD_SIDE", "BG2"), g("VD_RAISED", "BG2")
TEXT, MUTED, ACC = g("VD_TEXT", "FG"), g("VD_MUTED", "MUTED"), g("VD_ACCENT", "A1")
ON = "ffffff" if light else P["BG"]

base = "KvLibadwaita" if light else "KvLibadwaitaDark"
src = "/usr/share/Kvantum/KvLibadwaita"
if not os.path.exists(f"{src}/{base}.kvconfig"):
    sys.exit(f"missing {src}/{base}.kvconfig")


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def hexs(c):
    return "".join("%02x" % max(0, min(255, round(v))) for v in c)


def mix(a, b, t):
    return [x * (1 - t) + y * t for x, y in zip(rgb(a) if isinstance(a, str) else a, rgb(b) if isinstance(b, str) else b)]


def lum(c):
    return (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255


def remap(m):
    h = m.group(0)[1:].lower()
    c = rgb(h)
    if h in ("3584e4",):
        return "#" + ACC
    if h in ("4990e7",):
        return "#" + hexs(mix(ACC, "ffffff", 0.18))
    if max(c) - min(c) > 14 or h in ("ffffff", "000006"):
        return m.group(0)
    l = lum(c)
    if light:   # greys of the light base: 0.55 (dark edge) .. 1.0 (surface)
        t = max(0.0, min(1.0, (l - 0.55) / 0.45))
        return "#" + hexs(mix(mix(VIEW, MUTED, 0.45), SIDE if t < 0.9 else RAISED, t))
    t = max(0.0, min(1.0, (l - 0.10) / 0.35))
    lo, mid, hi = P["BG"], RAISED, hexs(mix(RAISED, TEXT, 0.30))
    return "#" + hexs(mix(lo, mid, 2 * t) if t < 0.5 else mix(mid, hi, 2 * t - 1))


t = f"Neon{name}"
d = f"{OUT}/{t}"
os.makedirs(d, exist_ok=True)
svg = open(f"{src}/{base}.svg").read()
svg = re.sub(r"#[0-9a-fA-F]{6}\b", remap, svg)
open(f"{d}/{t}.svg", "w").write(svg)

kv = open(f"{src}/{base}.kvconfig").read()
# roomier, glassier Qt: spacing, bigger icons, a touch of window translucency (Hyprland blurs what is behind)
GENERAL = {"toolbar_item_spacing": "6", "toolbar_interior_spacing": "6", "layout_spacing": "8", "layout_margin": "12",
           "scroll_width": "8", "small_icon_size": "18", "toolbar_icon_size": "20", "button_icon_size": "18",
           "translucent_windows": "true", "blurring": "true", "popup_blurring": "true",
           "reduce_window_opacity": "0" if light else "14", "reduce_menu_opacity": "8", "composite": "true",
           "menu_shadow_depth": "18", "animate_states": "true"}
for key, val in GENERAL.items():
    if re.search(rf"^{key}=", kv, re.M):
        kv = re.sub(rf"^{key}=.*$", f"{key}={val}", kv, count=1, flags=re.M)
    else:
        kv = kv.replace("[%General]\n", f"[%General]\n{key}={val}\n", 1)
out, skip, sec = [], False, ""
for line in kv.splitlines():
    if line.startswith("["):
        skip = line.strip() == "[GeneralColors]"
        sec = line.strip()
    if sec == "[ItemView]" and re.match(r"text\.(normal|focus)\.color=", line):
        line = line.split("=")[0] + "=#" + TEXT
    if sec == "[ItemView]" and re.match(r"text\.(press|toggle)\.color=", line):
        line = line.split("=")[0] + "=#" + ON
    if not skip:
        out.append(line)
out.append(f"""
[GeneralColors]
window.color=#{SIDE}
base.color=#{VIEW}
alt.base.color=#{RAISED}
button.color=#{RAISED}
light.color=#{RAISED}
mid.light.color=#{SIDE}
dark.color=#{SIDE}
mid.color=#{SIDE}
highlight.color=#{ACC}
inactive.highlight.color=#{MUTED}
text.color=#{TEXT}
window.text.color=#{TEXT}
button.text.color=#{TEXT}
disabled.text.color=#{MUTED}
tooltip.base.color=#{RAISED}
tooltip.text.color=#{TEXT}
highlight.text.color=#{ON}
link.color=#{P['A4']}
link.visited.color=#{P['A2']}
progress.indicator.text.color=#{ON}
""")
open(f"{d}/{t}.kvconfig", "w").write("\n".join(out) + "\n")
with open(f"{OUT}/kvantum.kvconfig", "w") as f:
    f.write(f"[General]\ntheme={t}\n")
print("kvantum theme:", t)
