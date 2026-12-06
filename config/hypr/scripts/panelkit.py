"""Shared look for the popup panels (Bluetooth, audio, Wi-Fi, power).

Colours come from the active theme (~/.config/themes/.current + <name>.sh) every time a panel
opens, so a panel is always in the current theme and nothing here needs a sed pass.
Import with:  sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
"""
import json
import os
import re
import subprocess
import time
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

HOME = os.path.expanduser("~")
THEMES = os.environ.get("THEME_DIR", f"{HOME}/.config/themes")
RUNTIME = os.environ.get("XDG_RUNTIME_DIR", "/tmp")

# Nerd Font (Material Design) glyphs
G = {
    "bt": 0xF00AF, "bt_on": 0xF00B1, "bt_off": 0xF00B2, "headphones": 0xF02CB, "mouse": 0xF037D,
    "keyboard": 0xF030C, "phone": 0xF011C, "gamepad": 0xF0297, "speaker": 0xF04C3, "monitor": 0xF0379,
    "vol": 0xF057E, "vol_off": 0xF0581, "mic": 0xF036C, "mic_off": 0xF036D, "app": 0xF0A07,
    "wifi1": 0xF091F, "wifi2": 0xF0922, "wifi3": 0xF0925, "wifi4": 0xF0928, "wifi_off": 0xF092D,
    "lock": 0xF033E, "check": 0xF012C, "refresh": 0xF0450, "close": 0xF0156, "bright": 0xF00E0,
    "battery": 0xF0079, "eth": 0xF0200, "trash": 0xF01B4, "plug": 0xF06A5,
}


def glyph(name):
    return chr(G[name])


def palette():
    try:
        name = open(f"{THEMES}/.current").read().strip()
    except OSError:
        name = "cyberpunk"
    P = {"BG": "0d0221", "BG2": "1a0b3d", "FG": "d0f7ff", "A1": "00f0ff", "A2": "ff00a0",
         "A3": "fcee09", "A4": "05d9e8", "ERR": "ff2a6d", "MUTED": "8f7fb5", "ROUNDING": "12", "MODE": "dark"}
    try:
        for line in open(f"{THEMES}/{name}.sh"):
            m = re.match(r"^([A-Z0-9_]+)=(.*)$", line.strip())
            if m:
                P[m.group(1)] = m.group(2).strip('"')
    except OSError:
        pass
    P["NAME"] = name
    return P


def rgb(h):
    return ", ".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def build_css(P):
    r = int(P.get("ROUNDING", "12"))
    r = max(r, 8) + 4
    c = {k: P[k] for k in ("BG", "BG2", "FG", "A1", "A2", "A3", "A4", "ERR", "MUTED")}
    light = P.get("MODE") == "light"
    shadow = "rgba(0,0,0,0.20)" if light else "rgba(0,0,0,0.55)"
    on = c["BG"]  # text on top of an accent fill
    return f"""
window.panel {{ background: transparent; }}
.shell {{ margin: 18px; }}
.card {{
  background: rgba({rgb(c['BG'])}, 0.92);
  border: 1px solid rgba({rgb(c['A1'])}, 0.55);
  border-radius: {r}px; padding: 18px;
  box-shadow: 0 12px 36px {shadow}, 0 0 22px rgba({rgb(c['A1'])}, 0.18);
}}
label {{ color: #{c['FG']}; font-family: "JetBrainsMono Nerd Font"; font-size: 13px; }}
.title {{ font-size: 18px; font-weight: 800; }}
.subtle {{ color: #{c['MUTED']}; font-size: 11px; }}
.section {{ color: #{c['MUTED']}; font-size: 10px; font-weight: 800; letter-spacing: 2px; margin: 12px 4px 2px 4px; }}
.row {{
  background: rgba({rgb(c['BG2'])}, 0.78); border: 1px solid transparent;
  border-radius: {r - 4}px; padding: 9px 11px; margin: 3px 0; transition: all 140ms ease;
}}
.row:hover {{ background: rgba({rgb(c['A1'])}, 0.14); border-color: rgba({rgb(c['A1'])}, 0.38); }}
.row.active {{ border-color: rgba({rgb(c['A1'])}, 0.75); background: rgba({rgb(c['A1'])}, 0.13); }}
.avatar {{
  background: rgba({rgb(c['A1'])}, 0.15); color: #{c['A1']}; border-radius: 99px;
  font-size: 18px; transition: all 140ms ease; padding: 0;
}}
.avatar.on {{ background: #{c['A1']}; color: #{on}; }}
.row-name {{ font-weight: 700; }}
.chip {{ background: rgba({rgb(c['A2'])}, 0.16); color: #{c['A2']}; border-radius: 99px; padding: 1px 8px; font-size: 10px; font-weight: 800; }}
.chip label {{ color: #{c['A2']}; font-size: 10px; }}
button {{ min-height: 0; min-width: 0; box-shadow: none; text-shadow: none; }}
button.pill {{
  background: rgba({rgb(c['A1'])}, 0.16); border: 1px solid rgba({rgb(c['A1'])}, 0.45);
  border-radius: 99px; padding: 4px 14px; transition: all 140ms ease;
}}
button.pill label {{ color: #{c['A1']}; font-weight: 800; font-size: 12px; }}
button.pill:hover {{ background: #{c['A1']}; }}
button.pill:hover label {{ color: #{on}; }}
button.pill.dim {{ background: transparent; border-color: rgba({rgb(c['FG'])}, 0.16); }}
button.pill.dim label {{ color: #{c['MUTED']}; }}
button.pill.dim:hover {{ background: rgba({rgb(c['A1'])}, 0.16); }}
button.pill.dim:hover label {{ color: #{c['A1']}; }}
button.danger {{ background: rgba({rgb(c['ERR'])}, 0.12); border-color: rgba({rgb(c['ERR'])}, 0.45); }}
button.danger label {{ color: #{c['ERR']}; }}
button.danger:hover {{ background: #{c['ERR']}; }}
button.ghost {{ background: transparent; border: none; padding: 4px 8px; border-radius: 99px; }}
button.ghost label {{ color: #{c['MUTED']}; font-size: 15px; }}
button.ghost:hover {{ background: rgba({rgb(c['A1'])}, 0.16); }}
button.ghost:hover label {{ color: #{c['A1']}; }}
switch {{
  background: rgba({rgb(c['FG'])}, 0.16); border: none; border-radius: 99px;
  min-width: 46px; min-height: 26px; transition: all 160ms ease;
}}
switch:checked {{ background: linear-gradient(90deg, #{c['A1']}, #{c['A2']}); }}
switch slider {{ background: #{c['FG']}; border-radius: 99px; min-width: 20px; min-height: 20px; margin: 3px; border: none; box-shadow: 0 1px 4px rgba(0,0,0,0.4); }}
scale trough {{ min-height: 6px; background: rgba({rgb(c['FG'])}, 0.16); border-radius: 99px; border: none; }}
scale highlight {{ background: linear-gradient(90deg, #{c['A1']}, #{c['A2']}); border-radius: 99px; border: none; }}
scale slider {{ min-width: 16px; min-height: 16px; margin: -5px 0; background: #{c['FG']}; border-radius: 99px; border: none; box-shadow: 0 0 0 3px rgba({rgb(c['A1'])}, 0.40); }}
scale.muted highlight {{ background: rgba({rgb(c['MUTED'])}, 0.7); }}
entry {{
  background: rgba({rgb(c['BG2'])}, 0.9); color: #{c['FG']}; border: 1px solid rgba({rgb(c['A1'])}, 0.4);
  border-radius: 99px; padding: 5px 12px; min-height: 0; box-shadow: none;
}}
entry:focus-within {{ border-color: #{c['A1']}; }}
spinner {{ color: #{c['A1']}; }}
.error {{ color: #{c['ERR']}; }}
.error label {{ color: #{c['ERR']}; font-size: 11px; }}
separator {{ background: rgba({rgb(c['FG'])}, 0.10); min-height: 1px; margin: 8px 0; }}
"""


def make_avatar(glyph_name, on=False):
    lbl = Gtk.Label(label=glyph(glyph_name), xalign=0.5, yalign=0.5)
    lbl.add_css_class("avatar")
    if on:
        lbl.add_css_class("on")
    lbl.set_size_request(38, 38)
    lbl.set_halign(Gtk.Align.START)
    lbl.set_valign(Gtk.Align.CENTER)
    lbl.glyph = lbl
    return lbl


def pill(text, kind=""):
    b = Gtk.Button(label=text)
    b.add_css_class("pill")
    if kind:
        b.add_css_class(kind)
    b.set_valign(Gtk.Align.CENTER)
    return b


def ghost(glyph_name, tooltip=""):
    b = Gtk.Button(label=glyph(glyph_name))
    b.add_css_class("ghost")
    b.set_valign(Gtk.Align.CENTER)
    if tooltip:
        b.set_tooltip_text(tooltip)
    return b


def section(text):
    lbl = Gtk.Label(label=text.upper(), xalign=0)
    lbl.add_css_class("section")
    return lbl


def label(text, css=None, xalign=0.0, **kw):
    lbl = Gtk.Label(label=text, xalign=xalign, **kw)
    if css:
        for c in css.split():
            lbl.add_css_class(c)
    return lbl


def clear(box):
    child = box.get_first_child()
    while child:
        nxt = child.get_next_sibling()
        box.remove(child)
        child = nxt


class Row(Gtk.Box):
    """avatar | title + subtitle | extra widgets"""

    def __init__(self, glyph_name, title, subtitle="", on=False, active=False):
        super().__init__(spacing=12)
        self.add_css_class("row")
        if active:
            self.add_css_class("active")
        self.avatar = make_avatar(glyph_name, on)
        self.append(self.avatar)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        text.set_hexpand(True)
        text.set_valign(Gtk.Align.CENTER)
        self.title = label(title, "row-name", ellipsize=3, max_width_chars=26)
        self.sub = label(subtitle, "subtle", ellipsize=3, max_width_chars=34)
        text.append(self.title)
        if subtitle:
            text.append(self.sub)
        self.append(text)
        self.extra = Gtk.Box(spacing=6)
        self.extra.set_valign(Gtk.Align.CENTER)
        self.append(self.extra)

    def on_click(self, fn):
        g = Gtk.GestureClick()
        g.connect("released", lambda *_: fn())
        self.add_controller(g)
        self.set_cursor(Gdk.Cursor.new_from_name("pointer"))


class Panel(Gtk.Application):
    """One-window popup. Subclasses set app_id/width and implement build(card)."""
    app_id = "local.panel"
    width = 380

    def __init__(self):
        super().__init__(application_id=self.app_id)
        self.win = None
        self._stamp = f"{RUNTIME}/{self.app_id}.closed"

    def do_activate(self):
        if self.win is not None:  # launched again while open: act as a toggle
            self.win.close()
            return
        try:  # the click that closed us by focus loss also launched us: stay closed
            if time.time() - float(open(self._stamp).read()) < 0.4:
                self.quit()
                return
        except (OSError, ValueError):
            pass
        P = palette()
        css = Gtk.CssProvider()
        css.load_from_string(build_css(P))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        win = Gtk.ApplicationWindow(application=self)
        self.win = win
        win.add_css_class("panel")
        win.set_decorated(False)
        win.set_resizable(False)
        win.set_default_size(self.width + 36, -1)
        shell = Gtk.Box()
        shell.add_css_class("shell")
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        card.add_css_class("card")
        card.set_hexpand(True)
        shell.append(card)
        win.set_child(shell)
        self.P = P
        self.build(card)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", lambda c, k, kc, m: win.close() if k == Gdk.KEY_Escape else False)
        win.add_controller(keys)
        win.connect("close-request", self._closing)
        GLib.timeout_add(900, self._arm)
        self._last = None
        GLib.timeout_add(120, self._watch)
        win.present()

    def _watch(self):
        """Hyprland keeps a floating window's centre when it grows, which pushes it up off the
        screen. Whenever our size changes, pin the top-right corner under the bar again."""
        if self.win is None:
            return False
        size = (self.win.get_width(), self.win.get_height())
        if size != self._last and size[0] > 1:
            self._last = size
            self.place(size[0])
        return True

    def place(self, width):
        try:
            mons = json.loads(subprocess.run(["hyprctl", "-j", "monitors"], capture_output=True, text=True, timeout=1).stdout)
            m = next((m for m in mons if m.get("focused")), mons[0])
            x = int(m["x"] + m["width"] / m["scale"] - width + 6)
            y = int(m["y"] + 30)
            subprocess.run(["hyprctl", "dispatch", f'hl.dsp.window.move({{ x = {x}, y = {y}, window = "class:{self.app_id}" }})'],
                           capture_output=True, timeout=1)
        except Exception:
            pass

    def _arm(self):
        if self.win is None:
            return False
        self.win.connect("notify::is-active", lambda w, p: None if w.is_active() else w.close())
        return False

    def _closing(self, *_):
        self.win = None
        try:
            open(self._stamp, "w").write(str(time.time()))
        except OSError:
            pass
        self.on_close()
        return False

    def build(self, card):
        raise NotImplementedError

    def on_close(self):
        pass


def header(title, subtitle=""):
    box = Gtk.Box(spacing=10)
    text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    text.set_hexpand(True)
    text.append(label(title, "title"))
    box.sub = label(subtitle, "subtle")
    text.append(box.sub)
    box.append(text)
    box.right = Gtk.Box(spacing=8)
    box.right.set_valign(Gtk.Align.CENTER)
    box.append(box.right)
    return box


def switch(active, cb):
    sw = Gtk.Switch()
    sw.set_active(active)
    sw.set_valign(Gtk.Align.CENTER)
    sw.connect("state-set", lambda s, state: (cb(state), False)[1])
    return sw


def run_async(argv, done=None, stdin=None):
    """run a command without blocking the UI; done(returncode, stdout, stderr) on the main loop."""
    flags = Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE
    if stdin is not None:
        flags |= Gio.SubprocessFlags.STDIN_PIPE
    p = Gio.Subprocess.new(argv, flags)

    def fin(proc, res):
        try:
            _ok, out, err = proc.communicate_utf8_finish(res)
        except GLib.Error as e:
            out, err = "", str(e)
        if done:
            done(proc.get_exit_status(), out or "", err or "")
    p.communicate_utf8_async(stdin, None, fin)
    return p
