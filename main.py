#!/usr/bin/env python3
"""Sofa Fluff Denial -- an original editorial-cartoon PNG drawn from scratch.

Python 3 standard library only. A tiny scanline rasterizer (ellipses,
polygons, thick lines, clouds) paints a proud golden retriever sitting
amid exploded sofa-cushion fluff, pretending nothing happened, and a
hand-written PNG encoder (zlib + struct) writes the 1024x1024 result
to /output/entry.png (override with the OUTPUT_PATH environment
variable for local testing). Fully deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
INK = (74, 42, 20)          # warm brown cartoon outline
WALL_TOP = (250, 226, 178)
WALL_BOT = (238, 192, 132)
FLOOR = (150, 92, 52)
FLOOR_D = (122, 70, 38)
RUG = (176, 72, 54)
RUG_D = (140, 52, 42)
CREAM = (255, 243, 214)
SOFA = (43, 122, 112)
SOFA_L = (66, 150, 138)
SOFA_D = (27, 84, 78)
SOFA_INK = (18, 56, 52)
HOLE = (24, 38, 40)
FLUFF = (255, 252, 244)
FLUFF_SH = (226, 216, 196)
FLUFF_LINE = (196, 184, 160)
GOLD = (233, 168, 62)
GOLD_L = (247, 196, 102)
GOLD_D = (198, 122, 36)
GOLD_DD = (164, 92, 26)
MUZZLE = (255, 231, 184)
NOSE = (52, 34, 30)
WHITE = (255, 255, 255)
PINK = (244, 150, 130)
RED = (196, 52, 48)
GOLD_TAG = (250, 204, 72)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        row = y * self.w * 3
        self.px[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, color)

    def ellipse_ring(self, cx, cy, rx, ry, thick, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            irx, iry = rx - thick, ry - thick
            ti = (y - cy) / iry if iry > 0 else 2
            if abs(ti) <= 1:
                idx = irx * math.sqrt(1 - ti * ti)
                self.span(y, cx - dx, cx - idx, color)
                self.span(y, cx + idx, cx + dx, color)
            else:
                self.span(y, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], color)

    def line(self, x1, y1, x2, y2, thick, color):
        dist = max(abs(x2 - x1), abs(y2 - y1), 1)
        steps = int(dist * 2) + 1
        r = thick / 2
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)

    def polyline(self, pts, thick, color, close=False):
        seq = list(pts) + ([pts[0]] if close else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a[0], a[1], b[0], b[1], thick, color)

    def curve(self, pts, thick, color):
        """Quadratic-bezier-ish smooth curve through control points (Catmull-Rom)."""
        if len(pts) < 3:
            self.polyline(pts, thick, color)
            return
        ext = [pts[0]] + list(pts) + [pts[-1]]
        smooth = []
        for i in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[i:i + 4]
            for j in range(16):
                t = j / 16
                t2, t3 = t * t, t * t * t
                smooth.append((
                    0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                    0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)))
        smooth.append(pts[-1])
        self.polyline(smooth, thick, color)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def outlined_rounded_rect(self, x0, y0, x1, y1, r, fill, ink, thick=7):
        self.rounded_rect(x0, y0, x1, y1, r, ink)
        self.rounded_rect(x0 + thick, y0 + thick, x1 - thick, y1 - thick,
                          max(4, r - thick), fill)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, ink, thick=7):
        self.ellipse(cx, cy, rx, ry, ink)
        self.ellipse(cx, cy, rx - thick, ry - thick, fill)

    def rot_ellipse_pts(self, cx, cy, rx, ry, deg, n=44):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        return [(cx + rx * math.cos(t) * ca - ry * math.sin(t) * sa,
                 cy + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
                for t in (2 * math.pi * i / n for i in range(n))]

    def outlined_rot_ellipse(self, cx, cy, rx, ry, deg, fill, ink, thick=7):
        self.poly(self.rot_ellipse_pts(cx, cy, rx, ry, deg), ink)
        self.poly(self.rot_ellipse_pts(cx, cy, rx - thick, ry - thick, deg), fill)


def cloud(c, cx, cy, s, shadow=True):
    """One puffy lump of cushion fluff: overlapping cream circles."""
    blobs = [(-52, 10, 34), (-26, -14, 40), (8, -22, 44), (40, -8, 38),
             (58, 14, 30), (18, 16, 40), (-18, 18, 38)]
    if shadow:
        for dx, dy, r in blobs:
            c.circle(cx + dx * s, cy + dy * s + 7 * s, r * s, FLUFF_SH)
    for dx, dy, r in blobs:
        c.circle(cx + dx * s, cy + dy * s, r * s, FLUFF)
    # soft inner curls so it reads as stuffing, not snow
    c.curve([(cx - 34 * s, cy + 2 * s), (cx - 14 * s, cy - 12 * s),
             (cx + 6 * s, cy + 0 * s)], max(3, 5 * s), FLUFF_LINE)
    c.curve([(cx + 16 * s, cy + 14 * s), (cx + 34 * s, cy + 4 * s),
             (cx + 48 * s, cy + 14 * s)], max(3, 5 * s), FLUFF_LINE)


def fluff_bit(c, cx, cy, s, deg):
    """A single drifting tuft/feather of stuffing in the air."""
    c.poly(c.rot_ellipse_pts(cx, cy + 3, 30 * s, 13 * s, deg), FLUFF_SH)
    c.poly(c.rot_ellipse_pts(cx, cy, 30 * s, 13 * s, deg), FLUFF)
    c.circle(cx - 8 * s, cy - 8 * s, 13 * s, FLUFF)
    c.circle(cx + 12 * s, cy - 6 * s, 11 * s, FLUFF)
    a = math.radians(deg)
    c.line(cx - 22 * s * math.cos(a), cy - 22 * s * math.sin(a),
           cx + 22 * s * math.cos(a), cy + 22 * s * math.sin(a),
           max(2, 3 * s), FLUFF_LINE)


# ------------------------------------------------------------- tiny font
# 5x7 bitmaps, only the glyphs the caption needs.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


def draw_text(c, text, cx, cy, scale, color):
    w = len(text) * 6 * scale - scale
    x = cx - w / 2
    y = cy - 7 * scale / 2
    for ch in text:
        glyph = FONT[ch]
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "#":
                    c.rect(x + col * scale, y + row * scale,
                           x + (col + 1) * scale - 1, y + (row + 1) * scale - 1,
                           color)
        x += 6 * scale


# ------------------------------------------------------------------ scene
def draw():
    c = Canvas(W, H)

    # wall: warm vertical gradient + skirting board
    for y in range(0, 700):
        t = y / 700
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.span(y, 0, W - 1, col)
    c.rect(0, 688, W - 1, 706, (214, 164, 108))

    # floor: planks
    c.rect(0, 706, W - 1, H - 1, FLOOR)
    for i, y in enumerate(range(706, H, 52)):
        c.rect(0, y, W - 1, y + 4, FLOOR_D)
        off = (i % 3) * 300
        for x in range(off, W, 340):
            c.rect(x, y, x + 4, y + 52, FLOOR_D)

    # crooked picture frame on the wall (the blast radius, decor edition)
    frame = [(742, 92), (946, 66), (966, 238), (762, 264)]
    c.poly(frame, INK)
    inner = [(762, 110), (930, 88), (946, 222), (780, 244)]
    c.poly(inner, (168, 206, 214))
    c.circle(858, 140, 26, (250, 214, 96))                    # painted sun
    c.poly([(780, 244), (848, 168), (900, 244)], (96, 150, 96))
    c.poly([(848, 244), (908, 184), (946, 222), (946, 244)], (74, 128, 82))

    # window, left, with a curtain knocked askew
    c.outlined_rounded_rect(64, 78, 300, 356, 14, (186, 220, 228), INK, 8)
    c.rect(176, 86, 188, 348, INK)
    c.rect(72, 208, 292, 220, INK)
    c.circle(128, 140, 30, (252, 224, 130))
    c.poly([(64, 78), (150, 78), (128, 300), (64, 356)], (206, 96, 84))
    c.poly([(300, 78), (238, 78), (262, 250), (300, 300)], (206, 96, 84))
    c.line(52, 66, 314, 58, 10, INK)

    # rug
    c.ellipse(512, 872, 452, 128, RUG_D)
    c.ellipse(512, 866, 446, 122, RUG)
    c.ellipse_ring(512, 866, 398, 102, 10, (222, 158, 104))
    c.ellipse_ring(512, 866, 330, 80, 7, (222, 158, 104))

    # ------------------------------------------------------------- sofa
    # backrest
    c.outlined_rounded_rect(96, 330, 928, 640, 56, SOFA, SOFA_INK, 8)
    # back cushions: left one merely dented...
    c.outlined_rounded_rect(150, 362, 492, 586, 40, SOFA_L, SOFA_INK, 6)
    # ...right one: the crime scene. Torn open, dark hole, jagged flap.
    c.outlined_rounded_rect(528, 362, 874, 586, 40, SOFA_L, SOFA_INK, 6)
    hole = [(648, 414), (716, 380), (790, 396), (846, 382), (868, 446),
            (838, 512), (856, 556), (774, 578), (712, 542), (646, 564),
            (620, 498), (640, 456)]
    c.poly(hole, HOLE)
    c.polyline(hole, 7, SOFA_INK, close=True)
    flap = [(712, 542), (774, 578), (752, 646), (676, 626), (666, 568)]
    c.poly(flap, SOFA)
    c.polyline(flap, 6, SOFA_INK, close=True)
    # a second jagged tear on the left cushion, fully in view beside the ear
    tear = [(176, 452), (216, 424), (252, 448), (286, 430), (296, 478),
            (262, 504), (282, 540), (224, 552), (192, 522), (168, 492)]
    c.poly(tear, HOLE)
    c.polyline(tear, 6, SOFA_INK, close=True)
    # seat base + cushions
    c.outlined_rounded_rect(120, 566, 904, 716, 36, SOFA, SOFA_INK, 8)
    c.outlined_rounded_rect(168, 578, 486, 668, 28, SOFA_L, SOFA_INK, 6)
    c.outlined_rounded_rect(512, 578, 856, 668, 28, SOFA_D, SOFA_INK, 6)
    # arms
    c.outlined_rounded_rect(72, 452, 212, 736, 52, SOFA, SOFA_INK, 8)
    c.outlined_rounded_rect(812, 452, 952, 736, 52, SOFA, SOFA_INK, 8)
    c.ellipse_ring(142, 500, 52, 34, 7, SOFA_INK)
    c.ellipse_ring(882, 500, 52, 34, 7, SOFA_INK)
    # little wooden feet
    c.rect(150, 728, 186, 762, INK)
    c.rect(838, 728, 874, 762, INK)

    # fluff bursting out of the torn cushions (dark holes left peeking out)
    cloud(c, 726, 486, 1.12)
    cloud(c, 812, 540, 0.92)
    cloud(c, 756, 362, 0.82)
    cloud(c, 206, 532, 0.68)
    # fluff spilling over the seat and arms
    cloud(c, 262, 618, 0.95)
    cloud(c, 884, 640, 0.9)
    cloud(c, 138, 560, 0.8)

    # ------------------------------------------------------------- dog
    # soft shadow under the hero
    c.ellipse(512, 918, 300, 44, (120, 44, 36))

    # tail, sweeping out to the right with feathery fringe
    tail = [(640, 842), (756, 806), (846, 826), (884, 884), (820, 922),
            (716, 912), (648, 884)]
    c.poly(tail, INK)
    tail_in = [(648, 848), (752, 818), (834, 836), (862, 880), (812, 906),
               (722, 898), (658, 878)]
    c.poly(tail_in, GOLD_L)
    for x1, y1, x2, y2 in ((700, 852, 742, 884), (762, 842, 800, 878),
                           (812, 852, 842, 884)):
        c.curve([(x1, y1), ((x1 + x2) / 2 + 8, (y1 + y2) / 2), (x2, y2)],
                6, GOLD_D)

    # haunches: wide proud sitting base
    c.outlined_ellipse(512, 800, 238, 138, GOLD, INK, 8)
    # chest / torso rising tall (chest OUT, obviously innocent)
    torso = [(398, 842), (404, 640), (440, 520), (512, 492), (584, 520),
             (620, 640), (626, 842), (560, 878), (464, 878)]
    c.poly(torso, INK)
    torso_in = [(410, 836), (416, 646), (450, 534), (512, 508), (574, 534),
                (608, 646), (614, 836), (556, 866), (468, 866)]
    c.poly(torso_in, GOLD)
    # cream chest blaze
    blaze = [(470, 560), (512, 540), (554, 560), (566, 700), (540, 836),
             (512, 856), (484, 836), (458, 700)]
    c.poly(blaze, MUZZLE)
    for yy in (640, 706, 772):
        c.curve([(486, yy), (512, yy + 18), (538, yy)], 6, (238, 206, 150))

    # hind paws splayed either side, toes up
    for cx, flip in ((300, -1), (724, 1)):
        c.outlined_rot_ellipse(cx, 892, 92, 46, flip * -14, GOLD_L, INK, 7)
        for k in (-1, 0, 1):
            c.line(cx + flip * 58, 872 + k * 20, cx + flip * 82, 866 + k * 20,
                   6, INK)

    # front legs: straight, formal, paws neatly together
    for cx in (452, 572):
        c.outlined_rounded_rect(cx - 40, 676, cx + 40, 896, 34, GOLD, INK, 7)
        c.outlined_ellipse(cx, 902, 56, 30, GOLD_L, INK, 7)
        for k in (-16, 16):
            c.line(cx + k, 884, cx + k, 906, 6, INK)

    # ears first (behind head): long, floppy, darker gold
    c.outlined_rot_ellipse(356, 428, 66, 148, 18, GOLD_D, INK, 8)
    c.outlined_rot_ellipse(668, 428, 66, 148, -18, GOLD_D, INK, 8)
    c.curve([(348, 356), (330, 452), (352, 540)], 7, GOLD_DD)
    c.curve([(676, 356), (694, 452), (672, 540)], 7, GOLD_DD)

    # head, held high
    c.outlined_ellipse(512, 404, 168, 152, GOLD_L, INK, 8)
    # forehead tuft
    c.poly([(472, 272), (496, 226), (518, 264), (544, 222), (556, 272),
            (512, 252)], GOLD)
    c.polyline([(472, 272), (496, 226), (518, 264), (544, 222), (556, 272)],
               6, INK)

    # muzzle
    c.outlined_ellipse(512, 478, 96, 72, MUZZLE, INK, 7)
    # nose
    c.outlined_ellipse(512, 442, 40, 28, NOSE, INK, 5)
    c.ellipse(498, 432, 13, 8, (140, 112, 104))
    # smug little smile, one corner lifted higher (the tell)
    c.curve([(512, 470), (512, 492), (488, 506), (458, 498)], 8, INK)
    c.curve([(512, 492), (540, 508), (572, 492), (584, 472)], 8, INK)
    # tongue tip peeking, unbothered
    c.outlined_rot_ellipse(548, 522, 26, 16, 24, PINK, INK, 5)

    # eyes: huge, wide, looking up and away -- anywhere but at the sofa
    for cx in (440, 584):
        c.outlined_ellipse(cx, 386, 40, 46, WHITE, INK, 7)
        c.circle(cx - 14, 368, 19, NOSE)          # pupil up-left, away
        c.circle(cx - 20, 360, 7, WHITE)
        c.circle(cx - 6, 380, 4, WHITE)
    # raised innocent brows
    c.curve([(402, 322), (440, 302), (478, 318)], 10, GOLD_DD)
    c.curve([(546, 318), (584, 302), (622, 322)], 10, GOLD_DD)
    # blush
    c.ellipse(392, 468, 30, 17, PINK)
    c.ellipse(632, 468, 30, 17, PINK)

    # collar + tag (a respectable citizen)
    c.poly([(424, 540), (600, 540), (612, 584), (412, 584)], RED)
    c.polyline([(424, 540), (600, 540), (612, 584), (412, 584)], 6, INK,
               close=True)
    c.circle(512, 604, 27, INK)
    c.circle(512, 604, 21, GOLD_TAG)
    c.circle(512, 604, 7, (214, 164, 40))

    # ------------------------------------------------- the evidence, everywhere
    # a wig of fluff on his head
    cloud(c, 512, 238, 0.92)
    cloud(c, 420, 272, 0.55)
    # fluff on one ear, one paw, and his nose-side cheek
    cloud(c, 330, 520, 0.52)
    cloud(c, 452, 886, 0.55)
    cloud(c, 648, 486, 0.42)
    # great piles on the rug, left and right of the hero
    cloud(c, 196, 826, 1.35)
    cloud(c, 330, 902, 1.05)
    cloud(c, 836, 820, 1.3)
    cloud(c, 700, 918, 0.95)
    cloud(c, 120, 712, 0.85)
    cloud(c, 916, 714, 0.85)
    # drifting tufts still settling from the explosion
    for cx, cy, s, deg in ((180, 250, 1.0, -24), (330, 150, 0.8, 18),
                           (700, 150, 0.9, -14), (884, 330, 0.85, 26),
                           (120, 452, 0.75, 12), (640, 262, 0.65, -30),
                           (250, 420, 0.6, 34), (790, 612, 0.7, -18),
                           (206, 640, 0.65, 8), (512, 118, 0.7, -10)):
        fluff_bit(c, cx, cy, s, deg)

    # caption bar: the official statement
    c.rounded_rect(72, 946, 952, 1010, 26, INK)
    c.rounded_rect(80, 953, 944, 1003, 20, (58, 36, 24))
    draw_text(c, "I HAVE NEVER SEEN THIS SOFA BEFORE.", 512, 978, 4, CREAM)

    return c


# ------------------------------------------------------------------- PNG
def write_png(canvas, path):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                      8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    path = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    size = write_png(draw(), path)
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
