"""The cat clearly did not knock over that mug.

A haloed tabby sits primly beside a freshly tipped coffee mug, one paw
raised in a shrug (coffee still dripping off it), the other paw pressing
the mug down, eyes wide at the viewer, coffee pawprints on its chest and
in the spill.  Pure-stdlib rasterizer, 2x supersampled, deterministic.
"""
import math
import os
import struct
import zlib

S = 2
W = 1024 * S
rows = [bytearray(W * 3) for _ in range(W)]


def C(h):
    return bytes((int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)))


INK = C("#38220f")
OR, ORD, ORL, CRM = C("#eda13f"), C("#c96f24"), C("#f7b45c"), C("#fff3da")
COF, COFD = C("#5d371d"), C("#3a2110")
RED, REDD = C("#d63a30"), C("#a52c26")


def span(y, x0, x1, col, a=255):
    y = int(y)
    x0 = max(0, int(x0))
    x1 = min(W, int(x1))
    if y < 0 or y >= W or x1 <= x0:
        return
    r = rows[y]
    if a >= 255:
        r[x0 * 3:x1 * 3] = col * (x1 - x0)
    else:
        ia = 255 - a
        for x in range(x0 * 3, x1 * 3, 3):
            r[x] = (col[0] * a + r[x] * ia) // 255
            r[x + 1] = (col[1] * a + r[x + 1] * ia) // 255
            r[x + 2] = (col[2] * a + r[x + 2] * ia) // 255


def rect(x0, y0, x1, y1, col, a=255):
    for y in range(int(y0 * S), int(y1 * S)):
        span(y, x0 * S, x1 * S, col, a)


def ell(cx, cy, rx, ry, col, a=255):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = ((yy / S - cy) / ry) ** 2
        if t < 1:
            dx = rx * math.sqrt(1 - t)
            span(yy, (cx - dx) * S, (cx + dx) * S, col, a)


def oell(cx, cy, rx, ry, col, w=7, a=255):
    ell(cx, cy, rx + w, ry + w, INK, a)
    ell(cx, cy, rx, ry, col, a)


def rell(cx, cy, rx, ry, deg, col, a=255):
    th = math.radians(deg)
    co, si = math.cos(th), math.sin(th)
    exty = math.sqrt((rx * si) ** 2 + (ry * co) ** 2)
    for yy in range(int((cy - exty) * S), int((cy + exty) * S) + 1):
        dy = yy / S - cy
        A = (co / rx) ** 2 + (si / ry) ** 2
        B = 2 * dy * si * co * (1 / rx ** 2 - 1 / ry ** 2)
        Cc = (dy * si / rx) ** 2 + (dy * co / ry) ** 2 - 1
        disc = B * B - 4 * A * Cc
        if disc >= 0:
            sq = math.sqrt(disc)
            span(yy, (cx + (-B - sq) / (2 * A)) * S,
                 (cx + (-B + sq) / (2 * A)) * S, col, a)


def poly(pts, col, a=255):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * S, xs[i + 1] * S, col, a)


def capsule(x1, y1, x2, y2, r, col, a=255):
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * r, dx / L * r
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, a)
    ell(x1, y1, r, r, col, a)
    ell(x2, y2, r, r, col, a)


def ocapsule(x1, y1, x2, y2, r, col, w=6):
    capsule(x1, y1, x2, y2, r + w, INK)
    capsule(x1, y1, x2, y2, r, col)


def stroke(pts, r, col, a=255):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, col, a)


def ostroke(pts, r, col, w=6):
    stroke(pts, r + w, INK)
    stroke(pts, r, col)


def bez(p0, p1, p2, p3, n=28):
    return [((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0]
             + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0],
             (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1]
             + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1])
            for t in (i / n for i in range(n + 1))]


def arc(cx, cy, rx, ry, a0, a1, r, col, alpha=255, n=40):
    stroke([(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)], r, col, alpha)


def ring(cx, cy, rx, ry, deg, r, col):
    th = math.radians(deg)
    pts = []
    for i in range(49):
        t = 2 * math.pi * i / 48
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(th) - y * math.sin(th),
                    cy + x * math.sin(th) + y * math.cos(th)))
    stroke(pts, r, col)


def pawprint(cx, cy, s, deg, col, a=255):
    rell(cx, cy, 16 * s, 12 * s, deg, col, a)
    for dx, dy in ((-20, -13), (-7, -19), (7, -19), (20, -13)):
        th = math.radians(deg)
        rell(cx + dx * s * math.cos(th) - dy * s * math.sin(th),
             cy + dx * s * math.sin(th) + dy * s * math.cos(th),
             6.5 * s, 8.5 * s, deg, col, a)


# ---------------------------------------------------------------- room
def room():
    rect(0, 0, 1024, 1024, C("#2e6b63"))
    for x in range(0, 1024, 128):
        rect(x, 0, x + 3, 660, C("#286058"))
    for y in range(0, 660, 110):
        rect(0, y, 1024, y + 3, C("#286058"))
    ell(210, 110, 430, 290, C("#3a7d72"), 80)
    poly([(0, 660), (1024, 660), (1024, 1024), (0, 1024)], C("#b07a42"))
    rect(0, 660, 1024, 676, C("#c98f52"))
    for y in (748, 838, 928):
        rect(0, y, 1024, y + 5, C("#96652f"), 150)
    # shelf of jars, top right
    rect(690, 150, 990, 168, C("#7c4a24"))
    rect(690, 150, 990, 158, C("#96652f"))
    for x, h, col in ((730, 74, C("#e8dcc0")), (800, 96, C("#d96f4e")),
                      (878, 66, C("#7fb3a8")), (940, 88, C("#e8dcc0"))):
        rect(x - 27, 150 - h, x + 27, 150, INK)
        rect(x - 23, 150 - h + 4, x + 23, 148, col)
        ell(x, 150 - h + 4, 23, 8, col)
        rect(x - 17, 150 - h - 14, x + 17, 150 - h + 2, C("#7c4a24"))
        rect(x - 14, 150 - h // 2 - 12, x + 14, 150 - h // 2 + 12,
             C("#fff6e0"), 200)
    # crooked fish picture, top left: something already happened here
    fx, fy = 150, 180
    poly([(fx - 105, fy - 72), (fx + 96, fy - 96),
          (fx + 112, fy + 66), (fx - 90, fy + 92)], C("#7c4a24"))
    poly([(fx - 88, fy - 56), (fx + 82, fy - 78),
          (fx + 96, fy + 52), (fx - 76, fy + 74)], C("#f2dfba"))
    ell(fx - 4, fy - 2, 48, 27, C("#d96f4e"))
    poly([(fx + 38, fy - 2), (fx + 70, fy - 26), (fx + 70, fy + 22)],
         C("#d96f4e"))
    ell(fx - 30, fy - 10, 6, 6, C("#333333"))
    capsule(fx - 62, fy + 38, fx + 60, fy + 28, 4, C("#7fb3a8"))
    poly([(300, 0), (560, 0), (420, 660), (240, 660)], C("#ffffff"), 22)


def spill(cx=770):
    ell(430, 940, 300, 44, C("#5d3c1c"), 110)
    ell(cx, 880, 240, 42, C("#5d3c1c"), 110)
    for x, y, rx, ry, d in ((cx, 884, 205, 70, -4), (cx - 170, 916, 165, 54, 3),
                            (cx - 330, 944, 120, 40, -3),
                            (cx + 110, 846, 105, 48, 10)):
        rell(x, y, rx, ry, d, C("#5a3418"))
    for x, y, rx, ry, d in ((cx - 10, 878, 158, 50, -4),
                            (cx - 180, 910, 122, 38, 3)):
        rell(x, y, rx, ry, d, COF)
    rell(cx - 70, 858, 105, 11, -5, C("#c98f52"), 105)   # glossy sheen
    pawprint(cx - 40, 908, 1.15, -16, C("#2e1a0c"), 215)
    pawprint(cx - 180, 938, 1.05, 14, C("#2e1a0c"), 205)
    pawprint(118, 958, 0.95, -14, C("#4a2a16"), 175)     # trail on the wood
    for x, y, r in ((cx - 430, 950, 12), (cx + 215, 920, 9)):
        ell(x, y, r, r * 0.6, C("#4a2a16"))


def mug(x=716, y=638, scale=0.95):
    # tipped on its side, opening toward the cat, handle in the air
    arc(x + 198 * scale, y + 26 * scale, 54 * scale, 78 * scale,
        -95, 105, 21 * scale, INK)
    arc(x + 198 * scale, y + 26 * scale, 54 * scale, 78 * scale,
        -95, 105, 13 * scale, RED)
    poly([(x - 40 * scale, y), (x + 185 * scale, y - 38 * scale),
          (x + 220 * scale, y + 140 * scale), (x, y + 192 * scale)], INK)
    poly([(x - 32 * scale, y + 6 * scale), (x + 180 * scale, y - 30 * scale),
          (x + 212 * scale, y + 134 * scale),
          (x + 4 * scale, y + 184 * scale)], RED)
    poly([(x - 32 * scale, y + 6 * scale), (x + 180 * scale, y - 30 * scale),
          (x + 190 * scale, y + 28 * scale),
          (x - 18 * scale, y + 62 * scale)], C("#e85a4e"))
    poly([(x + 4 * scale, y + 184 * scale), (x + 212 * scale, y + 134 * scale),
          (x + 204 * scale, y + 92 * scale), (x, y + 140 * scale)], REDD)
    pawprint(x + 92 * scale, y + 72 * scale, 0.85 * scale, -8,
              C("#ffffff"), 235)                          # paw emblem
    capsule(x + 18 * scale, y + 52 * scale, x + 168 * scale, y + 18 * scale,
            8 * scale, C("#ffffff"), 80)
    rell(x - 26 * scale, y + 98 * scale, 60 * scale, 102 * scale, 8, INK)
    rell(x - 20 * scale, y + 98 * scale, 54 * scale, 96 * scale, 8,
         C("#f6ead2"))
    rell(x - 20 * scale, y + 98 * scale, 41 * scale, 81 * scale, 8, COFD)
    rell(x - 34 * scale, y + 68 * scale, 19 * scale, 38 * scale, 8, COF)
    for x0 in (x + 20 * scale, x + 105 * scale):           # fresh steam
        stroke(bez((x0, y - 52 * scale), (x0 - 36 * scale, y - 92 * scale),
                   (x0 + 36 * scale, y - 140 * scale),
                   (x0, y - 196 * scale )), 6, C("#fff6e0"), 150)


# ----------------------------------------------------------------- cat
def cat_body(cx, cy):
    oell(cx - 150, cy + 150, 112, 128, OR, 7)
    oell(cx + 150, cy + 150, 112, 128, OR, 7)
    oell(cx, cy, 215, 262, OR, 8)
    ell(cx, cy + 62, 124, 186, CRM)
    for x, y, d in ((cx - 155, cy + 86, -24), (cx - 165, cy + 150, -14),
                    (cx + 155, cy + 86, 24), (cx + 165, cy + 150, 14)):
        rell(x, y, 50, 13, d, ORD, 170)
    ostroke(bez((cx + 185, cy + 212), (cx + 255, cy + 268),
                (cx + 70, cy + 312), (cx - 100, cy + 292)), 31, OR)
    ostroke(bez((cx - 100, cy + 292), (cx - 205, cy + 278),
                (cx - 245, cy + 226), (cx - 200, cy + 190)), 31, OR)
    for t in (0.2, 0.42, 0.64, 0.84):
        p = bez((cx + 185, cy + 212), (cx + 255, cy + 268),
                (cx + 70, cy + 312), (cx - 100, cy + 292), 40)[int(t * 40)]
        capsule(p[0] - 6, p[1] - 28, p[0] + 10, p[1] + 26, 9, ORD, 190)
    ell(cx - 200, cy + 192, 34, 30, CRM)


def front_leg(x, y0, y1):
    ocapsule(x, y0, x, y1, 38, ORL)
    oell(x, y1 + 14, 52, 30, CRM, 6)
    for dx in (-18, 0, 18):
        capsule(x + dx, y1, x + dx, y1 + 24, 3, C("#d8b98c"))


def raised_paw(x0, y0, x1, y1):
    ocapsule(x0, y0, x1, y1, 36, ORL)
    oell(x1, y1, 54, 62, CRM, 7)                          # palm to viewer
    for dx, dy in ((-34, -38), (-12, -52), (12, -52), (34, -38)):
        oell(x1 + dx, y1 + dy, 15, 20, CRM, 5)
    ell(x1, y1 + 16, 24, 19, C("#f2a7a0"))
    for dx, dy in ((-30, -26), (-10, -38), (10, -38), (30, -26)):
        ell(x1 + dx, y1 + dy, 9, 12, C("#f2a7a0"))
    pawprint(x1 + 6, y1 + 2, 0.85, 18, COF, 230)          # coffee on the paw
    ell(x1 - 62, y1 + 66, 8, 13, C("#4a2a16"))            # drips falling
    ell(x1 - 58, y1 + 98, 6, 9, C("#4a2a16"))


def cat_head(cx, cy, r):
    for sgn in (-1, 1):                                   # ears
        poly([(cx + sgn * r * 0.78, cy - r * 0.55),
              (cx + sgn * r * 0.62, cy - r * 1.42),
              (cx + sgn * r * 0.05, cy - r * 0.88)], INK)
        poly([(cx + sgn * r * 0.72, cy - r * 0.58),
              (cx + sgn * r * 0.60, cy - r * 1.30),
              (cx + sgn * r * 0.10, cy - r * 0.86)], OR)
        poly([(cx + sgn * r * 0.58, cy - r * 0.66),
              (cx + sgn * r * 0.52, cy - r * 1.08),
              (cx + sgn * r * 0.24, cy - r * 0.82)], C("#f2a7a0"))
    oell(cx, cy, r, r * 0.90, OR, 8)
    ell(cx, cy + r * 0.42, r * 0.64, r * 0.48, CRM)
    for dx, ln in ((-0.30, 0.30), (0, 0.38), (0.30, 0.30)):
        capsule(cx + dx * r, cy - r * 0.82,
                cx + dx * r * 1.15, cy - r * 0.82 + ln * r,
                r * 0.055, ORD, 200)
    for sgn in (-1, 1):
        rell(cx + sgn * r * 0.86, cy + r * 0.05, r * 0.22, r * 0.06,
             sgn * -16, ORD, 170)
        rell(cx + sgn * r * 0.84, cy + r * 0.34, r * 0.20, r * 0.055,
             sgn * 12, ORD, 150)
    for sgn in (-1, 1):                                   # huge innocent
        ex = cx + sgn * r * 0.40                          # eyes, slid away
        oell(ex, cy - r * 0.02, r * 0.25, r * 0.30, C("#ffffff"), 5)
        ell(ex + r * 0.0, cy - r * 0.03, r * 0.17, r * 0.23, C("#3f7d4e"))
        ell(ex + r * 0.0, cy - r * 0.03, r * 0.085, r * 0.16, C("#161616"))
        ell(ex + r * 0.07, cy - r * 0.13, r * 0.05, r * 0.065, C("#ffffff"))
        arc(ex, cy - r * 0.43, r * 0.26, r * 0.12, 205, 335, 6, ORD)
    poly([(cx - r * 0.11, cy + r * 0.34), (cx + r * 0.11, cy + r * 0.34),
          (cx, cy + r * 0.47)], C("#e2725b"))             # nose
    oell(cx - r * 0.06, cy + r * 0.63, r * 0.075, r * 0.095,
         C("#5d2f24"), 4)                                 # small whistling o
    for sgn in (-1, 1):                                   # whiskers
        for dy, tilt in ((-0.08, -0.14), (0.02, -0.02), (0.12, 0.11)):
            capsule(cx + sgn * r * 0.38, cy + r * (0.42 + dy),
                    cx + sgn * r * 1.02, cy + r * (0.42 + dy + tilt),
                    3.2, C("#ffffff"), 220)
    ell(cx - r * 0.62, cy + r * 0.42, r * 0.17, r * 0.10, C("#f2a7a0"), 115)
    ell(cx + r * 0.62, cy + r * 0.42, r * 0.17, r * 0.10, C("#f2a7a0"), 115)



def room2(table=False):
    rect(0,0,1024,1024,C("#245f57"))
    ell(360,430,470,470,C("#2a6d62"))
    ell(360,430,360,360,C("#317a6d"),90)
    # floor / table
    poly([(0,672),(1024,672),(1024,1024),(0,1024)], C("#b07a42"))
    rect(0,672,1024,690,C("#d29a58"))
    for y in (780,880,960):
        rect(0,y,1024,y+5,C("#96652f"),140)
    if table:
        rect(0,690,1024,1024,C("#8a5a2e"))
        rect(0,672,1024,696,C("#e0aa62"))
        for x in range(80,1024,180):
            rect(x,720,x+4,1024,C("#74481f"),120)

def motion_arcs():
    for rx,ry,a0,a1 in ((300,240,-35,55),(345,285,-25,45)):
        arc(760,560,rx,ry,a0,a1,7,C("#ffe98a"),200)
    for x,y,r in ((620,760,14),(700,810,11),(810,780,16),(900,830,10),(660,700,9)):
        ell(x,y,r,r*1.35,C("#4a2a16"))


def scene():
    room2()
    ell(510,962,405,44,C("#6e451e"),75)
    spill(760)
    cat_body(345,640)
    front_leg(298,752,878)
    front_leg(408,752,878)
    pawprint(455,618,1.15,24,COF,235)
    # arm from the shoulder, passing behind the mug; paw lands on top
    ostroke(bez((468,664),(580,552),(702,520),(800,548)),32,ORL)
    mug(608,548,1.28)
    # tapered coffee stream from the mug's lowest lip into the spill
    poly([(540,766),(592,780),(616,850),(664,890),(622,906),(570,856),(546,800)],C("#4a2a16"))
    stroke(bez((566,788),(584,838),(612,872),(640,888)),5,C("#a06a38"))
    for x,y,r in ((640,892,14),(688,904,10),(606,906,9)):
        ell(x,y,r,r*0.6,C("#4a2a16"))
    oell(812,552,56,40,OR,7)
    for dx in (-30,-10,10,30):
        capsule(812+dx,570,812+dx,592,4,INK)
    ell(812,540,34,16,ORL)
    cat_head(345,348,202)
    ring(362,62,108,28,-13,16,C("#8a5a12"))
    ring(362,62,108,28,-13,10,C("#ffd94d"))
    for x,y,s in ((232,44,18),(500,88,14)):
        poly([(x,y-s),(x+s*0.32,y-s*0.32),(x+s,y),(x+s*0.32,y+s*0.32),(x,y+s),(x-s*0.32,y+s*0.32),(x-s,y),(x-s*0.32,y-s*0.32)],C("#ffe98a"))
    raised_paw(218,682,128,478)


def main():
    scene()
    out = bytearray()
    for y in range(1024):
        out.append(0)
        r0, r1 = rows[2 * y], rows[2 * y + 1]
        for x in range(1024):
            i = x * 6
            out.append((r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) // 4)
            out.append((r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) // 4)
            out.append((r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(out), 9))
           + chunk(b"IEND", b""))
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(png)


if __name__ == "__main__":
    main()
