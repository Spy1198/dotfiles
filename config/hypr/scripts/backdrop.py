#!/usr/bin/env python3
"""Procedural backdrops drawn from a theme's palette (no downloads, nothing to supply).

  backdrop.py hero THEME [OUT.png]      main wallpaper for a theme  (default ~/Pictures/Wallpapers/<WALL>)
  backdrop.py desk THEME N [OUT]        look for desktop N (5-10), cached in ~/.cache/desk-backdrops
  backdrop.py list                      styles

Every style reads BG BG2 FG A1-A4 MUTED MODE from ~/.config/themes/THEME.sh, so a new theme gets
matching backdrops for free. Output is deterministic for a given theme and style.
"""
import math, os, random, re, subprocess, sys, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
HOME = os.path.expanduser("~")
T = os.environ.get("THEME_DIR", f"{HOME}/.config/themes")
CACHE = f"{HOME}/.cache/desk-backdrops"


def palette(name):
    P = {}
    for line in open(f"{T}/{name}.sh"):
        m = re.match(r'^([A-Z0-9_]+)=(.*)$', line.strip())
        if m:
            P[m.group(1)] = m.group(2).strip('"')
    return P


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def mix(a, b, t):
    return a * (1 - t) + b * t


class Canvas:
    """float RGB canvas with 'paint colour through a mask' helpers."""

    def __init__(self, P, seed):
        self.P = P
        self.c = {k: rgb(P[k]) for k in ("BG", "BG2", "FG", "A1", "A2", "A3", "A4", "MUTED")}
        self.light = P.get("MODE") == "light"
        self.rng = random.Random(zlib.crc32(seed.encode()))
        self.np = np.random.default_rng(zlib.crc32(seed.encode()))
        self.img = np.tile(self.c["BG"], (H, W, 1)).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.X, self.Y = xx, yy

    # ---- painting ----
    def over(self, mask, color, alpha=1.0):
        m = (np.clip(mask, 0, 1) * alpha)[..., None]
        self.img = self.img * (1 - m) + color * m

    def vgrad(self, top, bottom, y0=0.0, y1=1.0):
        t = np.clip((self.Y / H - y0) / max(y1 - y0, 1e-6), 0, 1)[..., None]
        self.img = top * (1 - t) + bottom * t

    def glow(self, cx, cy, r, color, alpha=0.6):
        d2 = ((self.X - cx) ** 2 + (self.Y - cy) ** 2) / (2 * r * r)
        self.over(np.exp(-d2), color, alpha)

    def mask_draw(self, fn, blur=0):
        m = Image.new("L", (W, H), 0)
        fn(ImageDraw.Draw(m))
        if blur:
            m = m.filter(ImageFilter.GaussianBlur(blur))
        return np.asarray(m, dtype=np.float32) / 255.0

    def neon(self, fn, color, glow=7, alpha=1.0):
        """draw shapes with fn(draw) in white-on-black, then paint with a soft halo."""
        self.over(self.mask_draw(fn, glow), color, 0.7 * alpha)
        self.over(self.mask_draw(fn, glow / 3), color, 0.5 * alpha)
        self.over(self.mask_draw(fn), mix(color, self.c["FG"], 0.35), alpha)

    def stars(self, n, ymax=1.0, color=None):
        color = self.c["FG"] if color is None else color
        pts = [(self.rng.random() * W, self.rng.random() * H * ymax, self.rng.random()) for _ in range(n)]

        def f(d):
            for x, y, b in pts:
                r = 0.8 + 1.6 * b * b
                d.ellipse((x - r, y - r, x + r, y + r), fill=int(90 + 165 * b))
        self.over(self.mask_draw(f, 1.2), color, 0.85)
        return pts

    def vignette(self, strength=0.45):
        d = ((self.X / W - 0.5) ** 2 + (self.Y / H - 0.5) ** 2) / 0.5
        v = np.clip(1 - strength * d, 0, 1)[..., None]
        base = self.c["BG"]
        self.img = base + (self.img - base) * v if self.light else self.img * v

    def finish(self, grain=1.0):
        if grain:
            self.img += self.np.normal(0, grain, (H, W, 1)).astype(np.float32)
        return Image.fromarray(np.clip(self.img, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ desk styles

def horizon(cv, hero=False, swap=False):
    c = dict(cv.c)
    if swap:  # sunset: A1 colours the sky and sun, A2 the grid
        c["A1"], c["A2"] = cv.c["A2"], cv.c["A1"]
    hy = int(H * 0.56)
    top = mix(c["BG"], c["A2"], 0.10)
    cv.vgrad(top, mix(c["BG"], c["A2"], 0.55), 0.0, hy / H)
    cv.over((cv.Y > hy).astype(np.float32), mix(c["BG"], c["BG2"], 0.5))
    g = np.clip((cv.Y - hy) / (H - hy), 0, 1)
    cv.over(g ** 1.4 * (cv.Y > hy), mix(c["BG"], c["A2"], 0.25), 0.6)
    cv.glow(W / 2, hy, 520, c["A2"], 0.55)
    if hero:
        cv.stars(260, 0.5)
    cx = W / 2
    sr = 200 if hero else 150
    sun = cv.mask_draw(lambda d: d.ellipse((cx - sr, hy - 2 * sr * 0.62 - 20, cx + sr, hy + 2 * sr * 0.38 - 20), fill=255), 0.8)
    cut = np.ones((H, W), np.float32)
    for k in range(1, 8):  # horizontal slats that cut the lower half of the sun
        y = hy - 20 - sr * 0.1 + k * sr * 0.095 * (1 + k * 0.18)
        cut[int(y):int(y + k * 2.6)] = 0
    sunc = mix(c["A3"], c["A2"], np.clip((cv.Y - (hy - sr * 1.3)) / (sr * 1.5), 0, 1)[..., None])
    m = (sun * cut * (cv.Y < hy + 4))[..., None]
    cv.glow(cx, hy - sr * 0.5, sr * 1.7, c["A2"], 0.35)
    cv.img = cv.img * (1 - m) + sunc * m
    if hero:  # mountain silhouettes on the horizon
        for layer, (amp, col) in enumerate([(120, 0.25), (80, 0.0)]):
            ph = cv.rng.random() * 9
            ys = hy - amp * (0.55 + 0.45 * np.abs(np.sin(np.arange(W) / 210 + ph + layer))) * (0.6 + 0.4 * np.sin(np.arange(W) / 83 + ph * 2) ** 2)
            ridge = ((cv.Y > ys[None, :]) & (cv.Y <= hy + 1)).astype(np.float32)
            cv.over(ridge, mix(c["BG"], c["A2"], col * 0.5))
    lines = []
    for i in range(-22, 23):
        lines.append(((cx, hy), (cx + i * 300, H)))
    ks = [hy + (H - hy) * (k / 14) ** 2.3 for k in range(1, 15)]

    def f(d):
        for a, b in lines:
            d.line([a, b], fill=255, width=2)
        for y in ks:
            d.line([(0, y), (W, y)], fill=255, width=2)
    m = cv.mask_draw(f, 0)
    fade = np.clip((cv.Y - hy) / 60, 0, 1) * (cv.Y > hy)
    for blur, a in ((9, 0.55), (3, 0.5)):
        mm = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255
        cv.over(mm * fade, c["A1"], a)
    cv.over(m * fade, mix(c["A1"], c["FG"], 0.4), 0.9)
    cv.vignette(0.35)


def constellation(cv, hero=False):
    c = cv.c
    cv.vgrad(mix(c["BG"], c["BG2"], 0.2), mix(c["BG"], c["A1"], 0.10))
    cv.glow(W * 0.78, H * 0.30, 480, c["A2"], 0.30)
    cv.glow(W * 0.18, H * 0.75, 560, c["A1"], 0.22)
    cv.stars(380)
    nodes = [(cv.rng.random() * W, cv.rng.random() * H) for _ in range(95)]
    edges = [(a, b) for i, a in enumerate(nodes) for b in nodes[i + 1:] if math.dist(a, b) < 230]

    def lines(d):
        for a, b in edges:
            d.line([a, b], fill=140, width=1)

    def dots(d):
        for x, y in nodes:
            r = 3 + cv.rng.random() * 3
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    cv.over(cv.mask_draw(lines, 0.6), c["A1"], 0.8)
    cv.neon(dots, c["A4"], glow=9)
    cv.vignette(0.4)


def topo(cv, hero=False):
    c = cv.c
    cv.vgrad(mix(c["BG"], c["BG2"], 0.4), c["BG"])
    f = np.zeros((H, W), np.float32)
    for _ in range(9):
        cx, cy = cv.rng.random() * W, cv.rng.random() * H
        r, a = 250 + cv.rng.random() * 450, (cv.rng.random() - 0.4) * 2
        f += a * np.exp(-((cv.X - cx) ** 2 + (cv.Y - cy) ** 2) / (2 * r * r))
    f += 0.25 * np.sin(cv.X / 330 + cv.rng.random() * 6) * np.cos(cv.Y / 270 + cv.rng.random() * 6)
    v = f * 11
    fr = v - np.floor(v)
    d = np.minimum(fr, 1 - fr)
    line = np.clip(1 - d / 0.04, 0, 1)
    idx = np.floor(v + 0.5).astype(int)
    major = (idx % 5 == 0)
    cv.over(line * ~major, mix(c["BG"], c["A1"], 0.55), 0.8)
    cv.over(line * major, c["A2"], 0.95)
    soft = np.asarray(Image.fromarray((line * major * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), dtype=np.float32) / 255
    cv.over(soft, c["A2"], 0.5)
    cv.vignette(0.35)


def circuit(cv, hero=False):
    c = cv.c
    cv.vgrad(mix(c["BG"], c["BG2"], 0.3), c["BG"])
    g = 54
    dots = cv.mask_draw(lambda d: [d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=120) for x in range(0, W, g) for y in range(0, H, g)], 0)
    cv.over(dots, c["MUTED"], 0.5)
    dirs = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    traces = []
    for _ in range(70):
        x, y = cv.rng.randrange(0, W // g) * g, cv.rng.randrange(0, H // g) * g
        dr = cv.rng.choice(dirs[:4])
        pts = [(x, y)]
        for _ in range(cv.rng.randrange(4, 12)):
            n = cv.rng.randrange(2, 9)
            x, y = x + dr[0] * g * n, y + dr[1] * g * n
            pts.append((x, y))
            dr = cv.rng.choice([d for d in dirs if d != (-dr[0], -dr[1])])
        traces.append(pts)
    for col, sel in ((c["A1"], lambda i: i % 3 != 0), (c["A2"], lambda i: i % 3 == 0)):
        def f(d, sel=sel):
            for i, p in enumerate(traces):
                if not sel(i):
                    continue
                d.line(p, fill=255, width=3, joint="curve")
                for q in (p[0], p[-1]):
                    d.ellipse((q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7), outline=255, width=3)
        cv.neon(f, col, glow=8, alpha=0.9)
    cv.vignette(0.5)


def aurora(cv, hero=False):
    c = cv.c
    cv.vgrad(mix(c["BG"], c["BG2"], 0.6), mix(c["BG"], c["A4"], 0.12))
    cv.stars(220, 0.7)
    x = cv.X / W
    for k, col in enumerate((c["A1"], c["A4"], c["A2"], c["A1"])):
        yb = H * (0.30 + 0.13 * k) + 90 * np.sin(x * (3.0 + k) + cv.rng.random() * 6) + 40 * np.sin(x * 9 + k)
        th = 70 + 45 * np.sin(x * 4 + k * 2)
        band = np.exp(-((cv.Y - yb) / th) ** 2)
        streak = 0.8 + 0.2 * np.sin(cv.X / (37 + 11 * k) + np.sin(x * 7 + k) * 4)
        cv.over(band * streak, mix(col, c["FG"], 0.1), 0.5)
    cv.vignette(0.3)


def mosaic(cv, hero=False):
    c = cv.c
    cols, rows = 18, 10
    cw, ch = W / (cols - 3), H / (rows - 3)
    pts = [[(i * cw - cw + (cv.rng.random() - 0.5) * cw * 0.6, j * ch - ch + (cv.rng.random() - 0.5) * ch * 0.6)
            for i in range(cols)] for j in range(rows)]
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)

    def shade(x, y):
        return 0.5 + 0.5 * math.sin(x / 460 + y / 330) * math.cos(y / 290 - x / 700)
    for j in range(rows - 1):
        for i in range(cols - 1):
            a, b, cc, e = pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]
            for tri in ((a, b, cc), (a, cc, e)):
                cx = sum(p[0] for p in tri) / 3
                cy = sum(p[1] for p in tri) / 3
                s = np.clip(shade(cx, cy) + (cv.rng.random() - 0.5) * 0.22, 0, 1)
                base = mix(mix(c["BG"], c["BG2"], 0.6), mix(c["A1"], c["A2"], cx / W), 0.10 + 0.30 * s)
                d.polygon(tri, fill=tuple(int(v) for v in base), outline=tuple(int(v) for v in mix(base, c["BG"], 0.35)))
    cv.img = np.asarray(img, dtype=np.float32)
    cv.glow(W * 0.5, H * 0.55, 620, c["A1"], 0.18)
    cv.vignette(0.35)


# ------------------------------------------------------------------ hero styles (new themes)

def blobs(cv, hero=True):  # soft pastel (catppuccin-like)
    c = cv.c
    cv.vgrad(c["BG"], mix(c["BG"], c["BG2"], 0.5))
    spec = [(0.10, 0.15, 330, "A1", 0.85), (0.92, 0.20, 300, "A2", 0.60), (0.60, 1.00, 420, "A4", 0.55),
            (0.05, 0.95, 260, "A2", 0.35)]
    for x, y, r, k, a in spec:
        cv.glow(W * x, H * y, r, c[k], a)

    def rings(d):
        for x, y, r in ((0.82, 0.70, 210), (0.18, 0.32, 150), (0.5, 0.18, 90)):
            for off in (0, 26, 52):
                rr = r + off
                d.ellipse((W * x - rr, H * y - rr, W * x + rr, H * y + rr), outline=255, width=2)
    cv.over(cv.mask_draw(rings, 0.8), c["FG"], 0.22)
    cv.stars(140, 1.0, c["FG"])
    cv.vignette(0.3)


def ridges(cv, hero=True):  # nordic mountains + aurora
    c = cv.c
    cv.vgrad(mix(c["BG"], c["BG2"], 0.5), mix(c["BG"], c["A4"], 0.22), 0.0, 0.8)
    cv.stars(260, 0.6)
    aurora_layer(cv)
    cv.glow(W * 0.72, H * 0.2, 130, c["FG"], 0.6)
    n = np.arange(W)
    for k in range(5):
        ph = cv.rng.random() * 20
        base = H * (0.52 + 0.1 * k)
        ys = base - (150 - k * 14) * (1 - np.abs(np.sin(n / (230 - k * 22) + ph))) ** 1.6 \
            - (60 - k * 6) * (1 - np.abs(np.sin(n / (71 - k * 5) + ph * 2))) ** 2 - 14 * np.sin(n / 23 + ph * 3)
        m = (cv.Y > ys[None, :]).astype(np.float32)
        col = mix(mix(c["BG"], c["A4"], 0.30 - k * 0.05), c["BG"], 0.15 * k)
        cv.over(m, col)
        fog = np.clip(1 - np.abs(cv.Y - (ys[None, :] + 40)) / 90, 0, 1)
        cv.over(fog * m, c["A4"], 0.10)
    cv.vignette(0.35)


def aurora_layer(cv):
    c = cv.c
    x = cv.X / W
    for k, col in enumerate((c["A1"], c["A4"])):
        yb = H * (0.22 + 0.1 * k) + 70 * np.sin(x * (3 + k) + 1.7 * k)
        band = np.exp(-((cv.Y - yb) / (60 + 30 * np.sin(x * 5))) ** 2)
        cv.over(band * (0.8 + 0.2 * np.sin(cv.X / 41 + np.sin(x * 9) * 3)), col, 0.38)


def crt(cv, hero=True):  # amber terminal
    c = cv.c
    cv.vgrad(mix(c["BG"], c["BG2"], 0.35), c["BG"])
    cv.glow(W / 2, H / 2, 760, c["A1"], 0.16)
    path = subprocess.run(["fc-match", "-f", "%{file}", "JetBrainsMono Nerd Font:style=Regular"],
                          capture_output=True, text=True).stdout
    font = ImageFont.truetype(path, 22)
    big = ImageFont.truetype(path, 190)
    words = ["0x7ffe", "mov", "rax", "jmp", "SYS", "ok", "init", "boot", "[ ok ]", "load", "net0", "tty1", "root", "/dev/nvme", "fsck", "mount"]

    def text(d):
        y = 24
        while y < H - 10:
            line = " ".join(cv.rng.choice(words) + ("%02x" % cv.rng.randrange(256) if cv.rng.random() < .5 else "") for _ in range(cv.rng.randrange(3, 14)))
            d.text((40, y), line, font=font, fill=int(60 + 120 * cv.rng.random()))
            y += 30
    cv.over(cv.mask_draw(text, 0.5), c["A1"], 0.45)
    cv.over(cv.mask_draw(text, 6), c["A1"], 0.35)
    prompt = lambda d: d.text((W / 2 - 330, H / 2 - 120), "> _", font=big, fill=255)
    cv.over(cv.mask_draw(prompt, 18), c["A1"], 0.5)
    cv.over(cv.mask_draw(prompt, 0), c["A1"], 0.9)
    scan = (cv.Y % 4 < 1.6).astype(np.float32)
    cv.img = cv.img * (1 - 0.22 * scan[..., None])
    cv.vignette(0.85)


DESK = {5: ("horizon", horizon), 6: ("constellation", constellation), 7: ("topo", topo),
        8: ("circuit", circuit), 9: ("aurora", aurora), 10: ("mosaic", mosaic)}
HERO = {"synthwave": lambda cv, hero=True: horizon(cv, hero, swap=True), "catppuccin": blobs, "nord": ridges, "amber": crt}


def render(theme, style_fn, seed, out, hero=False):
    cv = Canvas(palette(theme), f"{theme}-{seed}")
    style_fn(cv, hero)
    img = cv.finish(0.9 if hero else 0.6)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    tmp = out + ".tmp"
    if out.lower().endswith((".jpg", ".jpeg")):
        img.save(tmp, format="JPEG", quality=92)
    else:
        img.save(tmp, format="PNG", optimize=True)
    os.replace(tmp, out)
    print(out)


def main(a):
    if not a or a[0] == "list":
        print("hero:", ", ".join(HERO), "(others fall back to aurora)")
        print("desk:", ", ".join(f"{n}={s}" for n, (s, _) in DESK.items()))
        return
    mode, theme = a[0], a[1]
    P = palette(theme)
    if mode == "hero":
        out = a[2] if len(a) > 2 else f"{HOME}/Pictures/Wallpapers/{P.get('WALL', theme + '.png')}"
        fn = HERO.get(theme, aurora)
        render(theme, fn, "hero", out, hero=True)
    elif mode == "desk-all":  # precompute desktops 5-10 for a theme (used by theme.sh, in the background)
        for n in DESK:
            if not os.path.exists(f"{CACHE}/{theme}-{n}.jpg"):
                render(theme, DESK[n][1], DESK[n][0], f"{CACHE}/{theme}-{n}.jpg")
    elif mode == "desk":
        n = int(a[2])
        style, fn = DESK[n]
        out = a[3] if len(a) > 3 else f"{CACHE}/{theme}-{n}.jpg"
        render(theme, fn, style, out)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
