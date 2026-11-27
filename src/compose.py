#!/usr/bin/env python3
"""News front-page composer for the make.fun news-image round.

Usage: python3 src/compose.py <day-json-path> <output-png-path>

Renders a deterministic 1024x1024 newspaper front page from a JSON spec:
kicker, date line, a lead story, four grid stories, a bottom strip story
and a one-line brief. All art is flat vector shapes drawn with PIL; no
bitmaps, no text inside the artwork. No timestamps and no unseeded
randomness anywhere, so identical input bytes always yield identical
output bytes.
"""

import json
import math
import random
import sys

from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ constants

FONTS = "/usr/share/fonts/truetype/liberation/"
SERIF_BOLD = FONTS + "LiberationSerif-Bold.ttf"
SANS_BOLD = FONTS + "LiberationSans-Bold.ttf"
SANS = FONTS + "LiberationSans-Regular.ttf"

PAGE = 1024
PAPER = (250, 247, 240)
INK = (18, 18, 20)
RED = (178, 30, 32)
GREY = (92, 92, 96)
GOLD = (255, 196, 64)
WHITE = (255, 255, 255)

EDGE = 28            # outer margin
RIGHT = 996          # right edge of the content column
COL_W = RIGHT - EDGE  # 968


# ------------------------------------------------------------------ text kit

def load_font(path, size):
    return ImageFont.truetype(path, size)


def single_line_size(path, text, top, floor, width, step=1):
    """Biggest size in [floor, top] that lets `text` sit on one line."""
    size = top
    while size > floor and load_font(path, size).getlength(text) > width:
        size -= step
    return size


def wrap_words(text, fnt, width):
    """Greedy wrap; a single over-long word is split character by character."""
    out = []
    for word in text.split(" "):
        rest = word
        while fnt.getlength(rest) > width and len(rest) > 1:
            cut = len(rest)
            while cut > 1 and fnt.getlength(rest[:cut]) > width:
                cut -= 1
            out.append(rest[:cut])
            rest = rest[cut:]
        if out and fnt.getlength(out[-1] + " " + rest) <= width:
            out[-1] = out[-1] + " " + rest
        else:
            out.append(rest)
    return [ln for ln in out if ln]


def paint_lines(draw, x, y, lines, fnt, colour, leading):
    """Draw lines top-aligned starting at (x, y); return y below the block."""
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=colour, anchor="lt")
        y += leading
    return y


def size_text_block(headline, sub, width, avail_h,
                    head_top, head_floor, head_lead_ratio,
                    sub_top, sub_floor, sub_lead_ratio, max_head_lines):
    """Pick headline/sub sizes so the full block fits inside avail_h.

    Shrinks the headline first (never below head_floor), then the sub.
    Nothing is ever truncated: every wrapped line of both texts is kept.
    """
    h_size = single_line_size(SANS_BOLD, headline, head_top, head_floor,
                              width)
    s_size = sub_top
    while True:
        h_fnt = load_font(SANS_BOLD, h_size)
        h_lines = wrap_words(headline, h_fnt, width)
        while len(h_lines) > max_head_lines and h_size > 8:
            h_size -= 1
            h_fnt = load_font(SANS_BOLD, h_size)
            h_lines = wrap_words(headline, h_fnt, width)
        h_lead = int(round(h_size * head_lead_ratio))
        s_fnt = load_font(SANS, s_size)
        s_lines = wrap_words(sub, s_fnt, width)
        s_lead = int(round(s_size * sub_lead_ratio))
        total = len(h_lines) * h_lead + 4 + len(s_lines) * s_lead
        if total <= avail_h:
            return h_fnt, h_lines, h_lead, s_fnt, s_lines, s_lead
        if h_size > head_floor:
            h_size -= 1
        elif s_size > sub_floor:
            s_size -= 1
        else:
            # Out of room to shrink; return the smallest rendering anyway
            # (caller layout guarantees this never happens for real specs).
            return h_fnt, h_lines, h_lead, s_fnt, s_lines, s_lead


# ------------------------------------------------------------------ shape kit

def star_shape(cx, cy, outer, inner, points=5):
    pts = []
    for i in range(points * 2):
        r = outer if i % 2 == 0 else inner
        ang = math.radians(-90 + i * 180.0 / points)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def spiky_burst(draw, cx, cy, outer, inner, colour, spikes=12, seed=5):
    """Deterministic jagged explosion; the seed fixes the jitter."""
    rng = random.Random(seed)
    pts = []
    for i in range(spikes * 2):
        base = outer if i % 2 == 0 else inner
        r = base * rng.uniform(0.85, 1.15)
        ang = math.radians(i * 180.0 / spikes)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=colour)


def unit(w, h):
    """A length unit that scales with the smaller side of the art box."""
    return min(w, h) / 100.0


# ------------------------------------------------------------------ artwork
# Every artist gets (draw, w, h) for a fresh layer exactly its box size.
# Coordinates are fractions of w/h so the same painter works for the wide
# lead panel and the near-square grid cells.

def art_drones(d, w, h):
    """Night sky, drone silhouettes, orange blasts, lit city below."""
    u = unit(w, h)
    d.rectangle([0, 0, w - 1, h - 1], fill=(11, 17, 40))
    # sky lightens a little toward the horizon
    for i, shade in enumerate(((14, 21, 48), (18, 26, 56), (24, 33, 66))):
        y0 = int(h * (0.30 + 0.14 * i))
        y1 = int(h * (0.44 + 0.14 * i))
        d.rectangle([0, y0, w - 1, min(y1, h - 1)], fill=shade)
    rng = random.Random(20261127)
    for _ in range(42):
        x = rng.randint(2, w - 3)
        y = rng.randint(2, int(h * 0.55))
        r = rng.choice([1, 1, 2])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(228, 230, 240))
    # pale moon, upper right
    mx, my, mr = w * 0.86, h * 0.20, 7 * u
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(238, 232, 205))
    d.ellipse([mx - mr * 0.55, my - mr * 0.25, mx - mr * 0.1, my + mr * 0.2],
              fill=(214, 206, 178))
    # city skyline along the bottom
    base = h * 0.78
    x = 0.0
    rng2 = random.Random(77)
    while x < w:
        bw = rng2.uniform(0.05, 0.11) * w
        bh = rng2.uniform(0.06, 0.20) * h
        d.rectangle([x, base - bh, x + bw, h - 1], fill=(7, 9, 22))
        # lit windows
        for wy in range(int(base - bh) + 4, int(base) - 4, 9):
            for wx in range(int(x) + 4, int(x + bw) - 4, 9):
                if rng2.random() < 0.35:
                    d.rectangle([wx, wy, wx + 3, wy + 4], fill=(255, 196, 80))
        if rng2.random() < 0.3:  # antenna
            d.line([(x + bw / 2, base - bh), (x + bw / 2, base - bh - 6 * u)],
                   fill=(7, 9, 22), width=2)
        x += bw + rng2.uniform(0.005, 0.02) * w
    d.rectangle([0, base, w - 1, h - 1], fill=(5, 7, 18))
    # orange blasts over the skyline
    for bx, by, br, seed in ((0.30, 0.66, 9, 11), (0.62, 0.60, 7, 13),
                             (0.82, 0.70, 5, 17)):
        cx, cy = w * bx, h * by
        spiky_burst(d, cx, cy, br * u, br * u * 0.45, (255, 140, 40),
                    spikes=10, seed=seed)
        d.ellipse([cx - br * u * 0.4, cy - br * u * 0.4,
                   cx + br * u * 0.4, cy + br * u * 0.4], fill=(255, 214, 90))
    # drone silhouettes: small body, four arms, rotor discs, nav lights
    for dx, dy, s in ((0.24, 0.30, 1.0), (0.52, 0.20, 0.8), (0.74, 0.38, 1.15)):
        cx, cy = w * dx, h * dy
        arm = 5.5 * u * s
        d.line([(cx - arm, cy - arm * 0.6), (cx + arm, cy + arm * 0.6)],
               fill=(4, 4, 8), width=max(2, int(1.6 * u)))
        d.line([(cx - arm, cy + arm * 0.6), (cx + arm, cy - arm * 0.6)],
               fill=(4, 4, 8), width=max(2, int(1.6 * u)))
        d.rectangle([cx - 2.2 * u * s, cy - 1.4 * u * s,
                     cx + 2.2 * u * s, cy + 1.4 * u * s], fill=(4, 4, 8))
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            rx, ry = cx + sx * arm, cy + sy * arm * 0.6
            d.ellipse([rx - 2.6 * u * s, ry - 0.9 * u * s,
                       rx + 2.6 * u * s, ry + 0.9 * u * s],
                      fill=(120, 125, 140))
        d.ellipse([cx - 1.1 * u, cy + 1.4 * u * s, cx + 1.1 * u,
                   cy + 3.6 * u * s], fill=(255, 60, 50))
        d.ellipse([cx - 3.4 * u * s, cy - 1 * u, cx - 1.2 * u * s,
                   cy + 1 * u], fill=(80, 255, 120))


def art_parliament(d, w, h):
    """Parliament building (columns + dome) with a 65-65 tie: two equal
    seat blocks, one red, one blue, same count on each side."""
    u = unit(w, h)
    d.rectangle([0, 0, w - 1, h - 1], fill=(208, 222, 232))
    # pale sun glow, upper left
    sx, sy, sr = w * 0.14, h * 0.16, 9 * u
    d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(250, 238, 190))
    # lawn
    ground = h * 0.80
    d.rectangle([0, ground, w - 1, h - 1], fill=(104, 138, 92))
    # building body
    bx0, bx1 = w * 0.30, w * 0.70
    by0, by1 = h * 0.34, ground
    d.rectangle([bx0, by0, bx1, by1], fill=(196, 190, 172))
    d.rectangle([bx0 - 3 * u, by1 - 2 * u, bx1 + 3 * u, by1], fill=(168, 160, 140))
    # columns
    n_col = 5
    col_w = (bx1 - bx0) / (n_col * 2 + 1)
    for i in range(n_col):
        cx0 = bx0 + col_w * (2 * i + 1)
        d.rectangle([cx0, by0 + 4 * u, cx0 + col_w, by1 - 2 * u],
                    fill=(238, 234, 222))
        d.rectangle([cx0 - 0.4 * u, by0 + 2.5 * u, cx0 + col_w + 0.4 * u,
                     by0 + 4 * u], fill=(226, 221, 206))
    # pediment triangle
    d.polygon([(bx0 - 2 * u, by0), (bx1 + 2 * u, by0),
               (w / 2, by0 - 7 * u)], fill=(210, 204, 186))
    # dome: drum + half-dome + finial
    dome_cx, dome_base = w / 2, by0 - 7 * u
    drum_w, drum_h = 13 * u, 5 * u
    d.rectangle([dome_cx - drum_w, dome_base - drum_h,
                 dome_cx + drum_w, dome_base], fill=(176, 170, 152))
    d.pieslice([dome_cx - drum_w, dome_base - drum_h - 2 * drum_w,
                dome_cx + drum_w, dome_base - drum_h + 2 * drum_w],
               start=180, end=360, fill=(74, 108, 148))
    d.line([(dome_cx, dome_base - drum_h - 2 * drum_w),
            (dome_cx, dome_base - drum_h - 2 * drum_w - 4 * u)],
           fill=(74, 108, 148), width=max(2, int(u)))
    d.ellipse([dome_cx - 1.2 * u, dome_base - drum_h - 2 * drum_w - 5.2 * u,
               dome_cx + 1.2 * u, dome_base - drum_h - 2 * drum_w - 2.8 * u],
              fill=(255, 196, 64))
    # two equal seat blocks on the lawn: 5 columns x 2 rows each
    for side, colour in ((-1, (178, 40, 44)), (1, (38, 88, 158))):
        block_cx = w / 2 + side * w * 0.21
        for row in range(2):
            for col in range(5):
                px = block_cx + (col - 2) * 4.4 * u
                py = h * 0.86 + row * 4.6 * u
                d.ellipse([px - 1.7 * u, py - 1.7 * u,
                           px + 1.7 * u, py + 1.7 * u], fill=colour)


def art_pact(d, w, h):
    """Three flag poles with the flags of Turkiye, Saudi Arabia and
    Pakistan, each with a small shield at its base."""
    u = unit(w, h)
    # dusk sky in bands
    bands = ((250, 222, 176), (244, 196, 140), (232, 164, 104))
    for i, shade in enumerate(bands):
        d.rectangle([0, int(h * i / 3), w - 1, int(h * (i + 1) / 3)],
                    fill=shade)
    d.rectangle([0, h * 0.82, w - 1, h - 1], fill=(186, 164, 128))
    pole_top, pole_bot = h * 0.10, h * 0.86
    pole_xs = (0.12, 0.42, 0.72)
    flag_w, flag_h = w * 0.22, h * 0.17

    def crescent(cx, cy, r, colour, bg):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour)
        d.ellipse([cx - r * 0.55, cy - r * 0.85, cx + r * 1.15,
                   cy + r * 0.85], fill=bg)

    def flag_turkiye(x0, y0):
        d.rectangle([x0, y0, x0 + flag_w, y0 + flag_h], fill=(227, 10, 23))
        crescent(x0 + flag_w * 0.42, y0 + flag_h / 2, flag_h * 0.30,
                 WHITE, (227, 10, 23))
        d.polygon(star_shape(x0 + flag_w * 0.62, y0 + flag_h / 2,
                             flag_h * 0.20, flag_h * 0.085), fill=WHITE)

    def flag_saudi(x0, y0):
        d.rectangle([x0, y0, x0 + flag_w, y0 + flag_h], fill=(0, 122, 61))
        d.rectangle([x0 + flag_w * 0.18, y0 + flag_h * 0.30,
                     x0 + flag_w * 0.82, y0 + flag_h * 0.38], fill=WHITE)
        d.rectangle([x0 + flag_w * 0.30, y0 + flag_h * 0.66,
                     x0 + flag_w * 0.70, y0 + flag_h * 0.74], fill=WHITE)

    def flag_pakistan(x0, y0):
        d.rectangle([x0, y0, x0 + flag_w * 0.25, y0 + flag_h], fill=WHITE)
        d.rectangle([x0 + flag_w * 0.25, y0, x0 + flag_w, y0 + flag_h],
                    fill=(1, 65, 28))
        crescent(x0 + flag_w * 0.58, y0 + flag_h / 2, flag_h * 0.28,
                 WHITE, (1, 65, 28))
        d.polygon(star_shape(x0 + flag_w * 0.76, y0 + flag_h / 2,
                             flag_h * 0.16, flag_h * 0.07), fill=WHITE)

    painters = (flag_turkiye, flag_saudi, flag_pakistan)
    shield_cols = ((227, 10, 23), (0, 122, 61), (1, 65, 28))
    for px_frac, painter, scol in zip(pole_xs, painters, shield_cols):
        px = w * px_frac
        d.rectangle([px - 0.8 * u, pole_top, px + 0.8 * u, pole_bot],
                    fill=(58, 48, 38))
        d.ellipse([px - 1.6 * u, pole_top - 1.6 * u,
                   px + 1.6 * u, pole_top + 1.6 * u], fill=(255, 196, 64))
        painter(px + 0.8 * u, pole_top + 0.5 * u)
        # shield at the pole base
        scx, scy = px, h * 0.93
        sw, sh = 7 * u, 8 * u
        d.polygon([(scx - sw, scy - sh), (scx + sw, scy - sh),
                   (scx + sw, scy + sh * 0.4), (scx, scy + sh),
                   (scx - sw, scy + sh * 0.4)],
                  fill=scol, outline=WHITE, width=max(1, int(0.7 * u)))


def art_garment(d, w, h):
    """Garment factory: a shirt, thread spools and a downward arrow."""
    u = unit(w, h)
    d.rectangle([0, 0, w - 1, h - 1], fill=(238, 231, 218))
    # factory windows, top
    for wx0 in (0.06, 0.56):
        x0, x1 = w * wx0, w * (wx0 + 0.30)
        y0, y1 = h * 0.06, h * 0.34
        d.rectangle([x0, y0, x1, y1], fill=(178, 208, 224))
        d.line([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)],
               fill=(238, 231, 218), width=max(2, int(1.2 * u)))
        d.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)],
               fill=(238, 231, 218), width=max(2, int(1.2 * u)))
    d.rectangle([0, h * 0.86, w - 1, h - 1], fill=(198, 188, 172))
    # shirt, left-centre
    cx = w * 0.30
    top, bot = h * 0.40, h * 0.86
    sh_w = w * 0.17
    collar = 3.2 * u
    shirt = (58, 116, 172)
    d.polygon([
        (cx - collar, top), (cx + collar, top),
        (cx + sh_w, top + 2 * u), (cx + sh_w + 5 * u, top + 9 * u),
        (cx + sh_w + 1 * u, top + 15 * u), (cx + sh_w - 2 * u, top + 10 * u),
        (cx + sh_w * 0.62, top + 9 * u), (cx + sh_w * 0.62, bot),
        (cx - sh_w * 0.62, bot), (cx - sh_w * 0.62, top + 9 * u),
        (cx - sh_w + 2 * u, top + 10 * u), (cx - sh_w - 1 * u, top + 15 * u),
        (cx - sh_w - 5 * u, top + 9 * u), (cx - sh_w, top + 2 * u),
    ], fill=shirt)
    d.polygon([(cx - collar, top), (cx, top + 4.5 * u), (cx + collar, top)],
              fill=(238, 231, 218))
    # buttons down the placket
    for i in range(3):
        by = top + (10 + i * 9) * u
        d.ellipse([cx - 1.1 * u, by - 1.1 * u, cx + 1.1 * u, by + 1.1 * u],
                  fill=WHITE)
    # thread spools, centre-right
    for sx_frac, thread in ((0.58, (198, 60, 60)), (0.70, (40, 130, 80))):
        sx = w * sx_frac
        sw, sh = 4.5 * u, 16 * u
        sy0 = h * 0.52
        d.rectangle([sx - sw, sy0, sx + sw, sy0 + sh], fill=thread)
        d.ellipse([sx - sw - 1 * u, sy0 - 1.6 * u, sx + sw + 1 * u,
                   sy0 + 1.6 * u], fill=(178, 138, 88))
        d.ellipse([sx - sw - 1 * u, sy0 + sh - 1.6 * u, sx + sw + 1 * u,
                   sy0 + sh + 1.6 * u], fill=(178, 138, 88))
        d.line([(sx, sy0 + sh + 1.6 * u), (sx + 3 * u, h * 0.86)],
               fill=thread, width=max(1, int(0.8 * u)))
    # downward arrow, far right
    ax = w * 0.88
    ay0, ay1 = h * 0.42, h * 0.86
    aw = 4.5 * u
    d.rectangle([ax - aw, ay0, ax + aw, ay1 - 8 * u], fill=RED)
    d.polygon([(ax - 8.5 * u, ay1 - 8 * u), (ax + 8.5 * u, ay1 - 8 * u),
               (ax, ay1)], fill=RED)


def art_desert(d, w, h):
    """Desert dunes, a low sun and a guard-post watchtower silhouette."""
    u = unit(w, h)
    bands = ((255, 216, 138), (246, 178, 96), (234, 146, 78))
    for i, shade in enumerate(bands):
        d.rectangle([0, int(h * i / 3), w - 1, int(h * (i + 1) / 3)],
                    fill=shade)
    # sun with halo
    sx, sy = w * 0.72, h * 0.22
    for r, col in ((13 * u, (255, 226, 150)), (10 * u, (255, 240, 190)),
                   (7.5 * u, (255, 250, 220))):
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)
    # dune ridges: layered sine curves, darker toward the viewer
    def dune(y_base, amp, colour, y_floor):
        pts = [(0, h)]
        steps = 24
        for i in range(steps + 1):
            x = w * i / steps
            y = y_base + amp * math.sin(i * math.pi * 2.2 / steps + 0.6)
            pts.append((x, y))
        pts.append((w, h))
        d.polygon(pts, fill=colour)

    dune(h * 0.55, h * 0.045, (216, 166, 92), h)
    dune(h * 0.70, h * 0.05, (196, 142, 70), h)
    dune(h * 0.84, h * 0.05, (168, 116, 54), h)
    # watchtower silhouette, left side
    tx = w * 0.20
    plat_y = h * 0.52
    leg_top, leg_bot = h * 0.86, h * 0.52
    tower = (58, 40, 24)
    lw = max(2, int(1.4 * u))
    d.line([(tx - 6 * u, leg_bot), (tx - 3.5 * u, plat_y)], fill=tower,
           width=lw)
    d.line([(tx + 6 * u, leg_bot), (tx + 3.5 * u, plat_y)], fill=tower,
           width=lw)
    d.line([(tx - 5.2 * u, h * 0.70), (tx + 5.2 * u, h * 0.70)],
           fill=tower, width=lw)
    d.line([(tx - 4.4 * u, h * 0.60), (tx + 4.4 * u, h * 0.78)],
           fill=tower, width=max(1, int(u)))
    d.line([(tx + 4.4 * u, h * 0.60), (tx - 4.4 * u, h * 0.78)],
           fill=tower, width=max(1, int(u)))
    # platform + cabin + roof
    d.rectangle([tx - 8 * u, plat_y - 1.6 * u, tx + 8 * u, plat_y],
                fill=tower)
    cab_y0, cab_y1 = plat_y - 9 * u, plat_y - 1.6 * u
    d.rectangle([tx - 6.5 * u, cab_y0, tx + 6.5 * u, cab_y1], fill=tower)
    d.rectangle([tx - 2 * u, cab_y0 + 2 * u, tx + 2 * u, cab_y0 + 5.5 * u],
                fill=(255, 216, 138))
    d.polygon([(tx - 8 * u, cab_y0), (tx + 8 * u, cab_y0),
               (tx, cab_y0 - 4.5 * u)], fill=tower)
    d.line([(tx, cab_y0 - 4.5 * u), (tx, cab_y0 - 9 * u)], fill=tower,
           width=max(1, int(u)))
    d.polygon([(tx, cab_y0 - 9 * u), (tx + 6 * u, cab_y0 - 7.6 * u),
               (tx, cab_y0 - 6.2 * u)], fill=(178, 30, 32))


ARTWORK = {
    "drones": art_drones,
    "parliament": art_parliament,
    "pact": art_pact,
    "garment": art_garment,
    "desert": art_desert,
}


def paste_artwork(img, box, key):
    """Paint one illustration on its own layer, clipped exactly to box."""
    x0, y0, x1, y1 = box
    layer = Image.new("RGB", (x1 - x0, y1 - y0))
    ARTWORK[key](ImageDraw.Draw(layer), x1 - x0, y1 - y0)
    img.paste(layer, (x0, y0))


# ------------------------------------------------------------------ page

def render_page(spec):
    img = Image.new("RGB", (PAGE, PAGE), PAPER)
    d = ImageDraw.Draw(img)

    # ---- masthead ----
    kick = load_font(SANS_BOLD, 25)
    d.text((PAGE // 2, 22), spec["kicker"], font=kick, fill=GREY, anchor="mt")
    date_size = single_line_size(SERIF_BOLD, spec["date_line"], 66, 40,
                                 COL_W, step=2)
    d.text((PAGE // 2, 54), spec["date_line"],
           font=load_font(SERIF_BOLD, date_size), fill=INK, anchor="mt")
    d.rectangle([EDGE, 138, RIGHT - 1, 143], fill=RED)
    d.rectangle([EDGE, 150, RIGHT - 1, 152], fill=INK)

    stories = spec["stories"]
    lead, grid, strip = stories[0], stories[1:5], stories[5]

    # ---- lead panel ----
    d.rectangle([EDGE, 166, RIGHT - 1, 477], fill=WHITE,
                outline=INK, width=3)
    paste_artwork(img, (EDGE + 3, 169, RIGHT - 3, 325), lead["art"])
    text_x = EDGE + 16
    text_w = RIGHT - EDGE - 32
    h_fnt, h_lines, h_lead, s_fnt, s_lines, s_lead = size_text_block(
        lead["headline"], lead["sub"], text_w, 475 - 335,
        43, 20, 1.12, 24, 16, 1.25, 3)
    y = paint_lines(d, text_x, 335, h_lines, h_fnt, INK, h_lead)
    paint_lines(d, text_x, y + 4, s_lines, s_fnt, GREY, s_lead)

    # ---- grid of four cells ----
    cell_w, cell_h, gap = 477, 160, 14
    for i, story in enumerate(grid):
        cx = EDGE + (i % 2) * (cell_w + gap)
        cy = 492 + (i // 2) * (cell_h + gap)
        d.rectangle([cx, cy, cx + cell_w - 1, cy + cell_h - 1],
                    fill=WHITE, outline=INK, width=3)
        paste_artwork(img, (cx + 3, cy + 3, cx + 151, cy + 157),
                      story["art"])
        tx = cx + 161
        tw = cx + cell_w - 3 - tx
        tag_fnt = load_font(SANS_BOLD, 17)
        d.text((tx, cy + 10), story["tag"], font=tag_fnt, fill=RED,
               anchor="lt")
        h_fnt, h_lines, h_lead, s_fnt, s_lines, s_lead = size_text_block(
            story["headline"], story["sub"], tw, 157 - 34,
            26, 19, 1.14, 19, 14, 1.22, 3)
        y = paint_lines(d, tx, cy + 34, h_lines, h_fnt, INK, h_lead)
        paint_lines(d, tx, y + 3, s_lines, s_fnt, GREY, s_lead)

    # ---- bottom strip ----
    d.rectangle([EDGE, 826, RIGHT - 1, 903], fill=INK)
    mid_y = 826 + 39
    tag_fnt = load_font(SANS_BOLD, 24)
    tag_w = tag_fnt.getlength(strip["tag"])
    d.text((46, mid_y), strip["tag"], font=tag_fnt, fill=GOLD, anchor="lm")
    hx = 46 + int(tag_w) + 14
    hw = RIGHT - 14 - hx
    h_size = single_line_size(SANS_BOLD, strip["headline"], 30, 20, hw)
    d.text((hx, mid_y), strip["headline"],
           font=load_font(SANS_BOLD, h_size), fill=WHITE, anchor="lm")

    # ---- brief line ----
    b_size = single_line_size(SANS, spec["brief"], 21, 16, COL_W)
    d.text((EDGE, 918), spec["brief"], font=load_font(SANS, b_size),
           fill=GREY, anchor="lt")

    return img


def main(argv):
    if len(argv) != 3:
        raise SystemExit("usage: compose.py <day-json-path> <output-png-path>")
    with open(argv[1], "r", encoding="utf-8") as fh:
        spec = json.load(fh)
    render_page(spec).save(argv[2], format="PNG")


if __name__ == "__main__":
    main(sys.argv)
