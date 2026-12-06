#!/usr/bin/env python3
"""Sound popup: output/input volume, switch devices, per-app volume. Uses pactl (PipeWire-pulse)."""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import panelkit as pk  # noqa: E402
from panelkit import GLib, Gtk  # noqa: E402


def pactl(*args):
    try:
        out = subprocess.run(["pactl", *args], capture_output=True, text=True, timeout=2).stdout
        return out.strip()
    except Exception:
        return ""


def plist(kind):
    try:
        return json.loads(pactl("-f", "json", "list", kind) or "[]")
    except ValueError:
        return []


def percent(item):
    vols = item.get("volume", {})
    if not vols:
        return 0
    return int(round(sum(int(v["value_percent"].rstrip("%")) for v in vols.values()) / len(vols)))


def dev_glyph(item):
    name = (item.get("name", "") + item.get("properties", {}).get("device.icon_name", "")).lower()
    if "bluez" in name or "headphone" in name or "headset" in name:
        return "headphones"
    if "hdmi" in name or "display" in name:
        return "monitor"
    return "speaker"


class AudioPanel(pk.Panel):
    app_id = "local.audiopanel"
    width = 400

    def build(self, card):
        self.card = card
        self.pending = {}
        self.last_user = 0.0
        self.sig = None
        self.sliders = {}  # key -> (scale, pct label, mute button)
        self.header = pk.header("Sound", "")
        card.append(self.header)
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.append(self.body)
        self.refresh()
        self.timer = GLib.timeout_add(1500, self.refresh)

    def on_close(self):
        GLib.source_remove(self.timer)

    # ------------------------------------------------------------ data
    def snapshot(self):
        sinks = plist("sinks")
        sources = [s for s in plist("sources") if s.get("properties", {}).get("device.class") != "monitor"
                   and not s["name"].endswith(".monitor")]
        apps = plist("sink-inputs")
        return sinks, sources, apps, pactl("get-default-sink"), pactl("get-default-source")

    def refresh(self):
        sinks, sources, apps, dsink, dsource = self.snapshot()
        sig = (tuple((s["name"], s["name"] == dsink) for s in sinks), tuple((s["name"], s["name"] == dsource) for s in sources),
               tuple(a["index"] for a in apps))
        cur = next((s for s in sinks if s["name"] == dsink), None)
        self.header.sub.set_text(cur["description"] if cur else "No output device")
        if sig != self.sig:
            self.sig = sig
            self.rebuild(sinks, sources, apps, dsink, dsource)
        elif time.time() - self.last_user > 1.2:  # just keep sliders in sync (not while the user is dragging)
            for key, item in [("sink", cur)] + [("source", next((s for s in sources if s["name"] == dsource), None))] \
                    + [("app%d" % a["index"], a) for a in apps]:
                if item is not None and key in self.sliders:
                    self.set_widgets(key, percent(item), item.get("mute", False))
        return True

    def set_widgets(self, key, pct, muted):
        scale, lbl, btn = self.sliders[key]
        scale.handler_block_by_func(self.on_scale)
        scale.set_value(pct)
        scale.handler_unblock_by_func(self.on_scale)
        lbl.set_text("%d%%" % pct)
        (scale.add_css_class if muted else scale.remove_css_class)("muted")
        btn.set_label(pk.glyph(btn.kind + ("_off" if muted else "")))

    # ------------------------------------------------------------ UI
    def slider_row(self, key, kind, pct, muted, name=None):
        """kind is the glyph name ('vol' or 'mic'); the button toggles mute."""
        box = Gtk.Box(spacing=10)
        box.add_css_class("row")
        btn = pk.ghost(kind + ("_off" if muted else ""), "Mute / unmute")
        btn.kind = kind
        btn.connect("clicked", lambda *_: self.toggle_mute(key))
        box.append(btn)
        mid = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        mid.set_hexpand(True)
        if name:
            mid.append(pk.label(name, "row-name", ellipsize=3, max_width_chars=30))
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        scale.set_draw_value(False)
        scale.set_hexpand(True)
        scale.set_valign(Gtk.Align.CENTER)
        scale.key = key
        scale.set_value(pct)
        if muted:
            scale.add_css_class("muted")
        scale.connect("value-changed", self.on_scale)
        mid.append(scale)
        box.append(mid)
        lbl = pk.label("%d%%" % pct, "subtle", xalign=1.0)
        lbl.set_size_request(38, -1)
        box.append(lbl)
        self.sliders[key] = (scale, lbl, btn)
        return box

    def rebuild(self, sinks, sources, apps, dsink, dsource):
        pk.clear(self.body)
        self.sliders = {}
        cur = next((s for s in sinks if s["name"] == dsink), None)
        src = next((s for s in sources if s["name"] == dsource), None)
        self.body.append(pk.section("Output"))
        if cur:
            self.body.append(self.slider_row("sink", "vol", percent(cur), cur.get("mute", False)))
        if len(sinks) > 1:
            for s in sinks:
                if s["name"] == dsink:
                    continue
                row = pk.Row(dev_glyph(s), s["description"], "Click to switch output")
                row.on_click(lambda n=s["name"]: self.switch("sink", n))
                self.body.append(row)
        if src:
            self.body.append(pk.section("Input"))
            self.body.append(self.slider_row("source", "mic", percent(src), src.get("mute", False), src["description"]))
            for s in sources:
                if s["name"] == dsource:
                    continue
                row = pk.Row("mic", s["description"], "Click to use this microphone")
                row.on_click(lambda n=s["name"]: self.switch("source", n))
                self.body.append(row)
        if apps:
            self.body.append(pk.section("Apps"))
            for a in apps:
                p = a.get("properties", {})
                name = p.get("application.name") or p.get("media.name") or "Stream"
                self.body.append(self.slider_row("app%d" % a["index"], "vol", percent(a), a.get("mute", False), name))
        self.items = {"sink": ("sink", dsink), "source": ("source", dsource)}
        for a in apps:
            self.items["app%d" % a["index"]] = ("sink-input", str(a["index"]))

    # ------------------------------------------------------------ actions
    def target(self, key):
        return self.items.get(key)

    def on_scale(self, scale):
        self.last_user = time.time()
        key, pct = scale.key, int(scale.get_value())
        self.sliders[key][1].set_text("%d%%" % pct)
        if key in self.pending:
            GLib.source_remove(self.pending[key])

        def apply():
            self.pending.pop(key, None)
            kind, ident = self.target(key)
            pk.run_async(["pactl", f"set-{kind}-volume", ident, f"{pct}%"])
            return False
        self.pending[key] = GLib.timeout_add(60, apply)

    def toggle_mute(self, key):
        self.last_user = time.time()
        kind, ident = self.target(key)
        pk.run_async(["pactl", f"set-{kind}-mute", ident, "toggle"], lambda *_: setattr(self, "sig", None))
        GLib.timeout_add(250, self.refresh)

    def switch(self, kind, name):
        pk.run_async(["pactl", f"set-default-{kind}", name], lambda *_: self.refresh())


AudioPanel().run()
