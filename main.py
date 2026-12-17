#!/usr/bin/env python3
"""A proud little robot baker, painted with pure-stdlib primitives.

Draws at 2x and box-downsamples to a 1024x1024 PNG, encoded by hand.
No dependencies, no network, deterministic.
"""
import math
import os
import random
import struct
import zlib

S = 2
N = 1024 * S
buf = bytearray(N * N * 3)


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def span(y, x1, x2, c):
    y = int(round(y * S)); x1 = int(round(x1 * S)); x2 = int(round(x2 * S))
    if y < 0 or y >= N:
        return
    x1 = max(0, x1); x2 = min(N - 1, x2)
    if x2 < x1:
        return
    o = (y * N + x1) * 3
    buf[o:o + (x2 - x1 + 1) * 3] = bytes(c) * (x2 - x1 + 1)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy / S, x, x + w, c)


def ellipse(cx, cy, rx, ry, c):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        y = yy / S
        t = (y - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(pts, c):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def line(x1, y1, x2, y2, w, c):
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy) or 1
    nx, ny = -dy / d * w / 2, dx / d * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], c)
    circle(x1, y1, w / 2, c); circle(x2, y2, w / 2, c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)]:
        circle(cx, cy, r, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = max(12, int(abs(a1 - a0) * max(rx, ry) / 4))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


def blob(cx, cy, rx, ry, wobble, phase, c):
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        k = 1 + sum(w * math.sin(f * a + phase) for f, w in wobble)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    poly(pts, c)
    return pts


# Stroke letters (unit box), only what the captions need.
LETTERS = {
    "T": [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]],
    "A": [[(0, 1), (.5, 0), (1, 1)], [(.24, .66), (.76, .66)]],
    "D": [[(0, 0), (0, 1)], [(0, 0), (.55, 0), (.95, .3), (.95, .7), (.55, 1), (0, 1)]],
    "F": [[(1, 0), (0, 0), (0, 1)], [(0, .5), (.72, .5)]],
    "I": [[(.2, 0), (.8, 0)], [(.5, 0), (.5, 1)], [(.2, 1), (.8, 1)]],
    "R": [[(0, 1), (0, 0), (.62, 0), (.95, .24), (.62, .5), (0, .5)],
          [(.55, .5), (1, 1)]],
    "S": [[(.92, .18), (.55, 0), (.15, .18), (.15, .42), (.85, .6),
           (.85, .84), (.45, 1), (.08, .82)]],
    "Y": [[(0, 0), (.5, .45), (1, 0)], [(.5, .45), (.5, 1)]],
    "Z": [[(0, 0), (1, 0), (0, 1), (1, 1)]],
    "-": [[(.15, .55), (.85, .55)]],
    "!": [[(.5, 0), (.5, .68)]],
}


def text(x, y, s, size, c, w=9):
    cx = x
    for ch in s:
        if ch == " ":
            cx += size * .55; continue
        for stroke in LETTERS[ch]:
            for a, b in zip(stroke, stroke[1:]):
                line(cx + a[0] * size * .72, y + a[1] * size,
                     cx + b[0] * size * .72, y + b[1] * size, w, c)
        if ch == "!":
            circle(cx + size * .36, y + size * .95, w * .62, c)
        cx += size * .92


def write_png(path):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * N * 3; r1 = (2 * y + 1) * N * 3
        for x in range(1024):
            o = x * 6
            for ch in range(3):
                raw.append((buf[r0 + o + ch] + buf[r0 + o + 3 + ch] +
                            buf[r1 + o + ch] + buf[r1 + o + 3 + ch] + 2) // 4)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def scene():
    rng = random.Random(20261220)
    cream = (255, 241, 214); ink = (62, 44, 38)
    # Warm kitchen wall, dawn light from the left.
    for i in range(64):
        rect(0, i * 16, 1024, 16, mix((255, 226, 178), (247, 196, 143), i / 63))
    # Window with morning sky and curtains.
    rrect(58, 62, 300, 330, 26, (146, 96, 66))
    rrect(76, 80, 264, 294, 18, (255, 214, 150))
    circle(150, 160, 46, (255, 244, 190))
    ellipse(210, 344, 118, 52, (244, 178, 116))
    ellipse(140, 362, 52, 34, (238, 164, 104))
    rect(200, 80, 12, 294, (146, 96, 66)); rect(76, 218, 264, 12, (146, 96, 66))
    poly([(58, 62), (150, 62), (118, 300), (58, 360)], (196, 84, 76))
    poly([(358, 62), (282, 62), (306, 300), (358, 360)], (196, 84, 76))
    # Shelf with jars.
    rect(650, 150, 320, 18, (146, 96, 66))
    for x, col, h in [(680, (224, 122, 90), 82), (762, (122, 178, 160), 104),
                      (852, (240, 196, 92), 72), (922, (196, 84, 76), 94)]:
        rrect(x, 150 - h, 56, h, 12, col)
        rect(x + 6, 150 - h - 14, 44, 16, ink)
        ellipse(x + 28, 150 - h / 2, 15, 20, mix(col, cream, .45))
    # Bunting.
    arc(512, -330, 560, 430, .35, math.pi - .35, 5, (146, 96, 66))
    cols = [(196, 84, 76), (240, 196, 92), (122, 178, 160), (224, 122, 90)]
    for i in range(9):
        a = .48 + i * (math.pi - .96) / 8
        x = 512 + 560 * math.cos(a); y = -330 + 430 * math.sin(a)
        poly([(x - 24, y), (x + 24, y), (x, y + 52)], cols[i % 4])
    # Oven, right, still glowing.
    rrect(742, 470, 238, 330, 24, (96, 104, 112))
    rrect(762, 492, 198, 54, 14, (70, 78, 86))
    for x in (800, 862, 924):
        circle(x, 519, 17, (52, 58, 64)); circle(x, 519, 7, (240, 196, 92))
    rrect(766, 572, 190, 176, 18, (255, 138, 66))
    rrect(782, 588, 158, 144, 14, (255, 178, 84))
    ellipse(861, 700, 66, 34, (196, 104, 52))  # the loaf that stayed behind
    rect(766, 560, 190, 12, (52, 58, 64))
    # Counter and floor.
    rect(0, 800, 1024, 224, (176, 116, 76))
    for i in range(7):
        rect(0, 800 + i * 32, 1024, 4, (150, 96, 60))
    rect(0, 772, 1024, 34, (120, 76, 50))
    ellipse(430, 946, 330, 46, (146, 92, 58))  # soft shadow pool

    # Flour sack, tipped over, left.
    poly([(88, 806), (196, 770), (238, 880), (210, 946), (96, 946), (66, 866)],
         (238, 224, 196))
    poly([(88, 806), (196, 770), (214, 812), (104, 844)], (255, 248, 230))
    ellipse(252, 930, 118, 30, (255, 250, 238))
    ellipse(196, 912, 74, 24, (255, 255, 248))
    # Rolling pin and a runaway egg.
    line(96, 716, 268, 752, 34, (222, 176, 118))
    line(70, 710, 104, 718, 16, (146, 96, 66))
    line(258, 750, 292, 758, 16, (146, 96, 66))
    ellipse(848, 908, 30, 38, (255, 252, 244))
    arc(848, 892, 30, 34, math.pi * 1.08, math.pi * 1.55, 5, (226, 214, 196))
    # Wheat label on the flour sack.
    circle(150, 872, 34, (240, 196, 92))
    line(150, 896, 150, 848, 6, (176, 116, 40))
    for dy in (856, 870, 884):
        line(150, dy, 132, dy - 14, 6, (176, 116, 40))
        line(150, dy, 168, dy - 14, 6, (176, 116, 40))

    # --- The robot: tiny, earnest, chest out. ---
    mint = (128, 206, 190); mint_d = (84, 164, 152); steel = (226, 236, 238)
    # Legs and proud feet (one toe pointed, ballet-style).
    line(392, 820, 378, 902, 34, mint_d); line(478, 820, 512, 894, 34, mint_d)
    ellipse(366, 916, 52, 22, ink); ellipse(540, 906, 56, 22, ink)
    # Body: a rounded little oven of a torso with a heart dial.
    blob(435, 700, 148, 158, [(2, .03), (3, .02)], .6, mint)
    blob(435, 716, 112, 118, [(2, .03)], .6, (238, 250, 244))
    circle(435, 668, 40, (255, 250, 238)); circle(435, 668, 40 - 34, (255, 250, 238))
    arc(435, 668, 34, 34, 0, math.pi * 2, 6, mint_d)
    line(435, 668, 458, 646, 8, (196, 84, 76)); circle(435, 668, 8, ink)
    for i, col in enumerate([(196, 84, 76), (240, 196, 92), (122, 178, 160)]):
        circle(392 + i * 43, 742, 13, col)
    # Neck and head dome.
    rect(408, 520, 54, 44, mint_d)
    blob(435, 420, 168, 148, [(2, .025), (4, .015)], 1.2, steel)
    blob(435, 438, 138, 116, [(2, .02)], 1.2, (52, 66, 78))  # face screen
    # Ears / side dials and antenna with a proud star.
    circle(268, 428, 30, mint); circle(602, 428, 30, mint)
    circle(268, 428, 14, (240, 196, 92)); circle(602, 428, 14, (240, 196, 92))
    line(282, 402, 224, 308, 12, mint_d)
    star = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 34 if i % 2 == 0 else 15
        star.append((216 + r * math.cos(a), 288 + r * math.sin(a)))
    poly(star, (255, 205, 72))
    # Chef hat, tilted with confidence.
    for cx, cy, r in [(352, 268, 58), (428, 238, 72), (506, 262, 60), (428, 282, 66)]:
        circle(cx, cy, r, (255, 253, 248))
    poly([(332, 300), (532, 272), (540, 326), (340, 356)], (255, 253, 248))
    poly([(332, 300), (532, 272), (536, 300), (336, 328)], (240, 230, 214))
    # Face: huge hopeful eyes aimed up at the loaf, open grin, blush.
    for cx in (378, 492):
        ellipse(cx, 424, 34, 44, (255, 255, 255))
        ellipse(cx + 10, 410, 19, 26, ink)
        circle(cx + 17, 398, 8, (255, 255, 255)); circle(cx + 2, 424, 5, (255, 255, 255))
    arc(435, 470, 44, 36, .15 * math.pi, .85 * math.pi, 11, (255, 255, 255))
    ellipse(330, 486, 30, 17, (255, 150, 140)); ellipse(540, 486, 30, 17, (255, 150, 140))
    arc(360, 362, 30, 16, math.pi * 1.1, math.pi * 1.85, 9, (255, 255, 255))
    arc(512, 362, 30, 16, math.pi * 1.15, math.pi * 1.9, 9, (255, 255, 255))
    # Baker's neckerchief, knotted with pride.
    poly([(368, 548), (502, 548), (435, 622)], (196, 84, 76))
    circle(435, 556, 17, (168, 62, 56))

    # Arms reaching forward to present the loaf.
    line(312, 648, 392, 760, 40, mint_d)
    line(560, 648, 612, 742, 40, mint_d)
    # Oven mitts.
    blob(402, 772, 46, 40, [(3, .08)], .4, (196, 84, 76))
    blob(624, 754, 46, 40, [(3, .08)], 2.1, (196, 84, 76))
    for cx, cy in [(402, 772), (624, 754)]:
        arc(cx, cy, 30, 24, .2, math.pi - .2, 6, (255, 220, 200))

    # --- The loaf: gloriously lopsided, held high in front. ---
    ellipse(512, 838, 238, 34, (120, 76, 50))  # tray shadow
    ellipse(512, 824, 246, 36, (196, 204, 208))  # tray
    ellipse(512, 816, 246, 36, (226, 234, 238))
    # Asymmetric body: mountain on the left, sad slope on the right.
    loaf = [(292, 812), (284, 756), (300, 706), (340, 656), (398, 622),
            (462, 608), (524, 620), (578, 652), (622, 700), (676, 738),
            (722, 772), (742, 798), (730, 820), (640, 832), (420, 834),
            (320, 828)]
    poly(loaf, (214, 140, 66))
    ellipse(448, 662, 128, 52, (238, 172, 92))  # golden crown
    ellipse(668, 776, 74, 42, (186, 112, 52))  # overbaked droop
    arc(512, 742, 222, 92, .12 * math.pi, .88 * math.pi, 8, (176, 104, 48))
    # Scoring slashes, flour dusting in the cuts.
    for x, y, ln in [(372, 664, 74), (462, 640, 84), (548, 676, 66)]:
        line(x, y, x + ln, y + 26, 17, (255, 240, 210))
        line(x, y, x + ln, y + 26, 7, (255, 252, 240))
    # A brave little flag planted in the summit.
    line(372, 640, 372, 556, 7, ink)
    poly([(372, 556), (438, 570), (372, 590)], (196, 84, 76))
    # Steam curls.
    for x, y in [(300, 600), (646, 612)]:
        pts = [(x + 16 * math.sin(i / 5), y - i * 9) for i in range(11)]
        for a, b in zip(pts, pts[1:]):
            line(a[0], a[1], b[0], b[1], 8, (255, 244, 226))
    # Mitts gripping the tray edges, in front of the loaf.
    for cx, cy in [(282, 800), (748, 800)]:
        blob(cx, cy, 44, 38, [(3, .08)], cx, (196, 84, 76))
        arc(cx, cy - 4, 28, 22, .2, math.pi - .2, 6, (255, 220, 200))

    # Flour dusting: on the robot, in the air, everywhere it should not be.
    for _ in range(90):
        x = rng.gauss(435, 190); y = rng.gauss(560, 240)
        if 40 < x < 990 and 120 < y < 960:
            circle(x, y, rng.uniform(2, 7), (255, 253, 246))
    for cx, cy, r in [(330, 330, 20), (560, 350, 16), (350, 640, 24),
                      (530, 800, 20), (435, 560, 14)]:
        blob(cx, cy, r, r * .62, [(3, .22), (5, .12)], cx, (255, 253, 246))
    # Floury footprints marching away from the sack.
    for x, y, a in [(300, 958, .4), (368, 976, -.3), (620, 962, .3), (692, 980, -.4)]:
        ellipse(x, y, 26, 13, (255, 250, 238))
        for k in range(3):
            circle(x + 24 + k * 4, y - 12 + k * 11, 6, (255, 250, 238))

    # Speech bubble: the whole review, in one word.
    blob(792, 300, 178, 104, [(2, .04)], .8, (255, 253, 248))
    poly([(672, 362), (606, 448), (724, 394)], (255, 253, 248))
    text(656, 272, "TA-DA!", 56, ink, 10)
    # Sparkles of pure pride.
    for x, y, r in [(150, 470, 26), (664, 452, 22), (922, 430, 28), (250, 590, 18)]:
        poly([(x, y - r), (x + r * .28, y - r * .28), (x + r, y),
              (x + r * .28, y + r * .28), (x, y + r), (x - r * .28, y + r * .28),
              (x - r, y), (x - r * .28, y - r * .28)], (255, 205, 72))


def main():
    scene()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out)
    except OSError:
        os.makedirs("output", exist_ok=True)
        out = "output/entry.png"
        size = write_png(out)
    print(f"wrote {out} (1024x1024, {size} bytes)")


if __name__ == "__main__":
    main()

# Entry: a friendly robot baking bread, drawn in pure stdlib Python.
