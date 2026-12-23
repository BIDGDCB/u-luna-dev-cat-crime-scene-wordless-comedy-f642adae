"""Cat crime scene: wordless comedy, no caption, no lettering anywhere.

Revision: the gag now has three extra tells on the suspect himself --
a soil smudge on his cheek, a muddy pawprint stamped on his cream
belly, and one bead of sweat -- plus cracks in the fallen pot and a
rug anchoring the scene, so the denial reads instantly without words.

Pure standard library. Draws at 2x, box-downsamples, and writes a
1024x1024 PNG to /output/entry.png (falling back to ./output locally).
"""

import math
import os
import struct
import zlib

S = 2  # supersampling factor
W = H = 1024 * S
buf = bytearray(W * H * 3)


# ---------------------------------------------------------------- raster
def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i:i + 3] = bytes(c)
        else:
            buf[i] = int(buf[i] * (1 - a) + c[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c, a=1.0):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    if a >= 1.0:
        row = bytes(c) * max(0, x1 - x0)
        for y in range(max(0, y0), min(H, y1)):
            i = (y * W + x0) * 3
            buf[i:i + len(row)] = row
    else:
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                blend(x, y, c, a)


def vgrad(y0, y1, top, bot):
    for yy in range(int(y0 * S), int(y1 * S)):
        t = (yy / S - y0) / max(1.0, y1 - y0)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        row = bytes(c) * W
        i = yy * W * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, a=1.0):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (yy / S - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = int((cx - dx) * S), int((cx + dx) * S)
        if a >= 1.0:
            row = bytes(c) * max(0, x1 - x0)
            i = (yy * W + x0) * 3
            buf[i:i + len(row)] = row
        else:
            for x in range(x0, x1):
                blend(x, yy, c, a)


def poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) / (y1 - y0) * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            x0, x1 = int(xs[i] * S), int(xs[i + 1] * S)
            if a >= 1.0:
                row = bytes(c) * max(0, x1 - x0)
                j = (yy * W + x0) * 3
                buf[j:j + len(row)] = row
            else:
                for x in range(x0, x1):
                    blend(x, yy, c, a)


def line(x0, y0, x1, y1, w, c, a=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * S))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, w / 2, c, a)


def arc(cx, cy, rx, ry, a0, a1, w, c, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c, alpha)
        prev = p


def pawprint(cx, cy, scale, c, a=1.0):
    ellipse(cx, cy + 12 * scale, 17 * scale, 13 * scale, c, a)
    for dx, dy in ((-24, -6), (-8, -16), (8, -16), (24, -6)):
        ellipse(cx + dx * scale, cy + dy * scale, 7.5 * scale, 10 * scale, c, a)


# ---------------------------------------------------------------- palette
CREAM = (255, 243, 222)
GREY = (125, 138, 160)
GREY_D = (94, 106, 128)
GREY_L = (162, 174, 194)
PINK = (244, 150, 150)
DARK = (40, 38, 44)
SOIL = (74, 50, 34)
SOIL_L = (110, 78, 52)
TERRA = (192, 98, 62)
TERRA_D = (158, 76, 46)
LEAF = (72, 148, 92)
LEAF_D = (52, 118, 72)


def leaf(cx, cy, length, width, ang, c):
    pts = []
    for i in range(13):
        t = i / 12
        w = width * math.sin(math.pi * t)
        pts.append((cx + length * t * math.cos(ang) - w * math.sin(ang),
                    cy + length * t * math.sin(ang) + w * math.cos(ang)))
    for i in range(12, -1, -1):
        t = i / 12
        w = width * math.sin(math.pi * t)
        pts.append((cx + length * t * math.cos(ang) + w * math.sin(ang),
                    cy + length * t * math.sin(ang) - w * math.cos(ang)))
    poly(pts, c)
    line(cx, cy, cx + length * 0.92 * math.cos(ang),
         cy + length * 0.92 * math.sin(ang), 4, LEAF_D, 0.7)


def marker(cx, cy):
    """A blank yellow evidence marker (no numbers: wordless)."""
    poly([(cx - 34, cy), (cx, cy - 52), (cx + 34, cy)], (250, 200, 60))
    poly([(cx, cy - 52), (cx + 34, cy), (cx + 12, cy)], (232, 172, 40))
    ellipse(cx, cy + 4, 38, 8, (30, 30, 30), 0.25)


def sweat_drop(cx, cy):
    """One bead of sweat: the suspect is holding it together, barely."""
    poly([(cx, cy - 34), (cx - 17, cy + 12), (cx + 17, cy + 12)],
         (150, 205, 240), 0.95)
    ellipse(cx, cy + 12, 17, 15, (150, 205, 240), 0.95)
    ellipse(cx - 6, cy + 6, 5, 8, (235, 248, 255), 0.9)


# ---------------------------------------------------------------- scene
def draw_room():
    vgrad(0, 690, (23, 73, 79), (31, 106, 106))          # moody teal wall
    for i in range(5):                                    # blinds of light
        x = 620 + i * 92
        poly([(x, 0), (x + 44, 0), (x - 60, 690), (x - 104, 690)],
             (255, 240, 200), 0.10)
    vgrad(690, 1024, (96, 66, 46), (66, 44, 30))          # floorboards
    rect(0, 690, 1024, 704, (120, 84, 56))
    for y in (782, 872, 958):
        line(0, y, 1024, y, 3, (48, 32, 22), 0.6)
    # rug under the whole sorry scene
    ellipse(512, 892, 470, 108, (128, 58, 66), 0.9)
    ellipse(512, 892, 420, 90, (150, 74, 78), 0.9)
    ellipse(512, 892, 368, 72, (128, 58, 66), 0.55)
    # spotlight cone over the scene of the crime
    poly([(700, 0), (820, 0), (1010, 880), (520, 880)], (255, 238, 190), 0.13)
    ellipse(770, 856, 262, 58, (255, 238, 190), 0.16)
    ellipse(330, 892, 245, 40, (20, 26, 26), 0.4)         # contact shadows
    ellipse(785, 868, 235, 38, (20, 26, 26), 0.4)


def draw_victim():
    # chalk outline around the victim (the flowerpot)
    for i in range(46):
        a0 = i / 46 * 2 * math.pi
        a1 = a0 + 0.085
        if i % 2 == 0:
            line(782 + 252 * math.cos(a0), 812 + 96 * math.sin(a0),
                 782 + 252 * math.cos(a1), 812 + 96 * math.sin(a1),
                 7, (245, 245, 240), 0.85)
    # spilled soil and scattered crumbs
    for cx, cy, rx, ry in ((700, 828, 170, 46), (800, 846, 150, 40),
                           (612, 806, 84, 30), (884, 820, 80, 28)):
        ellipse(cx, cy, rx, ry, SOIL)
    for cx, cy, rx, ry in ((690, 812, 90, 20), (810, 830, 70, 16)):
        ellipse(cx, cy, rx, ry, SOIL_L, 0.8)
    for cx, cy, r in ((540, 852, 11), (575, 790, 8), (940, 872, 12),
                      (965, 800, 8), (655, 888, 10), (860, 892, 9),
                      (505, 820, 7), (905, 910, 8)):
        ellipse(cx, cy, r, r * 0.66, SOIL)
    # the plant, splayed dramatically across the floor
    line(716, 786, 606, 724, 9, LEAF_D)
    line(716, 786, 648, 690, 8, LEAF_D)
    line(716, 786, 742, 672, 8, LEAF_D)
    leaf(606, 724, 118, 30, math.radians(168), LEAF)
    leaf(648, 690, 126, 32, math.radians(205), LEAF)
    leaf(742, 672, 118, 30, math.radians(262), LEAF)
    leaf(700, 742, 104, 26, math.radians(128), LEAF_D)
    leaf(770, 720, 96, 24, math.radians(315), LEAF)
    leaf(660, 770, 88, 22, math.radians(190), LEAF_D)
    # overturned terracotta pot, mouth toward the plant, now cracked
    poly([(724, 706), (908, 742), (884, 856), (724, 842)], TERRA)
    poly([(724, 706), (908, 742), (900, 788), (724, 760)], (214, 124, 82))
    poly([(724, 800), (890, 812), (884, 856), (724, 842)], TERRA_D)
    ellipse(724, 774, 38, 72, (226, 140, 96))          # rim
    ellipse(720, 774, 28, 60, SOIL)                    # soil still inside
    ellipse(714, 748, 13, 26, SOIL_L, 0.9)
    line(812, 748, 838, 792, 5, TERRA_D)               # crack, part one
    line(838, 792, 820, 830, 5, TERRA_D)               # crack, part two
    line(838, 792, 868, 806, 4, TERRA_D)               # crack, branch
    poly([(930, 852), (992, 876), (936, 896)], TERRA)  # broken shard
    poly([(930, 852), (962, 864), (936, 896)], TERRA_D)
    # paw-print trail leading straight to the suspect
    pawprint(596, 862, 1.05, SOIL_L, 0.95)
    pawprint(548, 908, 1.0, SOIL_L, 0.95)
    pawprint(640, 812, 0.85, SOIL_L, 0.9)
    marker(612, 758)
    marker(952, 742)
    marker(668, 936)


def draw_suspect():
    # tail standing up behind, tip hooked like a question mark
    arc(508, 720, 66, 190, math.radians(-38), math.radians(96), 42, GREY)
    for t in (0.55, 0.75, 0.92):
        ang = math.radians(-38 + 134 * t)
        x, y = 508 + 66 * math.cos(ang), 720 + 190 * math.sin(ang)
        line(x - 18, y, x + 18, y + 6, 12, GREY_D, 0.85)
    ellipse(196, 786, 100, 114, GREY)                  # haunches
    ellipse(464, 786, 100, 114, GREY)
    ellipse(330, 672, 188, 214, GREY)                  # body
    ellipse(330, 722, 116, 152, CREAM)                 # belly
    for yy in (584, 636, 688):                         # flank stripes
        line(158, yy, 200, yy + 16, 13, GREY_D, 0.8)
        line(502, yy, 460, yy + 16, 13, GREY_D, 0.8)
    # front paws together; one still dusted with soil
    ellipse(284, 792, 42, 100, GREY_L)
    ellipse(376, 792, 42, 100, GREY_L)
    ellipse(280, 886, 50, 29, CREAM)
    ellipse(380, 886, 50, 29, CREAM)
    for px in (280, 380):
        for dx in (-17, 0, 17):
            line(px + dx, 869, px + dx, 886, 4, (196, 178, 158))
    ellipse(398, 880, 27, 17, SOIL, 0.85)
    ellipse(386, 868, 12, 8, SOIL, 0.8)
    # a muddy pawprint stamped on the cream belly: Exhibit A
    pawprint(330, 716, 0.92, SOIL, 0.82)

    # ears, one swivelled toward the pot
    poly([(200, 326), (178, 172), (322, 242)], GREY)
    poly([(460, 326), (520, 196), (338, 242)], GREY)
    poly([(214, 296), (202, 208), (288, 250)], PINK)
    poly([(448, 296), (486, 222), (372, 250)], PINK)
    # head, tilted a fraction: butter wouldn't melt
    ellipse(330, 412, 186, 172, GREY)
    ellipse(330, 356, 164, 122, GREY_L, 0.55)
    for dx in (-60, 0, 60):                            # forehead stripes
        line(330 + dx, 250, 330 + dx * 1.15, 296, 15, GREY_D, 0.9)
    for sx in (-1, 1):                                 # cheek stripes
        for yy in (424, 462, 500):
            line(330 + sx * 176, yy, 330 + sx * 134, yy + 8, 12, GREY_D, 0.8)
    ellipse(330, 504, 114, 78, CREAM)                  # muzzle
    poly([(311, 470), (349, 470), (330, 493)], (232, 110, 120))  # nose
    line(306, 522, 354, 522, 7, DARK)                  # flat, innocent mouth
    # huge eyes, pupils slid sideways toward the pot: a guilty side-eye
    # under an otherwise perfectly innocent face
    for ex in (252, 408):
        ellipse(ex, 406, 46, 57, (255, 255, 255))
        ellipse(ex + 11, 410, 29, 39, (212, 150, 52))
        ellipse(ex + 13, 412, 12, 24, DARK)
        ellipse(ex + 3, 392, 10, 13, (255, 255, 255))
        ellipse(ex + 23, 430, 6, 8, (255, 255, 255), 0.9)
        arc(ex, 406, 46, 57, math.radians(180), math.radians(360), 7, DARK, 0.85)
    arc(252, 334, 41, 25, math.radians(200), math.radians(335), 9, GREY_D)
    arc(408, 334, 41, 25, math.radians(205), math.radians(340), 9, GREY_D)
    ellipse(198, 496, 32, 19, PINK, 0.5)              # blush
    ellipse(462, 496, 32, 19, PINK, 0.5)
    # soil smudge on one cheek, unexplained
    ellipse(452, 468, 30, 18, SOIL, 0.75)
    ellipse(466, 452, 14, 10, SOIL, 0.7)
    for sx in (-1, 1):                                 # whiskers
        for dy, tilt in ((-15, -24), (2, -4), (19, 17)):
            line(330 + sx * 76, 496 + dy, 330 + sx * 210, 496 + dy + tilt,
                 4, (255, 250, 240), 0.9)
    # one leaf stuck on the suspect's head, unnoticed
    leaf(408, 262, 74, 20, math.radians(-52), LEAF)
    sweat_drop(548, 330)


def draw():
    draw_room()
    draw_victim()
    draw_suspect()


# ---------------------------------------------------------------- output
def save_png(path):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        for x in range(1024):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    draw()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = "output/entry.png"
    save_png(path)


if __name__ == "__main__":
    main()
