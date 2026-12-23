#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint: one original programmatic picture.

Stdlib only. Renders at 2x supersampling, box-downsamples to 1024x1024,
writes /output/entry.png (deterministic, no network, no assets).
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
SW = SH = W * SS
buf = bytearray(SW * SH * 3)


def S(v):
    return v * SS


def put(x, y, c):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i + 3] = bytes(c)


def blend(x, y, c, a):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        ia = 1.0 - a
        buf[i] = int(buf[i] * ia + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * ia + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * ia + c[2] * a)


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = S(x0), S(y0), S(x1), S(y1)
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, y0), min(SH, y1)):
        i = (y * SW + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, alpha=1.0):
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    for y in range(max(0, cy - ry), min(SH, cy + ry + 1)):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        if alpha >= 1.0:
            row = bytes(c) * (2 * dx + 1)
            i = (y * SW + cx - dx) * 3
            if 0 <= cx - dx and cx + dx < SW:
                buf[i:i + len(row)] = row
            else:
                for x in range(cx - dx, cx + dx + 1):
                    put(x, y, c)
        else:
            for x in range(cx - dx, cx + dx + 1):
                blend(x, y, c, alpha)


def circle(cx, cy, r, c, alpha=1.0):
    ellipse(cx, cy, r, r, c, alpha)


def polygon(pts, c, alpha=1.0):
    pts = [(int(S(x)), int(S(y))) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, min(ys)), min(SH, max(ys) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(int(x1 + (y - y1) * (x2 - x1) / (y2 - y1)))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            a, b = nodes[i], nodes[i + 1]
            if alpha >= 1.0:
                a2, b2 = max(0, a), min(SW - 1, b)
                if b2 >= a2:
                    row = bytes(c) * (b2 - a2 + 1)
                    j = (y * SW + a2) * 3
                    buf[j:j + len(row)] = row
            else:
                for x in range(a, b + 1):
                    blend(x, y, c, alpha)


def line(x1, y1, x2, y2, w, c, alpha=1.0):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(int(x1 + (x2 - x1) * t), int(y1 + (y2 - y1) * t), w // 2, c, alpha)


def curve(pts, w, c, alpha=1.0):
    # quadratic-ish smoothing through points via Chaikin, then thick line
    for _ in range(3):
        out = [pts[0]]
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            out.append((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25))
            out.append((a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))
        out.append(pts[-1])
        pts = out
    for i in range(len(pts) - 1):
        line(int(pts[i][0]), int(pts[i][1]), int(pts[i + 1][0]),
             int(pts[i + 1][1]), w, c, alpha)


def rot_ellipse_pts(cx, cy, rx, ry, deg, n=40):
    a = math.radians(deg)
    return [(cx + rx * math.cos(t) * math.cos(a) - ry * math.sin(t) * math.sin(a),
             cy + rx * math.cos(t) * math.sin(a) + ry * math.sin(t) * math.cos(a))
            for t in [2 * math.pi * i / n for i in range(n)]]


# palette
INK = (74, 44, 32)
CREAM = (255, 243, 222)
FUR = (232, 145, 72)
FUR_D = (198, 108, 48)
FUR_L = (250, 205, 150)
TEAL = (38, 128, 124)
TEAL_D = (27, 96, 94)
WOOD = (146, 92, 56)
WOOD_D = (110, 66, 40)
STEEL = (196, 208, 216)
STEEL_D = (140, 156, 168)
COFFEE = (110, 62, 34)
MILK = (255, 250, 238)


def background():
    for y in range(H):
        t = y / H
        c = (int(252 - 34 * t), int(226 - 52 * t), int(188 - 58 * t))
        rect(0, y, W, y + 1, c)
    # arched window, left
    polygon([(52, 470), (52, 210), (92, 128), (168, 92), (244, 128),
             (284, 210), (284, 470)], (255, 214, 150))
    polygon([(66, 458), (66, 216), (100, 142), (168, 108), (236, 142),
             (270, 216), (270, 458)], (255, 236, 196))
    line(168, 112, 168, 458, 10, (214, 158, 104))
    line(66, 300, 270, 300, 10, (214, 158, 104))
    circle(122, 196, 34, (255, 198, 96))          # morning sun
    ellipse(214, 238, 42, 16, (255, 250, 236))    # cloud
    ellipse(108, 392, 46, 15, (255, 250, 236))
    # back shelf with jars and cups, right
    rect(600, 196, 972, 212, WOOD)
    rect(600, 330, 972, 346, WOOD)
    for i, (x, c) in enumerate([(640, (214, 96, 76)), (712, (96, 150, 140)),
                                (784, (238, 184, 92)), (856, (150, 110, 170))]):
        rect(x, 128, x + 52, 196, c)
        rect(x - 4, 116, x + 56, 132, WOOD_D)
        ellipse(x + 26, 162, 13, 18, CREAM)
    for i, x in enumerate([632, 716, 800, 884]):
        polygon([(x, 292), (x + 56, 292), (x + 48, 330), (x + 8, 330)],
                [(250, 240, 224), (214, 96, 76), (96, 150, 140), (238, 184, 92)][i])
        curve([(x + 56, 300), (x + 74, 306), (x + 56, 322)], 7,
              [(250, 240, 224), (214, 96, 76), (96, 150, 140), (238, 184, 92)][i])
    # hanging lamps
    for x in (392, 640, 888):
        line(x, 0, x, 84, 6, INK)
        circle(x, 128, 66, (255, 196, 92), 0.20)
        polygon([(x - 52, 128), (x + 52, 128), (x + 24, 78), (x - 24, 78)], TEAL_D)
        circle(x, 134, 17, (255, 220, 140))
    # bunting
    curve([(300, 56), (520, 108), (760, 62), (1000, 104)], 5, (180, 120, 84))
    cols = [(214, 96, 76), (238, 184, 92), (96, 150, 140), (250, 240, 224)]
    for i in range(9):
        x = 330 + i * 78
        y = 66 + int(26 * math.sin(i * 0.9))
        polygon([(x, y), (x + 44, y + 4), (x + 22, y + 46)], cols[i % 4])


def counter():
    rect(0, 756, W, 800, WOOD)
    rect(0, 756, W, 770, (176, 118, 74))
    rect(0, 800, W, H, WOOD_D)
    for x in range(48, W, 96):
        rect(x, 816, x + 10, 1006, (92, 54, 34))
    ellipse(420, 782, 330, 26, (60, 34, 22), 0.25)   # soft shadow under shiba
    ellipse(756, 790, 210, 24, (60, 34, 22), 0.25)   # under cup


def shiba():
    # tail curl behind, right of body
    circle(612, 668, 62, INK)
    circle(612, 668, 54, FUR)
    circle(612, 668, 30, CREAM)
    curve([(576, 706), (612, 640), (648, 700)], 12, FUR_D)
    # torso (shirt) + apron
    polygon([(252, 782), (268, 586), (330, 512), (486, 512), (548, 586),
             (564, 782)], INK)
    polygon([(264, 782), (280, 592), (338, 524), (478, 524), (536, 592),
             (552, 782)], (250, 240, 224))
    polygon([(312, 782), (322, 606), (494, 606), (504, 782)], TEAL)
    polygon([(340, 606), (368, 528), (400, 528), (388, 606)], TEAL)   # straps
    polygon([(428, 606), (416, 528), (448, 528), (476, 606)], TEAL)
    line(322, 606, 494, 606, 8, TEAL_D)
    rect(368, 688, 448, 762, TEAL_D)                                   # pocket
    rect(368, 688, 448, 700, (22, 78, 76))
    # paw print on pocket
    ellipse(408, 736, 17, 13, CREAM)
    for dx, dy in [(-24, -14), (-8, -22), (8, -22), (24, -14)]:
        ellipse(408 + dx, 736 + dy, 7, 9, CREAM)
    # towel over left shoulder
    polygon([(272, 560), (322, 540), (330, 660), (284, 676)], (214, 96, 76))
    for yy in (576, 606, 636):
        line(282, yy, 326, yy - 8, 7, CREAM)
    # left arm resting toward counter, paw down
    curve([(292, 600), (238, 676), (226, 748)], 58, INK)
    curve([(292, 600), (238, 676), (226, 748)], 46, FUR)
    ellipse(226, 756, 40, 26, INK)
    ellipse(226, 754, 34, 21, FUR_L)
    for dx in (-18, 0, 18):
        line(226 + dx, 740, 226 + dx, 762, 5, FUR_D)
    # ears
    for pts in [[(232, 300), (252, 118), (368, 196)],
                [(584, 300), (564, 118), (448, 196)]]:
        polygon(pts, INK)
    for pts in [[(248, 288), (264, 146), (352, 204)],
                [(568, 288), (552, 146), (464, 204)]]:
        polygon(pts, FUR)
    for pts in [[(268, 264), (278, 182), (330, 216)],
                [(548, 264), (538, 182), (486, 216)]]:
        polygon(pts, (244, 170, 150))
    # head
    ellipse(408, 372, 196, 178, INK)
    ellipse(408, 372, 186, 168, FUR)
    # cream cheeks / muzzle (shiba urajiro)
    ellipse(408, 452, 138, 96, CREAM)
    ellipse(300, 420, 66, 74, CREAM)
    ellipse(516, 420, 66, 74, CREAM)
    ellipse(408, 330, 150, 96, FUR)          # re-cover forehead centre
    # brow spots
    ellipse(322, 306, 26, 15, CREAM)
    ellipse(494, 306, 26, 15, CREAM)
    # focused eyes, glancing down-right at the cup
    for cx in (322, 494):
        ellipse(cx, 352, 30, 34, (255, 255, 255))
        circle(cx + 9, 362, 17, INK)
        circle(cx + 15, 355, 6, (255, 255, 255))
    line(290, 318, 350, 330, 10, INK)        # determined brows
    line(526, 318, 466, 330, 10, INK)
    # nose + tiny concentrated mouth, tongue tip of effort
    ellipse(442, 442, 30, 21, INK)
    ellipse(432, 434, 10, 6, (150, 120, 110))
    curve([(442, 462), (442, 482), (424, 492)], 7, INK)
    curve([(442, 462), (442, 482), (462, 490)], 7, INK)
    ellipse(470, 502, 15, 20, (244, 140, 150))
    line(470, 488, 470, 514, 4, (214, 104, 120))
    # blush + sweat drop of concentration
    ellipse(282, 448, 30, 16, (244, 150, 130), 0.55)
    ellipse(540, 448, 30, 16, (244, 150, 130), 0.55)
    polygon([(596, 252), (618, 300), (574, 300)], (120, 196, 232))
    circle(596, 302, 22, (120, 196, 232))
    circle(588, 296, 6, (220, 244, 255))
    # barista cap band between ears
    curve([(300, 238), (408, 196), (516, 238)], 34, TEAL)
    curve([(300, 238), (408, 196), (516, 238)], 10, TEAL_D)
    circle(408, 206, 15, CREAM)
    ellipse(408, 210, 7, 5, TEAL_D)


def cup_and_pour():
    # saucer
    ellipse(756, 800, 196, 34, INK)
    ellipse(756, 796, 188, 30, (250, 240, 224))
    ellipse(756, 794, 128, 19, (226, 208, 182))
    # cup body (big, foreground right)
    polygon([(588, 664), (924, 664), (892, 792), (620, 792)], INK)
    polygon([(598, 672), (914, 672), (884, 784), (628, 784)], (214, 96, 76))
    polygon([(598, 672), (914, 672), (906, 716), (606, 716)], (228, 118, 94))
    # handle
    curve([(914, 692), (978, 700), (978, 756), (892, 770)], 30, INK)
    curve([(914, 692), (972, 702), (970, 750), (894, 762)], 19, (214, 96, 76))
    # paw-print motif on cup
    ellipse(756, 748, 24, 18, CREAM)
    for dx, dy in [(-34, -20), (-12, -30), (12, -30), (34, -20)]:
        ellipse(756 + dx, 748 + dy, 10, 13, CREAM)
    # coffee surface + rosetta latte art
    ellipse(756, 668, 168, 40, INK)
    ellipse(756, 666, 160, 36, COFFEE)
    ellipse(756, 664, 146, 30, (134, 80, 44))
    # rosetta: stem + leaves + heart, cream on coffee
    line(668, 666, 812, 666, 7, MILK)
    for i in range(5):
        x = 692 + i * 24
        s = 21 - i * 2
        polygon(rot_ellipse_pts(x, 666 - s // 2 - 2, s, 7, -38), MILK)
        polygon(rot_ellipse_pts(x, 666 + s // 2 + 2, s, 7, 38), MILK)
    circle(828, 658, 15, MILK)
    circle(852, 658, 15, MILK)
    polygon([(814, 664), (866, 664), (840, 692)], MILK)
    # steam curls
    for x, ph in [(700, 0), (800, 2), (884, 4)]:
        pts = [(x + int(16 * math.sin(ph + i * 0.9)), 620 - i * 26)
               for i in range(5)]
        curve(pts, 11, (255, 252, 246), 0.9)
    # milk stream from pitcher spout to coffee (drawn before pitcher)
    polygon([(742, 512), (758, 512), (752, 652), (746, 652)], MILK)
    ellipse(749, 654, 22, 7, MILK)
    ellipse(749, 654, 34, 9, MILK, 0.45)
    # right arm reaching to pitcher
    curve([(520, 596), (596, 548), (652, 520)], 56, INK)
    curve([(520, 596), (596, 548), (652, 520)], 44, FUR)
    # steel pitcher, tilted, spout low-right toward stream
    body = [(618, 452), (736, 492), (756, 514), (716, 600), (640, 588),
            (606, 512)]
    polygon([(x - 5, y + 5) for x, y in body], INK)
    polygon(body, STEEL)
    polygon([(618, 452), (736, 492), (744, 508), (622, 486)], STEEL_D)
    polygon([(640, 588), (716, 600), (706, 560), (648, 550)], (170, 186, 198))
    ellipse(676, 474, 46, 13, MILK)                     # milk surface in jug
    curve([(618, 470), (572, 492), (580, 548), (632, 566)], 22, INK)   # handle
    curve([(618, 470), (580, 494), (586, 540), (630, 556)], 12, STEEL_D)
    polygon([(728, 488), (766, 514), (750, 526), (720, 512)], STEEL_D)  # spout
    # paw gripping handle
    ellipse(612, 516, 34, 30, INK)
    ellipse(612, 514, 28, 24, FUR_L)
    for dx in (-14, 2, 18):
        line(612 + dx, 496, 612 + dx, 524, 5, FUR_D)


def foreground():
    # scattered coffee beans on counter
    for x, y, a in [(120, 820, 24), (176, 852, -30), (540, 836, 40),
                    (952, 846, 18), (896, 886, -42), (88, 892, 55)]:
        polygon(rot_ellipse_pts(x, y, 20, 13, a), (92, 54, 34))
        line(x - 12, y, x + 12, y, 4, (60, 34, 22))
    # small plant, far left
    polygon([(36, 756), (116, 756), (104, 700), (48, 700)], (214, 96, 76))
    for dx, dy in [(-26, -46), (0, -66), (26, -46), (-12, -34), (14, -36)]:
        polygon(rot_ellipse_pts(76 + dx, 700 + dy, 12, 30, dx), (84, 156, 96))
    # croissant on a plate, near left paw
    ellipse(150, 762, 86, 18, (250, 240, 224))
    for i, dx in enumerate([-48, -24, 0, 24, 48]):
        circle(150 + dx, 742 - (14 if abs(dx) < 30 else 0), 24 - abs(dx) // 4,
               (222, 158, 84))
    for dx in (-30, 0, 30):
        curve([(150 + dx, 716), (156 + dx, 736), (150 + dx, 752)], 5, (178, 112, 56))


def main():
    background()
    counter()
    shiba()
    cup_and_pour()
    foreground()
    # box downsample 2x -> 1024
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs("/output", exist_ok=True)
    for name in os.listdir("/output"):
        p = os.path.join("/output", name)
        if os.path.isfile(p):
            os.remove(p)
    with open("/output/entry.png", "wb") as f:
        f.write(png)


if __name__ == "__main__":
    main()
