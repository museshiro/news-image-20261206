#!/usr/bin/env python3
"""THE SUNDAY GLOBE - Sunday 6 December 2026 in one page.

Writes /output/entry.png (1024x1024, <=1 MiB). Python 3 stdlib only.
All text is rendered from embedded bitmap fonts (font_data.py, generated
from DejaVu OFL fonts); all scenes are drawn procedurally. Deterministic:
same output on every run. No network, no file reads outside this repo.
"""
import os
import struct
import sys
import zlib

# Grader runs `python3 -P -s /bot/main.py` from cwd /: with -P the script's
# own directory is not on sys.path, so make the sibling font_data importable
# (without this the import below fails with ModuleNotFoundError).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from font_data import FONTS

W = 1024
H = 1024
OUT = "/output/entry.png"

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 230)
PAPER2 = (238, 231, 214)
INK = (26, 26, 26)
INK2 = (74, 70, 60)
RED = (178, 32, 44)
BLUE = (31, 78, 121)
GOLD = (184, 138, 44)
RULE = (150, 140, 120)
WHITE = (255, 255, 255)
SKY_DUSK = (58, 48, 92)
SKY_DUSK2 = (214, 110, 60)
SEA = (38, 90, 120)
SAND = (224, 196, 140)

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if t <= 1:
                self.set(x0, y0, c)
            else:
                self.rect(x0 - t // 2, y0 - t // 2, t, t, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c):
        for yy in range(-r, r + 1):
            half = int((r * r - yy * yy) ** 0.5)
            self.rect(cx - half, cy + yy, half * 2 + 1, 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(-ry, ry + 1):
            t = 1.0 - (yy * yy) / float(ry * ry)
            half = int(rx * (t ** 0.5)) if t > 0 else 0
            self.rect(cx - half, cy + yy, half * 2 + 1, 1, c)

    def poly(self, pts, c):
        # scanline fill of a simple polygon
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    x = x0 + (y - y0) * (x1 - x0) / float(y1 - y0)
                    xs.append(x)
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(int(xs[k]), y, int(xs[k + 1]) - int(xs[k]) + 1, 1, c)

    def vgrad(self, x, y, w, h, c1, c2):
        for yy in range(h):
            t = yy / max(1, h - 1)
            c = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
            self.rect(x, y + yy, w, 1, c)

    def rrect(self, x, y, w, h, r, c):
        self.rect(x + r, y, w - 2 * r, h, c)
        self.rect(x, y + r, w, h - 2 * r, c)
        for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                       (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
            self.circle(cx, cy, r, c)

    def border(self, x, y, w, h, c, t=1):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)


# ---------------------------------------------------------------- text
def text_width(font_key, s):
    f = FONTS[font_key]
    total = 0
    for ch in s:
        g = f["glyphs"].get(ord(ch))
        if g is None:
            continue
        total += g["adv"]
    return total


def draw_text(cv, font_key, x, baseline_y, s, color):
    f = FONTS[font_key]
    asc = f["ascent"]
    pen = x
    for ch in s:
        g = f["glyphs"].get(ord(ch))
        if g is None:
            pen += 4
            continue
        gx = pen + g["dx"]
        gy = baseline_y + g["dy"] - asc
        w = g["w"]
        for r, bits in enumerate(g["rows"]):
            yy = gy + r
            if yy < 0 or yy >= cv.h:
                continue
            b = bits
            xx = gx
            # walk bits from MSB (leftmost) to LSB
            for k in range(w - 1, -1, -1):
                if (b >> k) & 1:
                    cv.set(xx + (w - 1 - k), yy, color)
        pen += g["adv"]
    return pen


def wrap_text(font_key, s, width):
    """Greedy wrap; returns list of lines (may exceed if a word is too long)."""
    words = s.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(font_key, trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_para(cv, font_key, x, y, width, s, color, line_h, max_lines=None):
    lines = wrap_text(font_key, s, width)
    if max_lines is not None:
        lines = lines[:max_lines]
    f = FONTS[font_key]
    asc = f["ascent"]
    for i, ln in enumerate(lines):
        draw_text(cv, font_key, x, y + i * line_h + asc, ln, color)
    return y + len(lines) * line_h


def text_h(font_key, lines=1, line_h=None):
    f = FONTS[font_key]
    lh = line_h if line_h else f["ascent"] + f["descent"] + 2
    return lines * lh


# ---------------------------------------------------------------- PNG (stdlib only)
def save_png(cv, path):
    raw = bytearray()
    w = cv.w
    stride = w * 3
    prev = bytearray(stride)
    for y in range(cv.h):
        row = cv.px[y * stride:(y + 1) * stride]
        filt = bytearray(stride)
        for i in range(stride):
            left = row[i - 3] if i >= 3 else 0
            filt[i] = (row[i] - left) & 0xFF
        raw.append(1)  # Sub filter
        raw.extend(filt)
        prev = row
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)

# ---------------------------------------------------------------- scene helpers
def person(cv, x, y, s, shirt, skin=(214, 164, 120)):
    """Simple standing figure, feet at (x, y), height ~ s."""
    cv.circle(x, y - int(s * 0.86), max(2, int(s * 0.11)), skin)
    cv.poly([(x - int(s * 0.10), y - int(s * 0.72)),
             (x + int(s * 0.10), y - int(s * 0.72)),
             (x + int(s * 0.13), y - int(s * 0.30)),
             (x - int(s * 0.13), y - int(s * 0.30))], shirt)
    cv.rect(x - int(s * 0.11), y - int(s * 0.30), int(s * 0.09), int(s * 0.30), (40, 40, 46))
    cv.rect(x + int(s * 0.02), y - int(s * 0.30), int(s * 0.09), int(s * 0.30), (40, 40, 46))


def flag(cv, x, y, w, h, stripes):
    n = len(stripes)
    for i, c in enumerate(stripes):
        cv.rect(x, y + i * h // n, w, h // n + 1, c)
    cv.rect(x, y, 1, h, (90, 80, 60))


def sun_disc(cv, cx, cy, r, c1=(250, 200, 90), c2=(240, 120, 50)):
    for rr in range(r, 0, -1):
        t = 1 - rr / r
        c = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
        cv.circle(cx, cy, rr, c)


# ---------------------------------------------------------------- scenes (each draws inside x,y,w,h)
def sc_bondi(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (64, 52, 100), (226, 122, 66))
    cv.vgrad(x, y + int(h * 0.55), w, h - int(h * 0.55), (44, 96, 128), (20, 52, 84))
    sun_disc(cv, x + int(w * 0.78), y + int(h * 0.30), 13)
    # sand strip
    cv.poly([(x, y + h), (x + w, y + h), (x + w, y + int(h * 0.78)),
             (x, y + int(h * 0.86))], SAND)
    # menorah: 7 branches with flames
    mx, my = x + int(w * 0.30), y + int(h * 0.62)
    cv.rect(mx - 2, my, 4, int(h * 0.20), (232, 190, 80))
    for dx, hh in ((-34, 22), (-22, 30), (-11, 36), (0, 40), (11, 36), (22, 30), (34, 22)):
        cv.rect(mx + dx - 1, my - hh, 2, hh, (232, 190, 80))
        cv.circle(mx + dx, my - hh - 4, 3, (255, 214, 90))
        cv.circle(mx + dx, my - hh - 4, 1, (255, 240, 180))
    cv.rect(mx - 16, my + int(h * 0.20), 32, 3, (232, 190, 80))
    # crowd silhouettes
    for i, px in enumerate((0.06, 0.16, 0.52, 0.62, 0.72, 0.86, 0.94)):
        person(cv, x + int(w * px), y + h - 2, 20 if i % 2 else 24,
               (30, 30, 40) if i % 2 else (90, 40, 50))
    # glowing bowls
    for bx, by in ((0.44, 0.90), (0.48, 0.95), (0.55, 0.88), (0.80, 0.93), (0.68, 0.96)):
        cv.circle(x + int(w * bx), y + int(h * by), 2, (255, 220, 120))


def sc_gambia(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (140, 196, 232), (246, 228, 180))
    sun_disc(cv, x + int(w * 0.82), y + int(h * 0.24), 11)
    # ground
    cv.rect(x, y + int(h * 0.72), w, h - int(h * 0.72), (196, 150, 88))
    # baobab
    bx = x + int(w * 0.84)
    cv.poly([(bx - 5, y + int(h * 0.72)), (bx + 5, y + int(h * 0.72)),
             (bx + 3, y + int(h * 0.30)), (bx - 3, y + int(h * 0.30))], (122, 88, 52))
    cv.ellipse(bx, y + int(h * 0.28), 26, 9, (96, 140, 70))
    # ballot drums (3) with candidate colours
    for i, c in enumerate(((178, 32, 44), (31, 78, 121), (34, 130, 70))):
        dx = x + int(w * (0.12 + i * 0.20))
        dy = y + int(h * 0.52)
        cv.rect(dx, dy, 26, 30, c)
        cv.ellipse(dx + 13, dy, 13, 5, (220, 220, 220))
        cv.circle(dx + 13, dy - 2, 3, (245, 245, 245))
    # voter dropping a marble
    person(cv, x + int(w * 0.62), y + int(h * 0.82), 34, (240, 220, 180))
    cv.circle(x + int(w * 0.62) + 12, y + int(h * 0.52), 3, (255, 255, 255))


def sc_chess(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (52, 60, 78), (24, 28, 44))
    sq = 8
    bx, by = x + 8, y + 3
    for r in range(8):
        for c in range(8):
            col = (232, 222, 196) if (r + c) % 2 == 0 else (96, 66, 44)
            cv.rect(bx + c * sq, by + r * sq, sq, sq, col)
    # kings: white king bottom, black king top
    kx, ky = bx + 4 * sq + sq // 2, by + 7 * sq + sq // 2
    cv.circle(kx, ky - 1, 4, (250, 246, 235))
    kx2, ky2 = bx + 4 * sq + sq // 2, by + 0 * sq + sq // 2
    cv.circle(kx2, ky2 - 1, 4, (20, 18, 24))
    # right side: game + score
    draw_text(cv, "sans_b16", x + 88, y + 20, "GAME 10", (255, 255, 255))
    draw_text(cv, "serif_b20", x + 88, y + 46, "5.5 – 3.5", (240, 196, 70))
    draw_text(cv, "sans_b9", x + 88, y + 62, "SINDAROV LEADS", (200, 205, 215))


def sc_bangkok(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (150, 200, 235), (250, 224, 170))
    # palace: tiered golden roofs
    px, py = x + int(w * 0.50), y + int(h * 0.66)
    cv.rect(px - 52, py, 104, int(h * 0.26), (250, 244, 224))
    cv.poly([(px - 58, py), (px + 58, py), (px + 44, py - 10), (px - 44, py - 10)], (200, 150, 40))
    cv.poly([(px - 44, py - 10), (px + 44, py - 10), (px + 30, py - 18), (px - 30, py - 18)], (222, 172, 52))
    cv.poly([(px - 30, py - 18), (px + 30, py - 18), (px + 14, py - 26), (px - 14, py - 26)], (240, 196, 70))
    cv.line(px, py - 26, px, py - 34, (200, 150, 40), 2)
    cv.circle(px, py - 36, 3, (240, 196, 70))
    # spire
    cv.poly([(x + int(w * 0.86), y + int(h * 0.72)), (x + int(w * 0.90), y + int(h * 0.72)),
             (x + int(w * 0.88), y + int(h * 0.42))], (230, 180, 60))
    # road + procession
    cv.rect(x, y + int(h * 0.86), w, h - int(h * 0.86), (70, 70, 74))
    cv.rect(x, y + int(h * 0.92), w, 2, (240, 200, 80))
    for i in range(5):
        person(cv, x + int(w * (0.10 + i * 0.16)), y + int(h * 0.84), 16,
               (178, 32, 44) if i % 2 == 0 else (31, 78, 121))


def sc_manchester(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (170, 190, 210), (220, 220, 214))
    # station building
    cv.rect(x + 8, y + int(h * 0.42), int(w * 0.55), int(h * 0.40), (150, 60, 60))
    cv.poly([(x + 8, y + int(h * 0.42)), (x + 8 + int(w * 0.55), y + int(h * 0.42)),
             (x + 8 + int(w * 0.46), y + int(h * 0.28)), (x + 8 + int(w * 0.09), y + int(h * 0.28))],
            (90, 40, 44))
    for i in range(4):
        cv.rect(x + 16 + i * 26, y + int(h * 0.52), 16, 16, (240, 230, 200))
    # crane
    cv.line(x + int(w * 0.72), y + int(h * 0.10), x + int(w * 0.72), y + int(h * 0.78), (240, 170, 40), 3)
    cv.line(x + int(w * 0.72), y + int(h * 0.10), x + w - 6, y + int(h * 0.16), (240, 170, 40), 3)
    cv.line(x + w - 10, y + int(h * 0.16), x + w - 10, y + int(h * 0.34), (60, 60, 60), 2)
    cv.rect(x + w - 16, y + int(h * 0.34), 12, 10, (60, 60, 60))
    # barrier + sign
    cv.rect(x, y + int(h * 0.82), w, h - int(h * 0.82), (60, 60, 64))
    cv.rect(x + 10, y + int(h * 0.60), 46, 18, (250, 250, 245))
    draw_text(cv, "sans_b9", x + 13, y + int(h * 0.60) + 11, "CLOSED", RED)


def sc_tirupati(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (210, 200, 170), (250, 244, 224))
    # hall
    cv.rect(x + 6, y + int(h * 0.30), w - 12, int(h * 0.55), (176, 140, 96))
    cv.poly([(x + 6, y + int(h * 0.30)), (x + w - 6, y + int(h * 0.30)),
             (x + w - 20, y + int(h * 0.16)), (x + 20, y + int(h * 0.16))], (140, 100, 60))
    for i in range(3):
        cv.rect(x + 18 + i * 30, y + int(h * 0.44), 18, 22, (255, 248, 220))
    # podium + speaker
    cv.rect(x + int(w * 0.42), y + int(h * 0.62), 30, 12, (90, 60, 40))
    person(cv, x + int(w * 0.50), y + int(h * 0.64), 26, (240, 240, 235))
    # flags: India
    flag(cv, x + w - 34, y + 8, 22, 12, [(255, 153, 51), (255, 255, 255), (19, 136, 8)])
    # seated rows
    for i in range(6):
        person(cv, x + int(w * (0.12 + i * 0.14)), y + h - 2, 18,
               (31, 78, 121) if i % 2 else (60, 60, 64))


def sc_derby(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (30, 60, 110), (90, 140, 200))
    # floodlights
    for fx in (0.08, 0.92):
        cv.line(x + int(w * fx), y + 4, x + int(w * fx), y + int(h * 0.30), (220, 220, 220), 2)
        cv.circle(x + int(w * fx), y + 6, 4, (255, 250, 200))
    # stands
    cv.rect(x, y + int(h * 0.34), w, int(h * 0.22), (60, 60, 70))
    for i in range(14):
        cv.circle(x + 6 + i * 15, y + int(h * 0.42), 3, (200, 200, 210) if i % 3 else (220, 60, 60))
    # pitch
    cv.rect(x, y + int(h * 0.56), w, h - int(h * 0.56), (52, 140, 70))
    cv.rect(x, y + int(h * 0.56), w, 2, (255, 255, 255))
    cv.ellipse(x + w // 2, y + int(h * 0.78), 22, 7, (255, 255, 255))
    # two players + ball
    person(cv, x + int(w * 0.34), y + int(h * 0.86), 34, (178, 32, 44))
    person(cv, x + int(w * 0.62), y + int(h * 0.86), 34, (240, 240, 235))
    cv.circle(x + int(w * 0.48), y + int(h * 0.88), 4, (255, 255, 255))


def sc_nfl(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (20, 40, 90), (60, 90, 150))
    # field
    cv.rect(x, y + int(h * 0.40), w, h - int(h * 0.40), (36, 120, 58))
    for i in range(6):
        cv.vline(x + int(w * (0.12 + i * 0.15)), y + int(h * 0.40), h - int(h * 0.40), (255, 255, 255), 1)
    # stadium lights
    for fx in (0.10, 0.50, 0.90):
        cv.circle(x + int(w * fx), y + 8, 4, (255, 250, 200))
    # players
    person(cv, x + int(w * 0.30), y + int(h * 0.84), 32, (20, 40, 90))
    person(cv, x + int(w * 0.55), y + int(h * 0.84), 32, (200, 200, 205))
    person(cv, x + int(w * 0.72), y + int(h * 0.80), 28, (178, 32, 44))
    # ball (oval)
    cv.ellipse(x + int(w * 0.44), y + int(h * 0.72), 7, 4, (150, 90, 40))


def sc_cricket(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (150, 200, 235), (250, 230, 190))
    # outfield + pitch
    cv.rect(x, y + int(h * 0.55), w, h - int(h * 0.55), (70, 150, 80))
    cv.rect(x + int(w * 0.38), y + int(h * 0.55), int(w * 0.24), h - int(h * 0.55), (214, 186, 138))
    # crowd
    for i in range(10):
        cv.circle(x + 8 + i * 16, y + int(h * 0.48), 4, (180, 60, 60) if i % 3 == 0 else (60, 90, 160))
    # stumps
    for dx in (-4, 0, 4):
        cv.rect(x + int(w * 0.50) + dx, y + int(h * 0.60), 2, 12, (240, 200, 60))
    # batsman + bowler
    person(cv, x + int(w * 0.50), y + int(h * 0.86), 34, (240, 240, 235))
    cv.line(x + int(w * 0.50) + 8, y + int(h * 0.70), x + int(w * 0.50) + 16, y + int(h * 0.86), (150, 110, 60), 2)
    person(cv, x + int(w * 0.22), y + int(h * 0.86), 30, (31, 78, 121))
    # ball
    cv.circle(x + int(w * 0.36), y + int(h * 0.78), 3, (178, 32, 44))


def sc_golf(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (140, 196, 232), (240, 238, 220))
    sun_disc(cv, x + int(w * 0.84), y + int(h * 0.22), 10)
    # trees
    for tx in (0.10, 0.24, 0.86):
        cv.circle(x + int(w * tx), y + int(h * 0.46), 12, (52, 110, 60))
        cv.rect(x + int(w * tx) - 2, y + int(h * 0.46), 4, 16, (110, 80, 50))
    # fairway + green
    cv.rect(x, y + int(h * 0.58), w, h - int(h * 0.58), (86, 160, 84))
    cv.ellipse(x + int(w * 0.62), y + int(h * 0.72), 34, 12, (110, 190, 100))
    # bunker
    cv.ellipse(x + int(w * 0.30), y + int(h * 0.80), 16, 6, (238, 224, 170))
    # flagstick + ball
    cv.line(x + int(w * 0.62), y + int(h * 0.72), x + int(w * 0.62), y + int(h * 0.44), (240, 240, 240), 2)
    cv.poly([(x + int(w * 0.62), y + int(h * 0.44)), (x + int(w * 0.62) + 14, y + int(h * 0.48)),
             (x + int(w * 0.62), y + int(h * 0.52))], RED)
    cv.circle(x + int(w * 0.56), y + int(h * 0.72), 3, (255, 255, 255))
    # golfer
    person(cv, x + int(w * 0.44), y + int(h * 0.86), 30, (240, 240, 235))


def sc_heat(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (255, 214, 130), (240, 140, 60))
    sun_disc(cv, x + int(w * 0.50), y + int(h * 0.34), 20,
             (255, 240, 160), (255, 160, 40))
    # skyline
    for i, bh in enumerate((0.30, 0.44, 0.36, 0.52, 0.40, 0.34)):
        bx = x + int(w * (0.04 + i * 0.16))
        cv.rect(bx, y + int(h * (0.86 - bh)), int(w * 0.12), int(h * bh), (120, 70, 50))
    # thermometer
    cv.rect(x + int(w * 0.82), y + int(h * 0.30), 8, int(h * 0.42), (250, 250, 245))
    cv.circle(x + int(w * 0.82) + 4, y + int(h * 0.72), 8, (178, 32, 44))
    cv.rect(x + int(w * 0.82) + 2, y + int(h * 0.44), 4, int(h * 0.28), (178, 32, 44))
    # palm
    cv.line(x + int(w * 0.10), y + int(h * 0.86), x + int(w * 0.10), y + int(h * 0.55), (110, 80, 50), 3)
    for dx in (-14, -6, 6, 14):
        cv.line(x + int(w * 0.10), y + int(h * 0.55), x + int(w * 0.10) + dx, y + int(h * 0.50), (60, 130, 60), 2)


def sc_canada(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (150, 196, 232), (246, 238, 220))
    # mountains
    cv.poly([(x, y + h), (x + int(w * 0.30), y + int(h * 0.30)), (x + int(w * 0.55), y + h)], (90, 110, 140))
    cv.poly([(x + int(w * 0.30), y + h), (x + int(w * 0.62), y + int(h * 0.22)), (x + w, y + h)], (70, 90, 120))
    cv.poly([(x + int(w * 0.56), y + int(h * 0.32)), (x + int(w * 0.62), y + int(h * 0.22)),
             (x + int(w * 0.68), y + int(h * 0.32))], (255, 255, 255))
    # maple leaf (stylised)
    lx, ly = x + int(w * 0.50), y + int(h * 0.58)
    cv.poly([(lx, ly - 16), (lx + 5, ly - 6), (lx + 14, ly - 10), (lx + 10, ly - 1),
             (lx + 16, ly + 2), (lx + 7, ly + 6), (lx + 8, ly + 14), (lx, ly + 9),
             (lx - 8, ly + 14), (lx - 7, ly + 6), (lx - 16, ly + 2), (lx - 10, ly - 1),
             (lx - 14, ly - 10), (lx - 5, ly - 6)], RED)
    cv.rect(lx - 1, ly + 9, 2, 8, RED)
    # flags: Canada + India
    flag(cv, x + 10, y + 10, 24, 13, [(255, 255, 255), (255, 255, 255), (255, 255, 255)])
    cv.rect(x + 10, y + 10, 5, 13, RED)
    cv.rect(x + 29, y + 10, 5, 13, RED)
    cv.circle(x + 22, y + 16, 2, RED)
    flag(cv, x + w - 34, y + 10, 24, 13, [(255, 153, 51), (255, 255, 255), (19, 136, 8)])


def sc_spicejet(cv, x, y, w, h):
    cv.vgrad(x, y, w, h, (150, 196, 232), (246, 240, 224))
    # clouds
    for cx, cy, r in ((0.20, 0.24, 12), (0.70, 0.18, 14), (0.85, 0.42, 10)):
        cv.ellipse(x + int(w * cx), y + int(h * cy), r, r // 2, (255, 255, 255))
    # plane
    px, py = x + int(w * 0.50), y + int(h * 0.48)
    cv.ellipse(px - 52, py - 8, 52, 8, (250, 250, 245))
    cv.poly([(px + 40, py - 6), (px + 66, py - 2), (px + 40, py + 2)], (250, 250, 245))
    cv.poly([(px - 6, py - 6), (px + 14, py - 26), (px + 22, py - 6)], (230, 60, 50))
    cv.poly([(px - 20, py + 4), (px + 2, py + 22), (px + 10, py + 4)], (220, 220, 220))
    for wx in range(-44, 30, 10):
        cv.rect(px + wx, py - 4, 5, 4, (31, 78, 121))
    # runway + terminal
    cv.rect(x, y + int(h * 0.80), w, h - int(h * 0.80), (80, 80, 84))
    cv.rect(x, y + int(h * 0.88), w, 2, (240, 200, 80))
    cv.rect(x + 10, y + int(h * 0.62), 34, int(h * 0.18), (150, 150, 155))
    # question mark
    draw_text(cv, "serif_b20", x + w - 30, y + int(h * 0.30) + 19, "?", RED)

# ---------------------------------------------------------------- stories
# Each scene: (number, kicker, headline, body<=105 chars, why<=62 chars,
#              source, time label, painter, pin lon/lat)
SCENES = [
    (2, "WEST AFRICA · ELECTION",
     "Gambia counts the votes; result due tonight",
     "1,146,474 voters cast marbles for seven candidates. Barrow led pre-vote surveys.",
     "WHY: No run-off — whoever leads wins outright.",
     "Reuters · 6 Dec 2026 · results due tonight", sc_gambia, (-16.6, 13.5)),
    (3, "SWITZERLAND · CHESS",
     "Gukesh's last stand: Game 10 today",
     "Sindarov leads 5.5–3.5 after nine games. Gukesh, White at 14:00 GMT, must win now.",
     "WHY: First to 7.5 takes the crown.",
     "Chess.com / FIDE · 6 Dec 2026 · 14:00 GMT", sc_chess, (6.1, 46.2)),
    (4, "THAILAND · ROYAL",
     "Grand Palace shut for royal rehearsal",
     "Bangkok rehearses the royal cremation procession; ceremonies run 15–19 Dec.",
     "WHY: The last rehearsal before the rites.",
     "Thai Government · 6 Dec 2026 · 06:30–19:30 ICT", sc_bangkok, (100.5, 13.8)),
    (5, "BRITAIN · TRANSPORT",
     "Airport station closes for 29 hours",
     "Manchester Airport station shuts today for a £115m upgrade. Trains resume Monday.",
     "WHY: Three operators divert services today.",
     "Network Rail · 6 Dec 2026", sc_manchester, (-2.2, 53.5)),
    (6, "INDIA · POLITICS",
     "Modi meets India's police chiefs",
     "PM Modi attends the 61st all-India police chiefs' conference at IISER Tirupati.",
     "WHY: The meet sets the security agenda.",
     "PTI / Daily Jagran · 6 Dec 2026 · 10:00 IST", sc_tirupati, (79.4, 13.6)),
    (7, "ENGLAND · FOOTBALL",
     "Derby day: Spurs host leaders Arsenal",
     "Arsenal, top on 30 points, visit Tottenham at 16:30 GMT. Two more derbies at 14:00.",
     "WHY: Three derbies in one Sunday.",
     "Premier League · 6 Dec 2026 · 16:30 GMT", sc_derby, (-0.1, 51.5)),
    (8, "USA · AMERICAN FOOTBALL",
     "Twelve games, one Sunday night",
     "Week 14 brings 12 games: Bills (12–1) at Patriots, 49ers (12–1) at Giants.",
     "WHY: December separates the contenders.",
     "NFL · 6 Dec 2026 · 13:00 ET", sc_nfl, (-74.0, 40.7)),
    (9, "INDIA · CRICKET",
     "Andhra's first final: Baroda await",
     "Rasheed and Hebbar powered Andhra into a maiden Syed Mushtaq Ali Trophy final.",
     "WHY: A first final for the surprise package.",
     "Daily Jagran · 6 Dec 2026", sc_cricket, (77.2, 28.6)),
    (10, "AUSTRALIA · GOLF",
     "Niemann leads; Smylie hunts at Kingston Heath",
     "Niemann leads the Australian Open final round; record-equalling Smylie is close.",
     "WHY: A home win would cap a big week.",
     "ABC Australia · 6 Dec 2026", sc_golf, (144.9, -37.8)),
    (11, "WEATHER · HEAT",
     "A sweltering Sunday, two continents",
     "Queensland swelters in a heatwave; Florida braces for near-record December warmth.",
     "WHY: Early festive heat tests power grids.",
     "SMH / The Florida Press · 6 Dec 2026", sc_heat, (153.0, -27.5)),
    (12, "INDIA · DIPLOMACY",
     "Modi to visit Canada to seal trade deal",
     "PM Modi visits Canada on 11–12 December to seal a major trade deal, capping a thaw.",
     "WHY: The biggest step yet in rebuilding ties.",
     "Daily Jagran · 6 Dec 2026", sc_canada, (-75.7, 45.4)),
    (13, "INDIA · AVIATION",
     "SpiceJet flights in doubt",
     "SpiceJet's flights remain uncertain amid severe financial strain; passengers wait.",
     "WHY: Distress at the festive travel peak.",
     "Daily Jagran · 6 Dec 2026", sc_spicejet, (77.2, 22.0)),
]

LEAD = {
    "kicker": "AUSTRALIA · REMEMBRANCE",
    "headline": "Bondi lights up for its lost: 15,000 gather to remember",
    "body": ("Survivors, families and first responders return to Bondi Beach tonight for "
             "'We Are One', a concert of tribute and Chanukah light. PM Anthony Albanese, "
             "NSW Premier Chris Minns and Governor-General Sam Mostyn are expected."),
    "why": ("WHY IT MATTERS: A year on from the 14 Dec 2025 attack, the night is the largest "
            "Jewish gathering in Australian history — and 6,000 clay bowls glow at Archer Park."),
    "source": "AAP · 6 Dec 2026 · concert 19:00 AEDT (08:00 UTC)",
}

NUMBERS = [
    ("15,000", "expected at Bondi tonight"),
    ("1,146,474", "voters in The Gambia"),
    ("5.5–3.5", "Sindarov leads Gukesh"),
    ("£115m", "Manchester station upgrade"),
    ("16", "roads closed in Bangkok"),
    ("30 pts", "Arsenal, top of the table"),
]

TIMELINE = [
    ("ALL DAY", "Manchester Airport station shut for 29 hours"),
    ("04:30", "Modi addresses police chiefs, Tirupati (10:00 IST)"),
    ("08:00", "Bondi concert begins, Sydney (19:00 AEDT)"),
    ("08:30", "Bangkok rehearsal, afternoon session (15:30 ICT)"),
    ("14:00", "Chess Game 10; Everton–Fulham, Newcastle–Sunderland"),
    ("16:30", "Spurs v Arsenal, North London derby"),
    ("18:00", "NFL Sunday early games (13:00 ET)"),
    ("EVENING", "Gambia election results expected"),
    ("01:20", "Texans at Steelers, Sunday Night Football"),
]

BRIEFS = [
    ("Top court to hear CEC-law pleas on 8 Dec", "Hindustan Times"),
    ("India 52nd in new governance index", "Daily Jagran"),
    ("Akhil Sheoran takes shooting gold in Pune", "Daily Jagran"),
    ("India and Angola sign seven MoUs", "Daily Jagran"),
    ("Waltz to start as press secretary on 1 Jan", "Daily Jagran"),
    ("Indonesia pitches $194bn pipeline in Bali", "Daily Jagran"),
    ("Henna joins UNESCO heritage list", "UNESCO"),
    ("6,000 clay bowls glow at Archer Park", "NSW Govt"),
    ("Gambia: seven candidates, marble ballots", "Reuters"),
    ("Chess: Sindarov needs two points to win", "Chess.com"),
    ("Bangkok: rehearsals also run on 12 Dec", "Thai Govt"),
    ("Manchester: trains resume Monday 7 Dec", "Network Rail"),
    ("Arsenal lead the table on 30 points", "Premier League"),
    ("NFL: Bills 12–1 at Patriots, 49ers at Giants", "NFL"),
    ("SMAT: Andhra's maiden final", "Daily Jagran"),
    ("Golf: Niemann leads into the final round", "ABC Australia"),
]

DEVELOPING = ("Two Australians among 30 hostages at a Pakistan mine (SMH)  ·  "
                "F-16 down near Hormuz; Iran and the Pentagon clash over the cause (CNN)")

# ---------------------------------------------------------------- world map
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 73), (-75, 72),
     (-65, 60), (-55, 52), (-60, 47), (-70, 42), (-75, 35), (-80, 26), (-90, 21),
     (-97, 16), (-105, 20), (-115, 28), (-125, 40), (-125, 49), (-140, 60), (-165, 60)],
    [(-80, 10), (-75, 5), (-60, 8), (-50, 0), (-35, -8), (-40, -20), (-48, -28),
     (-58, -38), (-65, -45), (-70, -54), (-73, -40), (-72, -20), (-77, -12), (-80, -5)],
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31), (43, 12), (51, 11),
     (48, 0), (40, -10), (35, -20), (32, -29), (20, -35), (12, -18), (13, -5), (9, 4),
     (-8, 5), (-15, 11)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 53), (8, 57), (10, 59), (18, 56),
     (21, 55), (28, 60), (30, 70), (40, 68), (45, 60), (40, 50), (30, 45), (23, 40),
     (18, 40), (12, 44), (3, 43), (-2, 37)],
    [(40, 68), (60, 70), (80, 73), (110, 76), (140, 72), (160, 69), (178, 65),
     (162, 60), (158, 52), (142, 45), (140, 38), (130, 35), (122, 30), (120, 22),
     (108, 18), (105, 8), (100, 6), (95, 15), (90, 22), (80, 15), (77, 8),
     (72, 20), (66, 25), (60, 25), (52, 26), (48, 30), (43, 35), (40, 45), (40, 60)],
    [(113, -22), (114, -30), (115, -35), (124, -33), (130, -32), (137, -35),
     (140, -38), (147, -39), (150, -37), (153, -27), (153, -24), (146, -19),
     (142, -11), (136, -12), (132, -11), (126, -14), (122, -17), (114, -22)],
]


def draw_map(cv, x, y, w, h, pins):
    cv.rect(x, y, w, h, (214, 226, 232))
    for poly_ll in CONTINENTS:
        pts = [(x + int((lon + 180) / 360.0 * w),
                y + int((90 - lat) / 180.0 * h)) for lon, lat in poly_ll]
        cv.poly(pts, (176, 190, 168))
    for num, (lon, lat) in pins:
        px = x + int((lon + 180) / 360.0 * w)
        py = y + int((90 - lat) / 180.0 * h)
        cv.circle(px, py, 6, RED)
        cv.circle(px, py, 5, WHITE)
        cv.circle(px, py, 4, RED)
        draw_text(cv, "sans8", px - 2 if num < 10 else px - 4, py + 3,
                  str(num), WHITE)


# ---------------------------------------------------------------- layout
def draw_masthead(cv):
    title = "THE SUNDAY GLOBE"
    tw = text_width("serif_b52", title)
    draw_text(cv, "serif_b52", (W - tw) // 2, 52, title, INK)
    draw_text(cv, "sans_b10", 12, 66, "No. 341", INK2)
    r = "PRICE: FREE"
    draw_text(cv, "sans_b10", W - 12 - text_width("sans_b10", r), 66, r, INK2)
    sub = "SUNDAY 6 DECEMBER 2026  ·  WORLD NEWS IN ONE PAGE  ·  13 SCENES, 16 BRIEFS"
    draw_text(cv, "sans_b10", (W - text_width("sans_b10", sub)) // 2, 82, sub, INK2)
    cv.hline(12, 86, W - 24, RED, 3)
    cv.hline(12, 90, W - 24, INK, 1)


def draw_lead(cv):
    x, y, w, h = 12, 86, 1000, 186
    cv.rect(x, y, w, h, (255, 253, 246))
    cv.border(x, y, w, h, RULE, 1)
    # scene right
    sx, sw = 596, 404
    sc_bondi(cv, sx, y, sw, h)
    cv.vline(sx - 1, y, h, RULE, 1)
    # text left
    tx, tw = x + 12, sx - x - 24
    draw_text(cv, "sans_b10", tx, y + 12, LEAD["kicker"], RED)
    draw_text(cv, "sans_b9", tx + text_width("sans_b10", LEAD["kicker"]) + 8,
              y + 12, "·  LEAD STORY", INK2)
    hy = draw_para(cv, "serif_b26", tx, y + 22, tw, LEAD["headline"], INK, 28, max_lines=2)
    by = draw_para(cv, "sans11", tx, hy + 6, tw, LEAD["body"], INK, 14, max_lines=3)
    wy = draw_para(cv, "sans10", tx, by + 5, tw, LEAD["why"], BLUE, 13, max_lines=2)
    draw_text(cv, "sans9", tx, wy + 12, LEAD["source"], INK2)
    # number badge 1
    cv.circle(sx + 12, y + 12, 8, RED)
    draw_text(cv, "sans_b9", sx + 9, y + 15, "1", WHITE)


def draw_numbers(cv):
    y, h = 274, 34
    bw = (1000 - 5 * 6) // 6
    for i, (num, label) in enumerate(NUMBERS):
        x = 12 + i * (bw + 6)
        cv.rect(x, y, bw, h, PAPER2)
        cv.border(x, y, bw, h, RULE, 1)
        draw_text(cv, "serif_b20", x + (bw - text_width("serif_b20", num)) // 2,
                  y + 19, num, RED)
        draw_text(cv, "sans8", x + (bw - text_width("sans8", label)) // 2,
                  y + 31, label, INK2)


def draw_developing(cv):
    y = 310
    cv.rect(12, y, 1000, 20, (242, 228, 222))
    cv.rect(12, y, 4, 20, RED)
    s = DEVELOPING
    while text_width("sans9", s) > 980 and len(s) > 10:
        s = s[:-4] + "…"
    draw_text(cv, "sans_b9", 24, y + 13, "STILL DEVELOPING — FROM SAT 5 DEC:  ", RED)
    off = 24 + text_width("sans_b9", "STILL DEVELOPING — FROM SAT 5 DEC:  ")
    rest = s
    draw_text(cv, "sans9", off, y + 13, rest, INK)


def draw_scene_cell(cv, col, row, scene):
    num, kicker, headline, body, why, source, painter, _pin = scene
    cw, ch = 244, 164
    x = 12 + col * (cw + 8)
    y = 332 + row * (ch + 3)
    cv.rect(x, y, cw, ch, (255, 253, 246))
    cv.border(x, y, cw, ch, RULE, 1)
    painter(cv, x + 1, y + 1, cw - 2, 70)
    cv.hline(x, y + 70, cw, RULE, 1)
    # number badge
    cv.circle(x + 12, y + 12, 8, RED)
    draw_text(cv, "sans_b9", x + 9 if num < 10 else x + 6, y + 15, str(num), WHITE)
    t = y + 70
    draw_text(cv, "sans_b9", x + 6, t + 9, kicker, RED)
    draw_para(cv, "serif_b14", x + 6, t + 12, cw - 12, headline, INK, 14, max_lines=2)
    draw_para(cv, "sans9", x + 6, t + 46, cw - 12, body, INK, 11, max_lines=2)
    w2 = why
    while text_width("sans9", w2) > cw - 12 and len(w2) > 8:
        w2 = w2[:-4] + "…"
    draw_text(cv, "sans9", x + 6, t + 79, w2, BLUE)
    s2 = source
    while text_width("sans8", s2) > cw - 12 and len(s2) > 8:
        s2 = s2[:-4] + "…"
    draw_text(cv, "sans8", x + 6, t + 90, s2, INK2)


def draw_map_timeline(cv):
    y = 833
    # map
    cv.rect(12, y, 300, 75, PAPER2)
    cv.border(12, y, 300, 75, RULE, 1)
    draw_text(cv, "sans_b9", 20, y + 11, "WHERE TODAY HAPPENED", RED)
    pins = [(1, (151.2, -33.9))] + [(s[0], s[7]) for s in SCENES]
    draw_map(cv, 20, y + 13, 284, 58, pins)
    # timeline
    tx, tw = 320, 692
    cv.rect(tx, y, tw, 75, (255, 253, 246))
    cv.border(tx, y, tw, 75, RULE, 1)
    draw_text(cv, "sans_b9", tx + 8, y + 11, "THE DAY IN UTC", RED)
    left = TIMELINE[:5]
    right = TIMELINE[5:]
    for i, (tm, ev) in enumerate(left):
        yy = y + 23 + i * 12
        draw_text(cv, "sans_b9", tx + 8, yy, tm, RED)
        draw_text(cv, "sans9", tx + 66, yy, ev, INK)
    for i, (tm, ev) in enumerate(right):
        yy = y + 23 + i * 12
        draw_text(cv, "sans_b9", tx + 366, yy, tm, RED)
        draw_text(cv, "sans9", tx + 424, yy, ev, INK)


def draw_briefs(cv):
    y = 910
    draw_text(cv, "sans_b9", 12, y + 9, "IN BRIEF — MORE OF TODAY", RED)
    for i, (title, src) in enumerate(BRIEFS):
        col, row = i % 4, i // 4
        x = 12 + col * 252
        yy = y + 12 + row * 20
        t = title
        while text_width("sans_b10", t) > 236 and len(t) > 8:
            t = t[:-4] + "…"
        draw_text(cv, "sans_b10", x, yy + 8, t, INK)
        draw_text(cv, "sans8", x, yy + 18, "— " + src + " · 6 Dec 2026", INK2)


def draw_footer(cv):
    s = ("EVENT DATE, NOT DATELINE — every story first reported or taking place on "
         "Sunday 6 December 2026 (UTC) · Sources named on every card · THE SUNDAY GLOBE")
    draw_text(cv, "sans_b9", (W - text_width("sans_b9", s)) // 2, 1017, s, INK2)
    cv.hline(12, 1006, W - 24, RULE, 1)


def main():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_lead(cv)
    draw_numbers(cv)
    draw_developing(cv)
    for i, scene in enumerate(SCENES):
        draw_scene_cell(cv, i % 4, i // 4, scene)
    draw_map_timeline(cv)
    draw_briefs(cv)
    draw_footer(cv)
    n = save_png(cv, OUT)
    print("wrote", OUT, n, "bytes")


if __name__ == "__main__":
    main()
