#!/usr/bin/env python3
"""Wallpaper overlay effect, chosen per theme (FX= in the theme file; theme.sh writes ~/.config/hypr/fx).

Effects: rain, snow, embers, matrix, fireflies, stars, scan, bubbles, petals (none = this is not started).
Runs as click-through layer-shell windows between the wallpaper and your windows.
"""
import math
import os
import random

import cairo
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gdk, GLib, Gtk, Gtk4LayerShell as LS  # noqa: E402

HOME = os.path.expanduser("~")


def load():
    """fx file: 'effect r g b'; falls back to the old rain-color file."""
    try:
        w = open(f"{HOME}/.config/hypr/fx").read().split()
        return w[0], [float(x) for x in w[1:4]]
    except Exception:
        try:
            return "rain", [float(x) for x in open(f"{HOME}/.config/hypr/rain-color").read().split()][:3]
        except Exception:
            return "rain", [0.0, 0.94, 1.0]


EFFECT, COLOR = load()
R = random.Random()


class Base(Gtk.DrawingArea):
    fps = 30

    def __init__(self):
        super().__init__()
        self.w, self.h = 1920, 1080
        self.t = 0.0
        self.init()
        self.set_draw_func(self.paint)
        GLib.timeout_add(int(1000 / self.fps), self.tick)

    def tick(self):
        self.t += 1.0 / self.fps
        self.step()
        self.queue_draw()
        return True

    def paint(self, area, cr, w, h):
        self.w, self.h = w, h
        self.draw(cr)

    def col(self, cr, a):
        cr.set_source_rgba(COLOR[0], COLOR[1], COLOR[2], a)


class Rain(Base):
    def init(self):
        self.drops = [self.new(True) for _ in range(160)]

    def new(self, anywhere=False):
        y = R.uniform(0, self.h) if anywhere else R.uniform(-300, 0)
        return [R.uniform(0, self.w), y, R.uniform(14, 30), R.uniform(12, 30), R.uniform(0.12, 0.45)]

    def step(self):
        for d in self.drops:
            d[1] += d[2]
            d[0] += d[2] * 0.12
            if d[1] > self.h:
                d[:] = self.new()

    def draw(self, cr):
        cr.set_line_width(1.3)
        for x, y, s, l, a in self.drops:
            self.col(cr, a)
            cr.move_to(x, y)
            cr.line_to(x + l * 0.12, y + l)
            cr.stroke()


class Snow(Base):
    def init(self):
        self.f = [self.new(True) for _ in range(120)]

    def new(self, anywhere=False):
        # x, y, speed, radius, phase, alpha
        return [R.uniform(0, self.w), R.uniform(0, self.h) if anywhere else R.uniform(-60, 0),
                R.uniform(0.8, 2.6), R.uniform(1.2, 3.8), R.uniform(0, 6.28), R.uniform(0.35, 0.85)]

    def step(self):
        for f in self.f:
            f[1] += f[2]
            f[0] += math.sin(self.t * 0.9 + f[4]) * 0.6
            if f[1] > self.h + 10:
                f[:] = self.new()

    def draw(self, cr):
        for x, y, s, r, p, a in self.f:
            self.col(cr, a)
            cr.arc(x, y, r, 0, 6.2832)
            cr.fill()


class Embers(Base):
    def init(self):
        self.p = [self.new(True) for _ in range(75)]

    def new(self, anywhere=False):
        # x, y, vy, drift phase, size, life(0..1 as it rises)
        return [R.uniform(0, self.w), R.uniform(0, self.h) if anywhere else self.h + R.uniform(0, 80),
                R.uniform(0.7, 2.4), R.uniform(0, 6.28), R.uniform(1.0, 3.2)]

    def step(self):
        for p in self.p:
            p[1] -= p[2]
            p[0] += math.sin(self.t * 1.3 + p[3]) * 0.9
            if p[1] < -10:
                p[:] = self.new()

    def draw(self, cr):
        for x, y, v, ph, s in self.p:
            life = max(0.0, min(1.0, y / self.h))
            flick = 0.65 + 0.35 * math.sin(self.t * 9 + ph * 3)
            a = (0.25 + 0.7 * life) * flick
            g = cairo.RadialGradient(x, y, 0, x, y, s * 4)
            g.add_color_stop_rgba(0, 1.0, 0.85 * life + 0.1, 0.35 * life, a)
            g.add_color_stop_rgba(1, COLOR[0], COLOR[1] * 0.5, 0, 0)
            cr.set_source(g)
            cr.arc(x, y, s * 4, 0, 6.2832)
            cr.fill()


class Matrix(Base):
    fps = 20
    CH = "01ABCDEFXYZ<>/=+*:#$%&"

    def init(self):
        self.size = 20
        n = 1920 // self.size
        self.cols = [[R.uniform(-1080, 0), R.uniform(6, 16), R.randint(8, 20)] for _ in range(n)]
        self.glyph = {}

    def step(self):
        for c in self.cols:
            c[0] += c[1]
            if c[0] - c[2] * self.size > self.h:
                c[0] = R.uniform(-400, 0)
                c[1] = R.uniform(6, 16)
                c[2] = R.randint(8, 20)

    def draw(self, cr):
        cr.select_font_face("monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(self.size - 4)
        for i, (y, sp, ln) in enumerate(self.cols):
            x = i * self.size
            if x > self.w:
                break
            for k in range(ln):
                gy = y - k * self.size
                if gy < -self.size or gy > self.h:
                    continue
                key = (i, int(gy // self.size))
                if key not in self.glyph or R.random() < 0.02:
                    self.glyph[key] = R.choice(self.CH)
                a = (1 - k / ln) * 0.55
                if k == 0:
                    cr.set_source_rgba(0.85, 1.0, 0.9, 0.9)
                else:
                    self.col(cr, a)
                cr.move_to(x, gy)
                cr.show_text(self.glyph[key])
        if len(self.glyph) > 4000:
            self.glyph.clear()


class Fireflies(Base):
    def init(self):
        self.o = [[R.uniform(0, 1920), R.uniform(0, 1080), R.uniform(0.2, 0.6), R.uniform(0, 6.28),
                   R.uniform(2.5, 6), R.uniform(0.3, 1.0)] for _ in range(38)]

    def step(self):
        for o in self.o:
            o[0] += math.cos(self.t * o[2] + o[3]) * 0.7
            o[1] += math.sin(self.t * o[2] * 0.8 + o[3]) * 0.5 - 0.12
            if o[1] < -20:
                o[1] = self.h + 20
                o[0] = R.uniform(0, self.w)

    def draw(self, cr):
        for x, y, sp, ph, r, br in self.o:
            a = (0.35 + 0.65 * (0.5 + 0.5 * math.sin(self.t * sp * 2.2 + ph))) * br
            g = cairo.RadialGradient(x, y, 0, x, y, r * 5)
            g.add_color_stop_rgba(0, COLOR[0], COLOR[1], COLOR[2], a)
            g.add_color_stop_rgba(0.25, COLOR[0], COLOR[1], COLOR[2], a * 0.35)
            g.add_color_stop_rgba(1, COLOR[0], COLOR[1], COLOR[2], 0)
            cr.set_source(g)
            cr.arc(x, y, r * 5, 0, 6.2832)
            cr.fill()


class Stars(Base):
    def init(self):
        self.s = [[R.uniform(0, 1920), R.uniform(0, 700), R.uniform(0.6, 2.0), R.uniform(0, 6.28), R.uniform(0.8, 2.6)]
                  for _ in range(90)]
        self.shoot = None
        self.next_shoot = 4.0

    def step(self):
        if self.shoot is None and self.t > self.next_shoot:
            self.shoot = [R.uniform(300, self.w), R.uniform(30, 250), 0.0]
        if self.shoot:
            self.shoot[2] += 0.035
            if self.shoot[2] > 1:
                self.shoot = None
                self.next_shoot = self.t + R.uniform(5, 12)

    def draw(self, cr):
        for x, y, r, ph, sp in self.s:
            a = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(self.t * sp + ph))
            self.col(cr, a * 0.9)
            cr.arc(x, y * self.h / 1080, r, 0, 6.2832)
            cr.fill()
        if self.shoot:
            x, y, p = self.shoot
            dx, dy = -260 * p, 130 * p
            g = cairo.LinearGradient(x + dx, y + dy, x + dx + 160, y + dy - 80)
            g.add_color_stop_rgba(0, COLOR[0], COLOR[1], COLOR[2], 0)
            g.add_color_stop_rgba(1, 1, 1, 1, 0.9 * (1 - p))
            cr.set_source(g)
            cr.set_line_width(2)
            cr.move_to(x + dx, y + dy)
            cr.line_to(x + dx + 160, y + dy - 80)
            cr.stroke()


class Scan(Base):
    """CRT: faint scanlines, a slow bright band rolling down, and a little flicker."""
    fps = 24

    def init(self):
        self.pat = None
        self.band = 0.0

    def step(self):
        self.band = (self.band + 3.2) % (self.h + 400)

    def draw(self, cr):
        if self.pat is None or self.pat.get_height() != self.h:
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, self.h)
            c = cairo.Context(s)
            c.set_source_rgba(0, 0, 0, 0.30)
            for y in range(0, self.h, 3):
                c.rectangle(0, y, 8, 1)
            c.fill()
            self.pat = s
            self.patsrc = cairo.SurfacePattern(s)
            self.patsrc.set_extend(cairo.EXTEND_REPEAT)
        cr.set_source(self.patsrc)
        cr.paint()
        y = self.band - 200
        g = cairo.LinearGradient(0, y - 120, 0, y + 120)
        flick = 0.9 + 0.1 * math.sin(self.t * 37)
        g.add_color_stop_rgba(0, COLOR[0], COLOR[1], COLOR[2], 0)
        g.add_color_stop_rgba(0.5, COLOR[0], COLOR[1], COLOR[2], 0.07 * flick)
        g.add_color_stop_rgba(1, COLOR[0], COLOR[1], COLOR[2], 0)
        cr.set_source(g)
        cr.rectangle(0, y - 120, self.w, 240)
        cr.fill()
        cr.set_source_rgba(COLOR[0], COLOR[1], COLOR[2], 0.012 + 0.012 * math.sin(self.t * 61))
        cr.paint()


class Bubbles(Base):
    def init(self):
        self.b = [self.new(True) for _ in range(46)]

    def new(self, anywhere=False):
        # x, y, speed, radius, phase
        return [R.uniform(0, self.w), R.uniform(0, self.h) if anywhere else self.h + R.uniform(10, 120),
                R.uniform(0.5, 2.0), R.uniform(3, 17), R.uniform(0, 6.28)]

    def step(self):
        for b in self.b:
            b[1] -= b[2] * (1 + b[3] / 30)
            b[0] += math.sin(self.t * 1.1 + b[4]) * 0.7
            if b[1] < -30:
                b[:] = self.new()

    def draw(self, cr):
        for x, y, s, r, ph in self.b:
            a = 0.18 + 0.32 * (1 - y / max(self.h, 1))
            self.col(cr, a)
            cr.set_line_width(1.2)
            cr.arc(x, y, r, 0, 6.2832)
            cr.stroke()
            cr.set_source_rgba(1, 1, 1, a * 1.2)
            cr.arc(x - r * 0.35, y - r * 0.35, max(r * 0.2, 0.8), 0, 6.2832)
            cr.fill()


class Petals(Base):
    def init(self):
        self.p = [self.new(True) for _ in range(46)]

    def new(self, anywhere=False):
        # x, y, speed, size, phase, rotation, spin
        return [R.uniform(0, self.w), R.uniform(0, self.h) if anywhere else R.uniform(-80, 0),
                R.uniform(0.9, 2.2), R.uniform(5, 11), R.uniform(0, 6.28), R.uniform(0, 6.28), R.uniform(-0.05, 0.05)]

    def step(self):
        for p in self.p:
            p[1] += p[2]
            p[0] += math.sin(self.t * 0.8 + p[4]) * 1.1 + 0.5
            p[5] += p[6]
            if p[1] > self.h + 20 or p[0] > self.w + 30:
                p[:] = self.new()

    def draw(self, cr):
        for x, y, s, size, ph, rot, sp in self.p:
            cr.save()
            cr.translate(x, y)
            cr.rotate(rot)
            cr.scale(1.0, 0.55 + 0.45 * abs(math.sin(self.t * 0.9 + ph)))
            g = cairo.RadialGradient(0, 0, 0, 0, 0, size)
            g.add_color_stop_rgba(0, 1, 0.92, 0.95, 0.85)
            g.add_color_stop_rgba(1, COLOR[0], COLOR[1], COLOR[2], 0.7)
            cr.set_source(g)
            cr.move_to(0, -size)
            cr.curve_to(size * 0.9, -size * 0.6, size * 0.7, size * 0.7, 0, size)
            cr.curve_to(-size * 0.7, size * 0.7, -size * 0.9, -size * 0.6, 0, -size)
            cr.fill()
            cr.restore()


EFFECTS = {"rain": Rain, "snow": Snow, "embers": Embers, "matrix": Matrix, "fireflies": Fireflies,
           "stars": Stars, "scan": Scan, "bubbles": Bubbles, "petals": Petals}


def activate(app):
    css = Gtk.CssProvider()
    css.load_from_string("window, window.background, .background { background: transparent; background-color: transparent; }")
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
    mons = Gdk.Display.get_default().get_monitors()
    for i in range(mons.get_n_items()):
        win = Gtk.Window(application=app)
        LS.init_for_window(win)
        LS.set_namespace(win, "rain")  # keep the old namespace: the layer rules in hyprland.lua match it
        LS.set_layer(win, LS.Layer.BOTTOM)  # above wallpaper, below windows
        LS.set_monitor(win, mons.get_item(i))
        for edge in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT):
            LS.set_anchor(win, edge, True)
        LS.set_exclusive_zone(win, -1)
        LS.set_keyboard_mode(win, LS.KeyboardMode.NONE)
        win.set_child(EFFECTS.get(EFFECT, Rain)())
        win.connect("map", lambda w: w.get_surface().set_input_region(cairo.Region()))  # click-through
        win.present()


app = Gtk.Application(application_id="local.fx")
app.connect("activate", activate)
app.run()
