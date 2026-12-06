#!/usr/bin/env python3
"""Wi-Fi popup: toggle, networks by signal, one-click connect, password prompt. Uses nmcli."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import panelkit as pk  # noqa: E402
from panelkit import GLib, Gtk  # noqa: E402


def split_t(line):
    """split an `nmcli -t` line on unescaped colons"""
    return [p.replace("\\:", ":").replace("\\\\", "\\") for p in re.split(r"(?<!\\):", line)]


def wifi_glyph(sig):
    return "wifi4" if sig >= 75 else "wifi3" if sig >= 50 else "wifi2" if sig >= 25 else "wifi1"


class NetPanel(pk.Panel):
    app_id = "local.netpanel"
    width = 400

    def build(self, card):
        self.card = card
        self.prompting = None  # ssid currently asking for a password
        self.busy = set()
        self.header = pk.header("Wi-Fi", "")
        card.append(self.header)
        self.spinner = Gtk.Spinner()
        self.scan_btn = pk.ghost("refresh", "Scan again")
        self.scan_btn.connect("clicked", lambda *_: self.rescan())
        self.power_sw = None
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.append(self.body)
        self.err = pk.label("", "error")
        self.err.set_visible(False)
        card.append(self.err)
        self.refresh()
        self.rescan()
        self.timer = GLib.timeout_add_seconds(6, lambda: (self.refresh() if not self.prompting else None, True)[1])

    def on_close(self):
        GLib.source_remove(self.timer)

    def say(self, text):
        self.err.set_text(text)
        self.err.set_visible(bool(text))

    def nm(self, *args, done=None, stdin=None):
        pk.run_async(["nmcli", *args], done, stdin)

    def rescan(self):
        self.spinner.start()
        self.nm("dev", "wifi", "rescan", done=lambda *_: (self.spinner.stop(), self.refresh()))

    def refresh(self):
        self.nm("-t", "-f", "WIFI", "general", done=self.got_radio)

    def got_radio(self, rc, out, err):
        enabled = out.strip() == "enabled"
        self.radio = enabled
        self.nm("-t", "-f", "NAME,TYPE", "connection", "show",
                done=lambda rc, o, e: self.nm("-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "no",
                                              done=lambda rc2, o2, e2: self.draw(enabled, o, o2)))

    def draw(self, enabled, saved_out, list_out):
        for w in (self.power_sw, self.scan_btn, self.spinner):
            if w is not None and w.get_parent() is not None:
                w.get_parent().remove(w)
        saved = {split_t(l)[0] for l in saved_out.splitlines() if "wireless" in l}
        nets = {}
        for line in list_out.splitlines():
            f = split_t(line)
            if len(f) < 4 or not f[1]:
                continue
            inuse, ssid, sig, sec = f[0] == "*", f[1], int(f[2] or 0), f[3]
            old = nets.get(ssid)
            if old is None or inuse or (not old["inuse"] and sig > old["sig"]):
                nets[ssid] = {"ssid": ssid, "sig": sig, "sec": sec if sec != "--" else "", "inuse": inuse}
        order = sorted(nets.values(), key=lambda n: (not n["inuse"], -n["sig"]))
        cur = next((n for n in order if n["inuse"]), None)
        self.header.sub.set_text("Off" if not enabled else (f"Connected to {cur['ssid']}" if cur else "Not connected"))
        self.power_sw = pk.switch(enabled, lambda s: self.nm("radio", "wifi", "on" if s else "off", done=lambda *_: self.refresh()))
        if enabled:
            self.header.right.append(self.spinner)
            self.header.right.append(self.scan_btn)
        self.header.right.append(self.power_sw)
        pk.clear(self.body)
        if not enabled:
            self.body.append(pk.label("Wi-Fi is off.", "subtle"))
            return
        if not order:
            self.body.append(pk.label("No networks found. Try scanning again.", "subtle"))
        if cur:
            self.body.append(pk.section("Connected"))
            self.body.append(self.net_row(cur, saved))
        rest = [n for n in order if not n["inuse"]]
        if rest:
            self.body.append(pk.section("Available"))
            for n in rest[:10]:
                self.body.append(self.net_row(n, saved))
                if self.prompting == n["ssid"]:
                    self.body.append(self.password_row(n["ssid"]))

    def net_row(self, n, saved):
        sub = ("Connected · " if n["inuse"] else "") + ("Saved · " if n["ssid"] in saved and not n["inuse"] else "") \
            + ("Secured" if n["sec"] else "Open") + " · %d%%" % n["sig"]
        row = pk.Row(wifi_glyph(n["sig"]), n["ssid"], sub, on=n["inuse"], active=n["inuse"])
        if n["sec"]:
            row.extra.append(pk.label(pk.glyph("lock"), "subtle"))
        if n["ssid"] in self.busy:
            sp = Gtk.Spinner()
            sp.start()
            row.extra.append(sp)
        elif n["inuse"]:
            b = pk.pill("Disconnect")
            b.connect("clicked", lambda *_: self.disconnect(n["ssid"]))
            row.extra.append(b)
        else:
            b = pk.pill("Connect")
            b.connect("clicked", lambda *_: self.connect(n, n["ssid"] in saved))
            row.extra.append(b)
            if n["ssid"] in saved:
                f = pk.ghost("trash", "Forget this network")
                f.connect("clicked", lambda *_: self.nm("connection", "delete", "id", n["ssid"], done=lambda *_: self.refresh()))
                row.extra.append(f)
            row.on_click(lambda: self.connect(n, n["ssid"] in saved))
        return row

    def password_row(self, ssid):
        box = Gtk.Box(spacing=8)
        box.set_margin_start(8)
        box.set_margin_end(8)
        entry = Gtk.Entry()
        entry.set_visibility(False)
        entry.set_placeholder_text("Password for " + ssid)
        entry.set_hexpand(True)
        go = pk.pill("Join")
        box.append(entry)
        box.append(go)
        submit = lambda *_: self.join(ssid, entry.get_text())
        entry.connect("activate", submit)
        go.connect("clicked", submit)
        GLib.idle_add(entry.grab_focus)
        return box

    # ------------------------------------------------------------ actions
    def finish(self, ssid):
        def done(rc, out, err):
            self.busy.discard(ssid)
            self.prompting = None
            self.say("" if rc == 0 else (err or out).strip().splitlines()[-1][:80])
            self.refresh()
        return done

    def connect(self, n, is_saved):
        self.say("")
        if is_saved:
            self.busy.add(n["ssid"])
            self.refresh()
            self.nm("connection", "up", "id", n["ssid"], done=self.finish(n["ssid"]))
        elif n["sec"]:
            self.prompting = n["ssid"]
            self.refresh()
        else:
            self.busy.add(n["ssid"])
            self.refresh()
            self.nm("dev", "wifi", "connect", n["ssid"], done=self.finish(n["ssid"]))

    def join(self, ssid, password):
        if not password:
            return
        self.busy.add(ssid)
        self.prompting = None
        self.say("")
        self.refresh()
        # --ask reads the password from stdin, so it never shows up in the process list
        self.nm("--ask", "dev", "wifi", "connect", ssid, done=self.finish(ssid), stdin=password + "\n")

    def disconnect(self, ssid):
        self.nm("connection", "down", "id", ssid, done=lambda *_: self.refresh())


NetPanel().run()
