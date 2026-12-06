#!/usr/bin/env python3
import os, re, sys
H = os.path.expanduser("~")
T = f"{H}/.config/themes"
name = sys.argv[1] if len(sys.argv) > 1 else open(f"{T}/.current").read().strip()
P = {}
for line in open(f"{T}/{name}.sh"):
    m = re.match(r'^([A-Z0-9_]+)=(.*)$', line.strip())
    if m:
        P[m.group(1)] = m.group(2).strip('"')
light = P.get("MODE") == "light"
g = lambda k, f: "#" + P.get(k, P[f])
BG, SIDE, RAISED = g("VD_BG", "BG"), g("VD_SIDE", "BG2"), g("VD_RAISED", "BG2")
TEXT, MUTED, ACC = g("VD_TEXT", "FG"), g("VD_MUTED", "MUTED"), g("VD_ACCENT", "A1")
LINK, ERR = "#" + P["A4"], "#" + P["ERR"]
ON = "#ffffff" if light else "#" + P["BG"]

V = {
    "--background-primary": BG, "--background-secondary": SIDE,
    "--background-secondary-alt": SIDE, "--background-tertiary": SIDE,
    "--background-base-lowest": SIDE, "--background-base-lower": SIDE,
    "--background-base-low": BG, "--background-surface-high": RAISED,
    "--background-floating": RAISED, "--background-mod-subtle": RAISED,
    "--background-mod-normal": RAISED, "--background-mod-strong": RAISED,
    "--chat-background-default": BG, "--channeltextarea-background": RAISED,
    "--input-background": RAISED,
    "--bg-base-primary": BG, "--bg-base-secondary": SIDE, "--bg-base-tertiary": SIDE,
    "--bg-surface-raised": RAISED, "--bg-surface-overlay": RAISED,
    "--text-normal": TEXT, "--text-default": TEXT, "--text-strong": TEXT,
    "--header-primary": TEXT, "--header-secondary": MUTED,
    "--text-muted": MUTED, "--text-secondary": MUTED, "--text-tertiary": MUTED,
    "--channels-default-name": TEXT, "--channels-default-label-color": MUTED,
    "--channel-icon": MUTED, "--interactive-muted": MUTED,
    "--interactive-normal": MUTED, "--interactive-hover": ACC, "--interactive-active": ACC,
    "--interactive-icon-default": MUTED, "--interactive-icon-hover": ACC,
    "--brand-500": ACC, "--brand-experiment": ACC, "--text-link": LINK,
    "--status-danger": ERR,
}

def rgba(h, a):
    h = h.lstrip("#")
    return "rgba(%d, %d, %d, %s)" % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

FG_ = TEXT
# the variables Discord's current client actually defines (taken from its stylesheets), grouped by role
V.update({
    # page and panel surfaces
    "--background-base": BG, "--background-base-low": BG, "--home-background": BG, "--chat-background": BG,
    "--dynamic-background-base": BG, "--background-primary": BG,
    "--background-base-lower": SIDE, "--background-base-lowest": SIDE, "--app-frame-background": SIDE,
    "--background-elevated-base": SIDE, "--modal-footer-background": SIDE,
    "--background-surface-higher": RAISED, "--background-surface-highest": RAISED, "--floating-background": RAISED,
    "--modal-background": RAISED, "--input-background-default": RAISED, "--embed-background": RAISED,
    "--card-background-default": RAISED, "--background-tinted": RAISED, "--background-tinted-base": RAISED,
    "--bg-1": BG, "--bg-2": SIDE, "--bg-3": RAISED, "--bg-4": RAISED,
    # hover / pressed overlays
    "--background-mod-subtle": rgba(TEXT, 0.05), "--background-mod-normal": rgba(TEXT, 0.08),
    "--background-mod-strong": rgba(TEXT, 0.12), "--background-mod-muted": rgba(TEXT, 0.04),
    "--background-highlight": rgba(ACC, 0.10), "--background-elevated-highlight": rgba(ACC, 0.10),
    "--background-tinted-highlight": rgba(ACC, 0.10), "--background-press": rgba(ACC, 0.16),
    "--background-elevated-press": rgba(ACC, 0.16), "--background-tinted-press": rgba(ACC, 0.16),
    "--list-row-hover-bg": rgba(ACC, 0.10), "--list-row-active-bg": rgba(ACC, 0.18),
    "--interactive-background-hover": rgba(ACC, 0.10), "--interactive-background-active": rgba(ACC, 0.16),
    "--interactive-background-selected": rgba(ACC, 0.18),
    # messages: hover, the reply highlight, @mentions
    "--message-background-hover": rgba(TEXT, 0.04), "--message-hover": rgba(TEXT, 0.04),
    "--message-highlight-background-default": rgba(ACC, 0.10), "--message-highlight-background-hover": rgba(ACC, 0.14),
    "--message-mentioned-background-default": rgba(ACC, 0.12), "--message-mentioned-background-hover": rgba(ACC, 0.16),
    "--message-reacted-background-default": rgba(ACC, 0.16),
    "--message-automod-background-default": rgba(ERR, 0.10), "--message-automod-background-hover": rgba(ERR, 0.14),
    "--mention-background": rgba(ACC, 0.20), "--mention-foreground": ACC, "--mention-hover": rgba(ACC, 0.32),
    "--mention": ACC, "--highlight": rgba(ACC, 0.20),
    # accent (buttons like Add Friend, selected pills, links)
    "--brand-360": ACC, "--text-brand": ACC, "--background-brand": ACC, "--background-accent": ACC,
    "--control-primary-background-default": ACC, "--control-primary-background-hover": ACC,
    "--control-primary-background-active": ACC, "--control-primary-text-default": ON,
    "--redesign-button-primary-background": ACC, "--redesign-button-primary-pressed-background": ACC,
    "--redesign-button-primary-text": ON, "--redesign-button-active-background": ACC,
    "--redesign-button-active-pressed-background": ACC, "--redesign-button-active-text": ON,
    "--redesign-button-selected-background": rgba(ACC, 0.18), "--redesign-button-selected-pressed-background": rgba(ACC, 0.26),
    "--redesign-button-selected-text": ACC,
    "--control-secondary-background-default": rgba(TEXT, 0.08), "--control-secondary-background-hover": rgba(TEXT, 0.14),
    "--control-secondary-background-active": rgba(TEXT, 0.18), "--control-secondary-text-default": TEXT,
    "--redesign-button-secondary-background": rgba(TEXT, 0.08), "--redesign-button-secondary-pressed-background": rgba(TEXT, 0.16),
    "--redesign-button-secondary-text": TEXT,
    # text, borders, scrollbars
    "--text-subtle": MUTED, "--chat-text-muted": MUTED, "--channel-text-area-placeholder": MUTED,
    "--input-placeholder-text-default": MUTED, "--input-text-default": TEXT,
    "--interactive-text-default": MUTED, "--interactive-text-hover": TEXT, "--interactive-text-active": TEXT,
    "--interactive-icon-active": ACC,
    "--border-subtle": rgba(TEXT, 0.08), "--border-normal": rgba(TEXT, 0.12), "--border-strong": rgba(TEXT, 0.20),
    "--app-frame-border": rgba(ACC, 0.30),
    "--scrollbar-auto-thumb": rgba(TEXT, 0.22), "--scrollbar-auto-track": "transparent",
    "--scrollbar-thin-thumb": rgba(TEXT, 0.22), "--scrollbar-thin-track": "transparent",
    "--scrollbar-auto-scrollbar-color-thumb": rgba(TEXT, 0.22), "--scrollbar-auto-scrollbar-color-track": "transparent",
})
body = "\n".join(f"  {k}: {v} !important;" for k, v in V.items())
css = ":root, html, body, .visual-refresh, .theme-dark, .theme-light, .theme-darker, .theme-midnight {\n" + body + "\n}\n"
css += f'''
[class*="sidebar_"], [class*="panels_"], [class*="guilds_"], [class*="members_"],
[class*="userProfileOuter"], [class*="profilePanel"], [class*="userPanelOuter"] {{ background: {SIDE} !important; }}
[class*="chatContent_"] {{ background: {BG} !important; }}
[class*="title_"][class*="container_"] {{ background: {SIDE} !important; }}
[class*="markup_"], [class*="messageContent_"] {{ color: {TEXT} !important; }}
[class*="username_"] {{ color: {ACC} !important; }}
[class*="timestamp_"], [class*="repliedTextContent_"] {{ color: {MUTED} !important; }}
[class*="searchBar_"], [class*="channelTextArea_"], [class*="scrollableContainer_"] {{
  background: {RAISED} !important; color: {TEXT} !important; border-radius: 12px;
}}
[class*="placeholder_"] {{ color: {MUTED} !important; }}
[class*="lookFilled"], [class*="userProfile"] button, [class*="userProfile"] [role="button"] {{
  background: {ACC} !important; color: {ON} !important; border-radius: 10px;
}}
[class*="vc-rdb"], [class*="vc-rdb"] * {{ background-color: {RAISED} !important; color: {TEXT} !important; }}
'''
css += f'''
[class*="peopleList_"], [class*="people_"], [class*="friendsRow"], [class*="homeWrapper"], [class*="nowPlayingColumn"] {{ background: {BG} !important; }}
[class*="peopleListItem"]:hover, [class*="friendsRow"]:hover {{ background: {rgba(ACC, 0.10)} !important; }}
[class*="sectionTitle_"] {{ background: transparent !important; color: {MUTED} !important; }}
[class*="replying_"], [class*="replyBar_"], [class*="mentioned_"] {{ background: {rgba(ACC, 0.10)} !important; }}
[class*="replying_"]::before, [class*="mentioned_"]::before, [class*="replying_"] [class*="highlight"] {{ background-color: {ACC} !important; }}
[class*="replyBar_"], [class*="replyBar"] {{ background: {RAISED} !important; color: {TEXT} !important; }}
[class*="replyBar_"] * {{ color: {MUTED}; }}
'''
css += open(f"{H}/.config/themes/vesktop-extra.css").read().replace("@BG@", BG).replace("@TEXT@", TEXT).replace("@SIDE@", SIDE).replace("@RAISED@", RAISED) if os.path.exists(f"{H}/.config/themes/vesktop-extra.css") else ""
os.makedirs(f"{H}/.config/vesktop/settings", exist_ok=True)
open(f"{H}/.config/vesktop/settings/quickCss.css", "w").write(css)
print("vesktop ok", name)
