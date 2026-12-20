#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One procedural still image, Python standard library only.
A large orange tabby sits on a keyboard, caught mid-mash, staring at the
camera with wide innocent eyes while the glowing monitor behind it shows
the gibberish it just typed. Renders a 1200x900 PNG.
"""

import math
import os
import struct
import zlib

W, H = 1200, 900

# ---------------------------------------------------------------- canvas ---
ROWS = [bytearray(W * 3) for _ in range(H)]


def _clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else int(v)


def blend_px(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        row = ROWS[y]
        i = x * 3
        if alpha >= 1.0:
            row[i], row[i + 1], row[i + 2] = color[0], color[1], color[2]
        elif alpha > 0.0:
            a = alpha
            b = 1.0 - a
            row[i] = _clamp(color[0] * a + row[i] * b)
            row[i + 1] = _clamp(color[1] * a + row[i + 1] * b)
            row[i + 2] = _clamp(color[2] * a + row[i + 2] * b)


def hline(y, x0, x1, color, alpha=1.0):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    row = ROWS[y]
    if alpha >= 1.0:
        seg = bytes(color) * (x1 - x0 + 1)
        row[x0 * 3:(x1 + 1) * 3] = seg
    else:
        for x in range(x0, x1 + 1):
            blend_px(x, y, color, alpha)


def fill_rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(int(y0), int(y1) + 1):
        hline(y, x0, x1, color, alpha)


def rounded_rect(x0, y0, x1, y1, r, color, alpha=1.0):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
    for y in range(y0, y1 + 1):
        if y < y0 + r:
            dy = (y0 + r) - y
            inset = r - math.sqrt(max(0.0, r * r - dy * dy))
        elif y > y1 - r:
            dy = y - (y1 - r)
            inset = r - math.sqrt(max(0.0, r * r - dy * dy))
        else:
            inset = 0
        hline(y, x0 + inset, x1 - inset, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    if rx <= 0 or ry <= 0:
        return
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - t * t)
        hline(y, cx - dx, cx + dx, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x_a, y_a = points[i]
            x_b, y_b = points[(i + 1) % n]
            if y_a == y_b:
                continue
            if min(y_a, y_b) <= y < max(y_a, y_b):
                xs.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(y, xs[i], xs[i + 1], color, alpha)


def thick_line(x0, y0, x1, y1, width, color, alpha=1.0):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / max(1.0, width * 0.35)))
    r = width / 2.0
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, color, alpha)


def curve(points, width, color, alpha=1.0):
    """Smooth polyline through points (quadratic midpoints)."""
    if len(points) < 3:
        for i in range(len(points) - 1):
            thick_line(points[i][0], points[i][1],
                       points[i + 1][0], points[i + 1][1], width, color, alpha)
        return
    prev = points[0]
    for i in range(1, len(points) - 1):
        cx, cy = points[i]
        nx, ny = points[i + 1]
        mid = ((cx + nx) / 2.0, (cy + ny) / 2.0)
        for s in range(1, 13):
            t = s / 12.0
            x = (1 - t) ** 2 * prev[0] + 2 * (1 - t) * t * cx + t * t * mid[0]
            y = (1 - t) ** 2 * prev[1] + 2 * (1 - t) * t * cy + t * t * mid[1]
            ellipse(x, y, width / 2.0, width / 2.0, color, alpha)
        prev = mid
    thick_line(prev[0], prev[1], points[-1][0], points[-1][1], width, color, alpha)


def lerp_color(a, b, t):
    return tuple(_clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------------ font ---
# Compact 5x7 bitmap font (rows top to bottom, '#' = ink).
_FONT_SRC = {
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".#### #.... #.... #.... #.... #.... .####",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".#### #.... #.... #.### #...# #...# .###.",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    "J": "..### ...#. ...#. ...#. ...#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# ##..# #.#.# #..## #...# #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#",
    "X": "#...# .#.#. ..#.. ..#.. ..#.. .#.#. #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    ";": "..... ..#.. ..#.. ..... ..#.. ..#.. .#...",
    ",": "..... ..... ..... ..... ..#.. ..#.. .#...",
    ".": "..... ..... ..... ..... ..... ..... ..#..",
    "/": "....# ....# ...#. ..#.. .#... #.... #....",
    "!": "..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..",
    "?": ".###. #...# ....# ...#. ..#.. ..... ..#..",
    "'": "..#.. ..#.. .#... ..... ..... ..... .....",
    " ": "..... ..... ..... ..... ..... ..... .....",
}
FONT = {k: v.split() for k, v in _FONT_SRC.items()}


def draw_text(x, y, text, scale, color, alpha=1.0, tracking=None):
    step = 6 * scale if tracking is None else tracking
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, cell in enumerate(row):
                if cell == "#":
                    fill_rect(cx + gx * scale, y + gy * scale,
                              cx + (gx + 1) * scale - 1,
                              y + (gy + 1) * scale - 1, color, alpha)
        cx += step
    return cx


def text_width(text, scale, tracking=None):
    step = 6 * scale if tracking is None else tracking
    return len(text) * step - scale


# --------------------------------------------------------------- palette ---
INK = (24, 22, 34)
WALL_TOP = (26, 34, 58)
WALL_BOT = (13, 16, 30)
DESK = (52, 40, 44)
DESK_DARK = (34, 26, 32)
BEZEL = (18, 20, 30)
SCREEN = (214, 240, 244)
SCREEN_DIM = (168, 214, 226)
SCREEN_INK = (22, 44, 66)
KEYBOARD = (30, 31, 42)
KEY_TOP = (74, 80, 102)
KEY_SIDE = (48, 52, 70)
KEY_LETTER = (226, 232, 244)
FUR = (238, 140, 52)
FUR_LIGHT = (252, 176, 92)
FUR_DARK = (196, 96, 30)
FUR_STRIPE = (172, 78, 24)
CREAM = (255, 236, 205)
PINK = (244, 130, 150)
PINK_DARK = (214, 92, 116)
EYE_GREEN = (66, 168, 96)
WHITE = (255, 255, 255)


def draw_background():
    for y in range(H):
        t = y / (H - 1)
        color = lerp_color(WALL_TOP, WALL_BOT, t)
        hline(y, 0, W - 1, color)
    # soft vignette glow behind the monitor
    for r in range(560, 120, -40):
        ellipse(600, 300, r * 1.25, r * 0.8, (70, 110, 140), alpha=0.05)
    # desk surface
    polygon([(0, 700), (W, 700), (W, H), (0, H)], DESK)
    polygon([(0, 700), (W, 700), (W, 726), (0, 726)], lerp_color(DESK, WHITE, 0.10))
    for i in range(26):  # faint desk grain
        y = 742 + i * 6
        x0 = (i * 173) % 500
        hline(y, x0, x0 + 260 + (i * 97) % 300, DESK_DARK, alpha=0.35)


def draw_monitor():
    # stand
    polygon([(560, 452), (640, 452), (668, 540), (532, 540)], BEZEL)
    ellipse(600, 548, 150, 20, (10, 12, 20), alpha=0.55)
    rounded_rect(492, 532, 708, 556, 10, BEZEL)
    # bezel + screen
    rounded_rect(150, 36, 1050, 470, 26, (8, 10, 18), alpha=0.6)   # drop shadow
    rounded_rect(140, 26, 1040, 460, 26, BEZEL)
    rounded_rect(164, 50, 1016, 436, 14, SCREEN)
    # screen gradient wash
    for y in range(50, 437):
        t = (y - 50) / 386.0
        hline(y, 172, 1008, lerp_color(SCREEN, SCREEN_DIM, t * 0.55), alpha=0.55)
    # window chrome
    rounded_rect(164, 50, 1016, 96, 14, (196, 226, 234))
    fill_rect(164, 82, 1016, 96, (196, 226, 234))
    for i, c in enumerate([(238, 102, 96), (246, 190, 84), (110, 205, 130)]):
        ellipse(196 + i * 34, 73, 10, 10, c)
    draw_text(310, 60, "UNTITLED DOCUMENT", 3, (90, 120, 140))
    # the gibberish the cat just typed — big and readable
    lines = ["asdfghjkl;", "qwertyuiop", "zxcvbnm,./"]
    for i, line in enumerate(lines):
        y = 122 + i * 86
        draw_text(214, y, line, 9, SCREEN_INK)
    # blinking-block cursor after the last line
    cx = 214 + text_width(lines[-1], 9) + 18
    fill_rect(cx, 122 + 2 * 86, cx + 34, 122 + 2 * 86 + 62, SCREEN_INK)
    # screen glare
    polygon([(700, 50), (1016, 50), (820, 436), (560, 436)], WHITE, alpha=0.10)
    # power LED
    ellipse(590, 449, 5, 5, (120, 230, 160))


def draw_keyboard():
    # base with perspective
    polygon([(96, 716), (1104, 716), (1152, 884), (48, 884)], (12, 13, 20), alpha=0.65)
    polygon([(90, 700), (1110, 700), (1158, 872), (42, 872)], KEYBOARD)
    polygon([(90, 700), (1110, 700), (1122, 726), (78, 726)],
            lerp_color(KEYBOARD, WHITE, 0.14))
    rows = ["QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,./"]
    for r, letters in enumerate(rows):
        y_top = 710 + r * 40
        spread = 1.0 + r * 0.055
        key_w = 88 * spread
        total = key_w * len(letters) + 8 * (len(letters) - 1)
        x = 600 - total / 2 + (r - 1) * 14
        for ch in letters:
            pressed = (ch == "J")  # the key under the paw, sunk + tilted
            dy = 6 if pressed else 0
            top = (250, 196, 92) if pressed else KEY_TOP
            if pressed:
                polygon([(x + 4, y_top + dy), (x + key_w - 2, y_top + dy + 6),
                         (x + key_w - 6, y_top + 34 + dy), (x, y_top + 28 + dy)],
                        top)
            else:
                rounded_rect(x, y_top + 5, x + key_w, y_top + 36, 7, KEY_SIDE)
                rounded_rect(x + 3, y_top, x + key_w - 3, y_top + 32, 7, top)
            lw = text_width(ch, 4)
            draw_text(x + (key_w - lw) / 2, y_top + 3 + dy, ch, 4,
                      INK if pressed else KEY_LETTER)
            x += key_w + 8
    # space bar row, clear below the letter rows
    rounded_rect(360, 838, 840, 866, 8, KEY_SIDE)
    rounded_rect(364, 834, 836, 862, 8, KEY_TOP)


def fur_strokes(cx, cy, rx, ry, count, color, alpha=0.35, seed=7):
    for i in range(count):
        a = math.sin(seed * 31.7 + i * 12.9898) * 43758.5453
        frac = a - math.floor(a)
        b = math.sin(seed * 17.3 + i * 78.233) * 12543.123
        frac2 = b - math.floor(b)
        ang = frac * math.tau
        rad = math.sqrt(frac2) * 0.92
        x = cx + math.cos(ang) * rx * rad
        y = cy + math.sin(ang) * ry * rad
        thick_line(x, y, x + 7, y + 13, 3, color, alpha=alpha)


def draw_cat_body():
    # tail curling around the side, tip up in protest
    curve([(300, 790), (170, 820), (120, 740), (150, 640)], 62, FUR_DARK)
    curve([(300, 790), (170, 820), (120, 740), (150, 640)], 48, FUR)
    for t in (0.25, 0.5, 0.75):
        x = 300 + (150 - 300) * t
        y = 790 - 150 * t * t
        thick_line(x - 20, y, x + 20, y - 8, 12, FUR_STRIPE, alpha=0.8)
    ellipse(150, 632, 30, 34, CREAM)  # tail tip
    # haunches + torso (big, fills the frame)
    ellipse(600, 700, 360, 215, FUR_DARK)
    ellipse(600, 688, 348, 205, FUR)
    ellipse(600, 640, 300, 180, FUR_LIGHT, alpha=0.55)
    # cream chest bib
    ellipse(600, 700, 168, 150, CREAM)
    ellipse(600, 660, 150, 128, lerp_color(CREAM, WHITE, 0.35))
    # side stripes
    for side in (-1, 1):
        for i in range(3):
            y = 600 + i * 52
            curve([(600 + side * 300, y), (600 + side * 262, y + 16),
                   (600 + side * 232, y + 8)], 15, FUR_STRIPE, alpha=0.75)
    fur_strokes(600, 660, 320, 180, 130, FUR_DARK, alpha=0.22, seed=11)
    fur_strokes(600, 700, 150, 130, 60, (226, 196, 150), alpha=0.4, seed=13)


def draw_ear(cx, cy, flip):
    outer = [(cx, cy), (cx + flip * 118, cy - 150), (cx + flip * 168, cy + 66)]
    polygon(outer, FUR_DARK)
    inner = [(cx + flip * 26, cy - 8), (cx + flip * 112, cy - 112),
             (cx + flip * 138, cy + 44)]
    polygon(inner, FUR)
    inner2 = [(cx + flip * 52, cy - 2), (cx + flip * 108, cy - 78),
              (cx + flip * 122, cy + 34)]
    polygon(inner2, PINK)
    # ear tuft
    thick_line(cx + flip * 112, cy - 140, cx + flip * 132, cy - 178, 7, FUR_DARK)


def draw_eye(cx, cy):
    # wide, round, staring straight at the camera — pure denial
    ellipse(cx, cy, 56, 62, WHITE)
    ellipse(cx, cy + 4, 44, 50, EYE_GREEN)
    ellipse(cx, cy + 6, 40, 46, lerp_color(EYE_GREEN, (20, 90, 50), 0.45))
    ellipse(cx, cy + 6, 21, 30, INK)                    # big round pupil
    ellipse(cx - 15, cy - 16, 13, 13, WHITE)             # main highlight
    ellipse(cx + 16, cy + 20, 6, 6, WHITE, alpha=0.9)    # catchlight
    # upper lid line, lifted high
    curve([(cx - 54, cy - 34), (cx, cy - 64), (cx + 54, cy - 34)], 9, FUR_STRIPE)


def draw_cat_head():
    cx, cy = 600, 408
    draw_ear(cx - 196, cy - 118, -1)
    draw_ear(cx + 196, cy - 118, 1)
    # head
    ellipse(cx, cy, 272, 232, FUR_DARK)
    ellipse(cx, cy - 6, 262, 222, FUR)
    ellipse(cx, cy - 66, 220, 160, FUR_LIGHT, alpha=0.6)
    # cheek fluff
    for side in (-1, 1):
        polygon([(cx + side * 238, cy + 60), (cx + side * 300, cy + 118),
                 (cx + side * 226, cy + 128)], FUR)
        polygon([(cx + side * 226, cy + 118), (cx + side * 282, cy + 176),
                 (cx + side * 206, cy + 178)], FUR)
    # forehead tabby stripes (the classic M)
    for dx, tilt in ((-92, -16), (-34, -6), (34, 6), (92, 16)):
        curve([(cx + dx + tilt, cy - 196), (cx + dx, cy - 150),
               (cx + dx - tilt // 2, cy - 112)], 17, FUR_STRIPE, alpha=0.85)
    # cheek stripes
    for side in (-1, 1):
        for i in range(2):
            y = cy + 34 + i * 46
            curve([(cx + side * 252, y), (cx + side * 206, y + 12),
                   (cx + side * 168, y + 6)], 13, FUR_STRIPE, alpha=0.7)
    # muzzle
    ellipse(cx, cy + 118, 148, 96, CREAM)
    ellipse(cx - 66, cy + 104, 78, 62, lerp_color(CREAM, WHITE, 0.4))
    ellipse(cx + 66, cy + 104, 78, 62, lerp_color(CREAM, WHITE, 0.4))
    # raised brows — the denial is in the eyebrows
    curve([(cx - 168, cy - 118), (cx - 112, cy - 146), (cx - 54, cy - 124)],
          13, FUR_STRIPE)
    curve([(cx + 54, cy - 124), (cx + 112, cy - 146), (cx + 168, cy - 118)],
          13, FUR_STRIPE)
    draw_eye(cx - 112, cy - 28)
    draw_eye(cx + 112, cy - 28)
    # nose
    polygon([(cx - 30, cy + 74), (cx + 30, cy + 74), (cx, cy + 106)], PINK_DARK)
    polygon([(cx - 24, cy + 76), (cx + 24, cy + 76), (cx, cy + 100)], PINK)
    ellipse(cx - 9, cy + 82, 7, 4, WHITE, alpha=0.75)
    # small flat mouth, pressed shut: "I said nothing."
    thick_line(cx, cy + 106, cx, cy + 122, 6, (150, 84, 70))
    curve([(cx - 44, cy + 130), (cx, cy + 124), (cx + 44, cy + 130)],
          7, (150, 84, 70))
    # chin
    ellipse(cx, cy + 168, 52, 26, lerp_color(CREAM, WHITE, 0.5), alpha=0.8)
    # whiskers, fanned wide
    for side in (-1, 1):
        for i, dy in enumerate((-26, 0, 26)):
            x0 = cx + side * 96
            y0 = cy + 96 + dy // 2
            curve([(x0, y0), (cx + side * 210, y0 + dy),
                   (cx + side * 318, y0 + dy * 2 - 6)], 5, WHITE, alpha=0.92)
    fur_strokes(cx, cy - 40, 240, 190, 110, FUR_DARK, alpha=0.18, seed=23)


def draw_raised_paw():
    """Left paw held up, pad to camera: 'wasn't me.'"""
    curve([(392, 700), (318, 640), (282, 566)], 96, FUR_DARK)
    curve([(392, 700), (318, 640), (282, 566)], 82, FUR)
    for i in range(3):  # arm stripes
        t = 0.3 + i * 0.22
        x = 392 + (282 - 392) * t
        y = 700 + (566 - 700) * t
        thick_line(x - 30, y + 6, x + 26, y - 14, 13, FUR_STRIPE, alpha=0.75)
    # paw + toes
    ellipse(272, 522, 66, 74, FUR_DARK)
    ellipse(272, 516, 58, 66, FUR_LIGHT)
    for dx in (-40, -14, 14, 40):
        ellipse(272 + dx, 462, 17, 22, FUR_LIGHT)
        ellipse(272 + dx, 466, 9, 12, PINK)
    # main pad
    ellipse(272, 534, 34, 28, PINK)
    ellipse(262, 524, 12, 9, lerp_color(PINK, WHITE, 0.45))


def draw_pressing_paw():
    """Right paw planted on the keyboard, one key sunk beneath it."""
    curve([(806, 696), (852, 742), (884, 786)], 100, FUR_DARK)
    curve([(806, 696), (852, 742), (884, 786)], 86, FUR)
    for i in range(2):
        t = 0.35 + i * 0.3
        x = 806 + (884 - 806) * t
        y = 696 + (786 - 696) * t
        thick_line(x - 28, y - 16, x + 30, y + 8, 13, FUR_STRIPE, alpha=0.75)
    # contact shadow on the keys
    ellipse(892, 824, 96, 26, (8, 9, 14), alpha=0.5)
    # paw draped over the keys, toes spread
    ellipse(892, 796, 82, 52, FUR_DARK)
    ellipse(892, 788, 74, 46, FUR)
    ellipse(892, 774, 58, 34, FUR_LIGHT, alpha=0.8)
    for dx in (-56, -20, 18, 54):
        ellipse(892 + dx, 824, 20, 24, FUR)
        thick_line(892 + dx, 836, 892 + dx, 846, 5, FUR_STRIPE, alpha=0.8)


def draw_denial_details():
    """Comedy beats that sell the lie: one sweat drop, waving motion arcs."""
    # single sweat drop flying off the temple — caught, and sweating it
    polygon([(884, 252), (858, 306), (910, 306)], (140, 205, 240))
    ellipse(884, 308, 27, 27, (140, 205, 240))
    ellipse(884, 312, 20, 20, (178, 226, 250))
    ellipse(875, 300, 7, 10, WHITE, alpha=0.85)
    thick_line(838, 238, 862, 258, 6, (140, 205, 240), alpha=0.8)
    thick_line(922, 232, 904, 256, 6, (140, 205, 240), alpha=0.8)
    # motion arcs beside the raised paw: it is waving the accusation away
    for r, a in ((104, 0.85), (136, 0.6), (168, 0.38)):
        pts = []
        for i in range(13):
            ang = math.radians(150 + i * 7)
            pts.append((272 + r * math.cos(ang), 512 + r * math.sin(ang)))
        curve(pts, 9, (255, 214, 130), alpha=a)
    # soft shadow the chin casts on the cream chest
    ellipse(600, 646, 150, 40, (196, 140, 96), alpha=0.35)
    # faint blush of embarrassment on both cheeks
    ellipse(430, 500, 44, 26, PINK, alpha=0.28)
    ellipse(770, 500, 44, 26, PINK, alpha=0.28)


def render():
    draw_background()
    draw_monitor()
    draw_cat_body()
    draw_keyboard()          # foreground: cat sits ON it
    draw_cat_head()
    draw_raised_paw()
    draw_pressing_paw()
    draw_denial_details()
    # rim light from the screen along the top of the head and shoulders
    curve([(404, 300), (600, 196), (796, 300)], 10, (190, 232, 240), alpha=0.35)
    curve([(300, 620), (420, 540), (560, 516)], 8, (190, 232, 240), alpha=0.22)
    curve([(900, 620), (790, 545), (660, 518)], 8, (190, 232, 240), alpha=0.22)


def write_png(path):
    raw = bytearray()
    for row in ROWS:
        raw.append(0)  # filter: none
        raw.extend(row)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    render()
    out = os.environ.get("ENTRY_OUT") or "/output/entry.png"
    write_png(out)


if __name__ == "__main__":
    main()
