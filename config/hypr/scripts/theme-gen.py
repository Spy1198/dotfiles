#!/usr/bin/env python3
import json, os, re, sys

H = os.path.expanduser("~")
T = f"{H}/.config/themes"
name = sys.argv[1] if len(sys.argv) > 1 else open(f"{T}/.current").read().strip()

P = {}
for line in open(f"{T}/{name}.sh"):
    m = re.match(r'^([A-Z0-9_]+)=(.*)$', line.strip())
    if m:
        P[m.group(1)] = m.group(2).strip('"')
light = P.get("MODE") == "light"

def rgb(h):
    return ", ".join(str(int(h[i:i+2], 16)) for i in (0, 2, 4))

def txt(cid):
    return "#" + P["PILL_TEXT"] if "PILL_TEXT" in P else col(role_of(cid))

def col(k):
    return "#" + P[k]

# ---------------- Waybar ----------------
cfg = json.load(open(f"{H}/.config/waybar/config"))
bars = cfg if isinstance(cfg, list) else [cfg]
mods, kids = [], []
for b in bars:
    for k in ("modules-left", "modules-center", "modules-right"):
        for m in b.get(k, []):
            mods.append(m)
            if m.startswith("group/"):
                kids += b.get(m, {}).get("modules", [])

ROLE = {"custom-desk": "A2", "workspaces": "A1", "window": "A2", "clock": "A2", "network": "A4",
        "battery": "A3", "tray": "A1", "backlight": "A3", "temperature": "ERR"}

def role_of(cid):
    if cid in ROLE:
        return ROLE[cid]
    c = cid.lower()
    if "mic" in c:
        return "A2"
    if "bluetooth" in c:
        return "A1"
    if "pulse" in c or "audio" in c:
        return "A3"
    return "A1"

def css_id(n):
    base, _, suffix = n.partition("#")
    if suffix:
        return suffix, "#" + suffix
    if base.startswith("custom/"):
        cid = "custom-" + base[7:]
    elif base.startswith("group/"):
        cid = base[6:]
    else:
        cid = base.split("/")[-1]
    return cid, "#" + cid

pill = P.get("PILL", P["BG2"] if light else P["BG"])
alpha = P.get("PILL_ALPHA", "0.92")
bg = f"rgba({rgb(pill)}, {alpha})"
edge = "rgba(255, 255, 255, 0.45)" if light else None
BAR = P.get("BAR", "pills")
BGC = P["BG2"] if light else P["BG"]


def ra(hexcol, a):
    return f"rgba({rgb(hexcol)}, {a})"


def colour_of(cid):
    """hex (no #) of the role colour for a module, honouring PILL_TEXT (light themes)."""
    t = txt(cid)
    return t[1:]


# window#waybar rules and the per-module template for each bar design. {c} is the module's role colour.
WIN = "background: transparent;"
MOD = ""
EXTRA = ""
if BAR == "pills":
    MOD = "background: {bg}; color: {c}; border: 1px solid {edge}; border-radius: 14px; padding: 3px 14px; margin: 0 4px;"
elif BAR == "menubar":      # macOS menu bar: one translucent strip, no boxes
    WIN = f"background: {ra('ffffff', 0.74)}; border-bottom: 1px solid {ra('000000', 0.10)};"
    MOD = "background: transparent; color: {c}; border: none; border-radius: 6px; padding: 1px 10px; margin: 2px 1px;"
    EXTRA = f"#clock {{ font-weight: bold; }}\n#custom-desk {{ font-weight: bold; background: {ra(P['A1'], 0.16)}; }}\n"
elif BAR == "slab":         # crimson: blocky slabs with a thick accent edge
    MOD = f"background: {ra(pill, 0.95)}; color: {{c}}; border: none; border-left: 4px solid {{c}}; border-radius: 3px; padding: 4px 14px 4px 12px; margin: 0 5px;"
    EXTRA = f"#custom-desk {{ background: {col('A1')}; color: #{BGC}; border-left-color: {col('A3')}; font-weight: bold; }}\n#clock {{ font-size: 15px; font-weight: bold; }}\n"
elif BAR == "terminal":     # matrix: a tmux-style status line, key:value text, inverted session label
    WIN = f"background: #{pill}; border-top: 1px solid {col('A1')};"
    MOD = "background: transparent; color: {c}; border: none; border-radius: 0; padding: 0 12px; margin: 0;"
    EXTRA = f"#custom-desk {{ background: {col('A1')}; color: #{BGC}; font-weight: bold; padding: 0 14px; }}\n#clock {{ font-weight: bold; }}\n"
elif BAR == "soft":         # catppuccin: filled pastel pills with dark text
    MOD = f"background: {{c}}; color: #{BGC}; border: none; border-radius: 99px; padding: 3px 16px; margin: 0 4px; font-weight: bold;"
    EXTRA = f"#clock {{ background: {col('A1')}; padding: 3px 20px; }}\n#custom-desk {{ background: {col('A2')}; }}\n"
elif BAR == "neon":         # synthwave: glowing outlines
    MOD = f"background: {ra(pill, 0.55)}; color: {{c}}; border: 1px solid {{c}}; border-radius: 10px; padding: 3px 14px; margin: 0 5px; box-shadow: 0 0 10px {{cglow}}, inset 0 0 6px {{cglow2}}; text-shadow: 0 0 6px {{cglow}};"
    EXTRA = f"#clock {{ font-size: 16px; font-weight: bold; padding: 3px 22px; box-shadow: 0 0 16px {ra(P['A1'], 0.7)}, inset 0 0 8px {ra(P['A1'], 0.3)}; }}\n"
elif BAR == "underline":    # nord: flat strip, accent underline per module
    WIN = f"background: {ra(pill, 0.84)}; border-radius: 12px;"
    MOD = "background: transparent; color: {c}; border: none; border-bottom: 2px solid {c}; border-radius: 0; padding: 2px 12px; margin: 3px 6px;"
    EXTRA = f"#custom-desk {{ border-bottom: 3px solid {col('A2')}; color: {col('A2')}; font-weight: bold; padding: 2px 16px; }}\n#clock {{ font-weight: bold; }}\n"
elif BAR == "crt":          # amber: phosphor status line, inverted desktop and clock blocks, ruled separators
    WIN = f"background: #{pill}; border-bottom: 1px solid {ra(P['A1'], 0.7)};"
    MOD = f"background: transparent; color: {{c}}; border: none; border-right: 1px solid {ra(P['A1'], 0.28)}; border-radius: 0; padding: 0 14px; margin: 0; text-shadow: 0 0 6px {ra(P['A1'], 0.55)}; font-weight: bold;"
    EXTRA = (f"#custom-desk, #clock {{ background: {col('A1')}; color: #{BGC}; border-right: none; text-shadow: none; padding: 0 16px; }}\n"
             f"#battery.critical {{ background: {col('ERR')}; color: #{BGC}; }}\n")
elif BAR == "glass":        # ocean: translucent bubbles, centred dock
    MOD = f"background: {ra(pill, 0.62)}; color: {{c}}; border: 1px solid {{cdim}}; border-radius: 18px; padding: 4px 16px; margin: 0 4px;"
elif BAR == "bubble":       # sakura: roomy rounded pills with a soft pink ring
    MOD = f"background: {ra(pill, 0.88)}; color: {{c}}; border: 2px solid {{cdim}}; border-radius: 22px; padding: 4px 18px; margin: 0 5px;"
    EXTRA = f"#custom-desk {{ background: {col('A1')}; color: #{BGC}; border-color: {col('A1')}; font-weight: bold; padding: 4px 16px; }}\n"
else:
    MOD = "background: {bg}; color: {c}; border: 1px solid {edge}; border-radius: 14px; padding: 3px 14px; margin: 0 4px;"

css = f"""* {{
  font-family: "JetBrainsMono Nerd Font";
  font-size: 13px;
  border: none;
  border-radius: 0;
  min-height: 0;
}}
window#waybar {{ {WIN} color: {col('FG')}; }}
tooltip {{ background: {col('BG')}; border: 1px solid {col('A1')}; border-radius: 10px; }}
tooltip label {{ color: {col('FG')}; }}
"""

seen = set()
for n in mods:
    cid, sel = css_id(n)
    if sel in seen:
        continue
    seen.add(sel)
    c = txt(cid)
    ch = c[1:]
    body = MOD.format(bg=bg, c=c, edge=edge or c, cglow=ra(ch, 0.6), cglow2=ra(ch, 0.25), cdim=ra(ch, 0.5))
    css += f"\n{sel} {{\n  {body}\n}}\n"

for n in kids:
    cid, sel = css_id(n)
    if sel in seen:
        continue
    seen.add(sel)
    css += f"""
{sel} {{
  background: transparent;
  color: {txt(cid)};
  border: none;
  padding: 0 8px;
  margin: 0;
  text-shadow: none;
  box-shadow: none;
}}
"""

if BAR == "soft":   # the drawer children sit inside a filled pill, so they take the dark text colour
    for n in kids:
        cid, sel = css_id(n)
        css += f"{sel} {{ color: #{BGC}; }}\n"

css += EXTRA
css += f"""
#workspaces {{ padding: 2px 6px; }}
#workspaces button {{ padding: 0 8px; margin: 0 2px; color: {col('MUTED')}; background: transparent; border-radius: 10px; }}
#workspaces button.active {{ color: {col('BG2') if light else col('BG')}; background: {col('A1')}; }}
#workspaces button.urgent {{ color: {col('BG')}; background: {col('ERR')}; }}
#workspaces button:hover {{ background: {col('BG')}; color: {col('A2')}; }}
#window.empty {{ background: transparent; border: none; padding: 0; margin: 0; }}
#battery.critical {{ color: {col('ERR')}; border-color: {col('ERR')}; }}
#network.disconnected {{ color: {col('ERR')}; }}
"""
open(f"{H}/.config/waybar/style.css", "w").write(css)

# ---------------- kitty ----------------
black = P["FG"] if light else P["BG2"]
white = P["MUTED"] if light else P["FG"]
pal = [black, P["ERR"], P["A4"], P["A3"], P["A1"], P["A2"], P["A1"], white]
bright = [P["MUTED"], P["ERR"], P["A4"], P["A3"], P["A1"], P["A2"], P["A1"], white]
k = f"""foreground #{P['FG']}
background #{P.get('KITTY_BG', P['BG'])}
background_opacity {P.get('KITTY_OPACITY', '1.0')}
cursor #{P['A1']}
cursor_text_color #{P['BG']}
selection_foreground #{P['BG']}
selection_background #{P['A1']}
url_color #{P['A4']}
active_border_color #{P['A1']}
inactive_border_color #{P['MUTED']}
"""
for i, v in enumerate(pal):
    k += f"color{i} #{v}\n"
for i, v in enumerate(bright):
    k += f"color{i+8} #{v}\n"
open(f"{H}/.config/kitty/theme.conf", "w").write(k)
print("ok", name)
