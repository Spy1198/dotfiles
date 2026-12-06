#!/usr/bin/env python3
"""Power popup: battery, brightness, power profile, auto-lock."""
import glob
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import panelkit as pk  # noqa: E402
from panelkit import GLib, Gtk  # noqa: E402


def run(*args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=2).stdout.strip()
    except Exception:
        return ""


def read(path):
    try:
        return open(path).read().strip()
    except OSError:
        return ""


def battery():
    for d in glob.glob("/sys/class/power_supply/BAT*"):
        cap = read(d + "/capacity")
        if cap:
            return int(cap), read(d + "/status")
    return None, ""


def brightness():
    try:
        return int(run("brightnessctl", "-m").split(",")[3].rstrip("%"))
    except Exception:
        return 50


def idle_running():
    return subprocess.run(["pgrep", "-x", "hypridle"], capture_output=True).returncode == 0


PROFILES = (("power-saver", "Saver"), ("balanced", "Balanced"), ("performance", "Performance"))


class PowerPanel(pk.Panel):
    app_id = "local.powerpanel"
    width = 340

    def build(self, card):
        self.pending = None
        cap, status = battery()
        card.append(pk.header("Power", "" if cap is None else f"Battery {cap}% · {status.lower()}"))

        card.append(pk.section("Display"))
        row = Gtk.Box(spacing=10)
        row.add_css_class("row")
        row.append(pk.make_avatar("bright"))
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 100, 1)
        scale.set_draw_value(False)
        scale.set_hexpand(True)
        scale.set_valign(Gtk.Align.CENTER)
        scale.set_value(brightness())
        self.pct = pk.label("%d%%" % scale.get_value(), "subtle", xalign=1.0)
        self.pct.set_size_request(38, -1)
        scale.connect("value-changed", self.on_brightness)
        row.append(scale)
        row.append(self.pct)
        card.append(row)

        if run("powerprofilesctl", "get"):
            card.append(pk.section("Power profile"))
            box = Gtk.Box(spacing=8, homogeneous=True)
            box.add_css_class("row")
            self.profile_btns = {}
            current = run("powerprofilesctl", "get")
            for key, text in PROFILES:
                b = pk.pill(text)
                b.connect("clicked", lambda _b, k=key: self.set_profile(k))
                self.profile_btns[key] = b
                box.append(b)
            card.append(box)
            self.mark_profile(current)

        card.append(pk.section("Session"))
        row = pk.Row("plug", "Auto-lock", "Lock and dim when idle")
        row.extra.append(pk.switch(idle_running(), self.on_autolock))
        card.append(row)

    def mark_profile(self, current):
        for k, b in self.profile_btns.items():
            (b.remove_css_class if k == current else b.add_css_class)("dim")

    def set_profile(self, key):
        pk.run_async(["powerprofilesctl", "set", key], lambda *_: self.mark_profile(key))

    def on_brightness(self, scale):
        value = int(scale.get_value())
        self.pct.set_text("%d%%" % value)
        if self.pending:
            GLib.source_remove(self.pending)

        def apply():
            pk.run_async(["brightnessctl", "-n", "set", f"{value}%"])
            self.pending = None
            return False
        self.pending = GLib.timeout_add(60, apply)

    def on_autolock(self, active):
        if active:
            if not idle_running():
                subprocess.Popen(["hypridle"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run(["pkill", "-x", "hypridle"])


PowerPanel().run()
