#!/usr/bin/env python3
"""Bluetooth popup: paired devices, one-click connect, scan and pair. Talks to BlueZ over D-Bus."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import panelkit as pk  # noqa: E402
from panelkit import Gio, GLib, Gtk  # noqa: E402

BUS = "org.bluez"
AGENT_PATH = "/local/panel/agent"
AGENT_XML = """<node><interface name="org.bluez.Agent1">
<method name="Release"/>
<method name="RequestPinCode"><arg type="o" direction="in"/><arg type="s" direction="out"/></method>
<method name="DisplayPinCode"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
<method name="RequestPasskey"><arg type="o" direction="in"/><arg type="u" direction="out"/></method>
<method name="DisplayPasskey"><arg type="o" direction="in"/><arg type="u" direction="in"/><arg type="q" direction="in"/></method>
<method name="RequestConfirmation"><arg type="o" direction="in"/><arg type="u" direction="in"/></method>
<method name="RequestAuthorization"><arg type="o" direction="in"/></method>
<method name="AuthorizeService"><arg type="o" direction="in"/><arg type="s" direction="in"/></method>
<method name="Cancel"/></interface></node>"""

ICONS = {"audio-headphones": "headphones", "audio-headset": "headphones", "audio-card": "speaker",
         "input-mouse": "mouse", "input-keyboard": "keyboard", "input-gaming": "gamepad", "phone": "phone",
         "computer": "monitor", "video-display": "monitor"}


class BtPanel(pk.Panel):
    app_id = "local.btpanel"
    width = 400

    def build(self, card):
        self.conn = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        self.card = card
        self.busy = set()
        self.error = ""
        self.refresh_id = 0
        self.agent_reg = None
        self.discovering = False
        self.scan_timer = 0
        self.header = pk.header("Bluetooth", "")
        card.append(self.header)
        self.scan_btn = pk.ghost("refresh", "Scan for new devices")
        self.scan_btn.connect("clicked", lambda *_: self.toggle_scan())
        self.spinner = Gtk.Spinner()
        self.power_sw = None
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.append(self.body)
        self.err_lbl = pk.label("", "error")
        self.err_lbl.set_visible(False)
        self.err_lbl.connect("notify::label", lambda w, p: w.set_visible(bool(w.get_text())))
        card.append(self.err_lbl)
        for iface, member, path in (("org.freedesktop.DBus.Properties", "PropertiesChanged", None),
                                    ("org.freedesktop.DBus.ObjectManager", "InterfacesAdded", None),
                                    ("org.freedesktop.DBus.ObjectManager", "InterfacesRemoved", None)):
            self.conn.signal_subscribe(BUS, iface, member, path, None, Gio.DBusSignalFlags.NONE, self.on_signal)
        self.register_agent()
        self.refresh()

    # ------------------------------------------------------------ D-Bus helpers
    def objects(self):
        try:
            r = self.conn.call_sync(BUS, "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects",
                                    None, GLib.VariantType("(a{oa{sa{sv}}})"), 0, 2000, None)
            return r.unpack()[0]
        except GLib.Error:
            return None

    def call(self, path, iface, method, params=None, done=None, timeout=30000):
        def fin(conn, res):
            try:
                conn.call_finish(res)
                err = ""
            except GLib.Error as e:
                err = e.message.split(":", 1)[-1].strip() if e.message else "failed"
            if done:
                done(err)
        self.conn.call(BUS, path, iface, method, params, None, 0, timeout, None, fin)

    def set_prop(self, path, iface, prop, variant):
        self.call(path, "org.freedesktop.DBus.Properties", "Set", GLib.Variant("(ssv)", (iface, prop, variant)))

    def on_signal(self, *_):
        if self.refresh_id:
            GLib.source_remove(self.refresh_id)
        self.refresh_id = GLib.timeout_add(120, self.refresh)

    # ------------------------------------------------------------ pairing agent (just-works)
    def register_agent(self):
        node = Gio.DBusNodeInfo.new_for_xml(AGENT_XML)

        def handle(conn, sender, path, iface, method, params, inv):
            if method == "RequestPinCode":
                inv.return_value(GLib.Variant("(s)", ("0000",)))
            elif method == "RequestPasskey":
                inv.return_value(GLib.Variant("(u)", (0,)))
            else:  # confirmations, authorisations, releases: accept
                inv.return_value(None)
        try:
            self.agent_reg = self.conn.register_object(AGENT_PATH, node.interfaces[0], handle, None, None)
            self.call("/org/bluez", "org.bluez.AgentManager1", "RegisterAgent",
                      GLib.Variant("(os)", (AGENT_PATH, "NoInputNoOutput")))
        except GLib.Error:
            self.agent_reg = None

    def on_close(self):
        if self.discovering:
            self.set_discovery(False)
        if self.agent_reg:
            self.call("/org/bluez", "org.bluez.AgentManager1", "UnregisterAgent", GLib.Variant("(o)", (AGENT_PATH,)))

    # ------------------------------------------------------------ state -> UI
    def refresh(self):
        self.refresh_id = 0
        objs = self.objects()
        pk.clear(self.body)
        for w in (self.scan_btn, self.spinner, self.power_sw):
            if w is not None and w.get_parent() is not None:
                w.get_parent().remove(w)
        if objs is None:
            self.header.sub.set_text("BlueZ is not running")
            self.body.append(pk.label("Start it with: systemctl start bluetooth", "subtle"))
            return False
        adapter = next(((p, i["org.bluez.Adapter1"]) for p, i in objs.items() if "org.bluez.Adapter1" in i), None)
        if adapter is None:
            self.header.sub.set_text("No Bluetooth adapter")
            return False
        apath, ad = adapter
        powered = bool(ad.get("Powered"))
        self.discovering = bool(ad.get("Discovering"))
        devs = [(p, i["org.bluez.Device1"], i.get("org.bluez.Battery1", {})) for p, i in objs.items()
                if "org.bluez.Device1" in i and i["org.bluez.Device1"].get("Adapter") == apath]
        n_conn = sum(1 for _, d, _b in devs if d.get("Connected"))
        self.header.sub.set_text(("%s · %d connected" % (ad.get("Alias", "adapter"), n_conn)) if powered else "Off")
        self.power_sw = pk.switch(powered, lambda s: self.set_prop(apath, "org.bluez.Adapter1", "Powered", GLib.Variant("b", s)))
        if powered:
            self.header.right.append(self.spinner if self.discovering else self.scan_btn)
        self.spinner.set_spinning(self.discovering)
        self.header.right.append(self.power_sw)
        if not powered:
            self.body.append(pk.label("Turn Bluetooth on to see your devices.", "subtle"))
            return False
        paired = sorted((x for x in devs if x[1].get("Paired")), key=lambda x: (not x[1].get("Connected"), x[1].get("Alias", "")))
        near = sorted((x for x in devs if not x[1].get("Paired")), key=lambda x: -(x[1].get("RSSI", -200)))
        self.body.append(pk.section("My devices"))
        if not paired:
            self.body.append(pk.label("No paired devices yet. Press scan, put the device in pairing mode.", "subtle"))
        for path, d, bat in paired:
            self.body.append(self.device_row(path, d, bat, apath))
        if self.discovering or near:
            self.body.append(pk.section("Nearby"))
            if not near:
                self.body.append(pk.label("Searching…", "subtle"))
            for path, d, bat in near[:8]:
                self.body.append(self.device_row(path, d, bat, apath))
        return False

    def device_row(self, path, d, bat, apath):
        name = d.get("Alias") or d.get("Name") or d.get("Address", "?")
        connected, paired = bool(d.get("Connected")), bool(d.get("Paired"))
        sub = "Connected" if connected else ("Paired" if paired else "Not paired")
        if connected and "Percentage" in bat:
            sub += " · %d%%" % bat["Percentage"]
        if not paired and "RSSI" in d:
            sub += " · %d dBm" % d["RSSI"]
        row = pk.Row(ICONS.get(d.get("Icon", ""), "bt"), name, sub, on=connected, active=connected)
        if path in self.busy:
            sp = Gtk.Spinner()
            sp.start()
            row.extra.append(sp)
            return row
        if paired:
            btn = pk.pill("Disconnect" if connected else "Connect", "")
            btn.connect("clicked", lambda *_: self.toggle_connect(path, connected))
            row.extra.append(btn)
            forget = pk.ghost("trash", "Forget this device")
            forget.connect("clicked", lambda *_: self.forget(apath, path))
            row.extra.append(forget)
            row.on_click(lambda: self.toggle_connect(path, connected))
        else:
            btn = pk.pill("Pair")
            btn.connect("clicked", lambda *_: self.pair(path))
            row.extra.append(btn)
        return row

    # ------------------------------------------------------------ actions
    def done_cb(self, path):
        def done(err):
            self.busy.discard(path)
            self.error = err
            self.err_lbl.set_text(err)
            self.refresh()
        return done

    def toggle_connect(self, path, connected):
        self.busy.add(path)
        self.err_lbl.set_text("")
        self.refresh()
        self.call(path, "org.bluez.Device1", "Disconnect" if connected else "Connect", None, self.done_cb(path))

    def forget(self, apath, path):
        self.call(apath, "org.bluez.Adapter1", "RemoveDevice", GLib.Variant("(o)", (path,)), lambda e: self.err_lbl.set_text(e))

    def pair(self, path):
        self.busy.add(path)
        self.err_lbl.set_text("")
        self.refresh()

        def paired(err):
            if err:
                self.done_cb(path)(err)
                return
            self.set_prop(path, "org.bluez.Device1", "Trusted", GLib.Variant("b", True))
            self.call(path, "org.bluez.Device1", "Connect", None, self.done_cb(path))
        self.call(path, "org.bluez.Device1", "Pair", None, paired, timeout=60000)

    def toggle_scan(self):
        self.set_discovery(not self.discovering)

    def set_discovery(self, on):
        objs = self.objects() or {}
        apath = next((p for p, i in objs.items() if "org.bluez.Adapter1" in i), None)
        if not apath:
            return
        self.call(apath, "org.bluez.Adapter1", "StartDiscovery" if on else "StopDiscovery", None)
        if self.scan_timer:
            GLib.source_remove(self.scan_timer)
            self.scan_timer = 0
        if on:  # stop on its own so the radio is not left scanning
            self.scan_timer = GLib.timeout_add_seconds(45, lambda: (self.set_discovery(False), False)[1])


BtPanel().run()
