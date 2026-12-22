import math, os, struct, zlib
S = 2; W = 1024 * S
rows = [bytearray(W * 3) for _ in range(W)]
def C(h): return bytes((int(h[1:3],16), int(h[3:5],16), int(h[5:7],16)))
def span(y, x0, x1, col, a=255):
    y = int(y); x0 = max(0, int(x0)); x1 = min(W, int(x1))
    if y < 0 or y >= W or x1 <= x0: return
    r = rows[y]
    if a >= 255:
        r[x0*3:x1*3] = col * (x1 - x0)
    else:
        ia = 255 - a
        for x in range(x0*3, x1*3, 3):
            r[x] = (col[0]*a + r[x]*ia)//255
            r[x+1] = (col[1]*a + r[x+1]*ia)//255
            r[x+2] = (col[2]*a + r[x+2]*ia)//255
def rect(x0, y0, x1, y1, col, a=255):
    for y in range(int(y0*S), int(y1*S)): span(y, x0*S, x1*S, col, a)
def ell(cx, cy, rx, ry, col, a=255):
    for yy in range(int((cy-ry)*S), int((cy+ry)*S)+1):
        t = ((yy/S - cy)/ry)**2
        if t < 1:
            dx = rx * math.sqrt(1-t)
            span(yy, (cx-dx)*S, (cx+dx)*S, col, a)
def rell(cx, cy, rx, ry, deg, col, a=255):
    th = math.radians(deg); co, si = math.cos(th), math.sin(th)
    ext = math.sqrt((rx*co)**2 + (ry*si)**2); exty = math.sqrt((rx*si)**2 + (ry*co)**2)
    for yy in range(int((cy-exty)*S), int((cy+exty)*S)+1):
        dy = yy/S - cy
        # solve ((dx*co+dy*si)/rx)^2 + ((-dx*si+dy*co)/ry)^2 = 1 for dx
        A = (co/rx)**2 + (si/ry)**2
        B = 2*dy*si*co*(1/rx**2 - 1/ry**2)
        Cc = (dy*si/rx)**2 + (dy*co/ry)**2 - 1
        disc = B*B - 4*A*Cc
        if disc >= 0:
            sq = math.sqrt(disc)
            span(yy, (cx+(-B-sq)/(2*A))*S, (cx+(-B+sq)/(2*A))*S, col, a)
def poly(pts, col, a=255):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)*S), int(max(ys)*S)+1):
        y = yy/S; xs = []
        for i in range(len(pts)):
            x1,y1 = pts[i]; x2,y2 = pts[(i+1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            span(yy, xs[i]*S, xs[i+1]*S, col, a)
def capsule(x1, y1, x2, y2, r, col, a=255):
    dx, dy = x2-x1, y2-y1; L = math.hypot(dx, dy) or 1
    nx, ny = -dy/L*r, dx/L*r
    poly([(x1+nx,y1+ny),(x2+nx,y2+ny),(x2-nx,y2-ny),(x1-nx,y1-ny)], col, a)
    ell(x1, y1, r, r, col, a); ell(x2, y2, r, r, col, a)
def stroke(pts, r, col, a=255):
    for i in range(len(pts)-1):
        capsule(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], r, col, a)
def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n+1):
        t = i/n; u = 1-t
        out.append((u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
                    u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]))
    return out
def arc(cx, cy, rx, ry, a0, a1, r, col, alpha=255, n=36):
    pts = [(cx+rx*math.cos(math.radians(a0+(a1-a0)*i/n)),
            cy+ry*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
    stroke(pts, r, col, alpha)
def rrect(x0, y0, x1, y1, rad, col, a=255):
    rect(x0+rad, y0, x1-rad, y1, col, a); rect(x0, y0+rad, x1, y1-rad, col, a)
    for cx, cy in ((x0+rad,y0+rad),(x1-rad,y0+rad),(x0+rad,y1-rad),(x1-rad,y1-rad)):
        ell(cx, cy, rad, rad, col, a)
def pawprint(cx, cy, s, deg, col, a=255):
    rell(cx, cy, 16*s, 12*s, deg, col, a)
    for dx, dy in ((-20,-13),(-7,-19),(7,-19),(20,-13)):
        th = math.radians(deg)
        rell(cx+dx*s*math.cos(th)-dy*s*math.sin(th),
             cy+dx*s*math.sin(th)+dy*s*math.cos(th), 6.5*s, 8.5*s, deg, col, a)

# ---- room: teal wall, warm table ----
rect(0, 0, 1024, 1024, C("#2f6f68"))
for i in range(9):  # soft wall panels
    rect(i*128, 0, i*128+3, 672, C("#2a655f"))
ell(180, 120, 420, 300, C("#3a7d74"), 90)
poly([(0,672),(1024,672),(1024,1024),(0,1024)], C("#a9743f"))
rect(0, 672, 1024, 686, C("#c08a4e"))
for i, y in enumerate((742, 822, 912)):
    rect(0, y, 1024, y+4, C("#96652f"), 160)
for x in (120, 430, 760):
    capsule(x, 690, x-70, 1024, 2.5, C("#96652f"), 110)
# tilted picture frame (quiet evidence something happened)
fx, fy = 800, 205
poly([(fx-118,fy-78),(fx+104,fy-104),(fx+122,fy+74),(fx-100,fy+100)], C("#7c4a24"))
poly([(fx-100,fy-62),(fx+90,fy-86),(fx+104,fy+60),(fx-86,fy+82)], C("#f2dfba"))
ell(fx, fy-4, 52, 30, C("#d96f4e"))                       # fish in frame
poly([(fx+44,fy-4),(fx+78,fy-30),(fx+78,fy+24)], C("#d96f4e"))
ell(fx-28, fy-12, 6, 6, C("#333333"))
capsule(fx-70, fy+42, fx+66, fy+30, 4, C("#7fb3a8"))
# window light wash
poly([(40,0),(430,0),(250,672),(0,672)], C("#ffffff"), 26)

# ---- shadows ----
ell(392, 928, 265, 46, C("#5d3c1c"), 120)
ell(782, 862, 225, 40, C("#5d3c1c"), 120)

# ---- coffee spill (under mug, reaching toward cat) ----
for cx, cy, rx, ry, d in ((800,812,180,58,-3),(660,842,130,44,4)):
    rell(cx, cy, rx, ry, d, C("#4a2a16"))
rell(796, 806, 138, 40, -3, C("#5d371d"))
for cx, cy, r in ((286,902,13),(952,742,10),(618,942,9),(884,928,12)):
    ell(cx, cy, r, r*0.62, C("#4a2a16"))
# pawprint trail in the coffee, heading for the cat
pawprint(612, 856, 1.05, -18, C("#2e1a0c"), 210)
pawprint(500, 888, 0.95, 12, C("#2e1a0c"), 200)
pawprint(398, 912, 0.9, -8, C("#2e1a0c"), 190)

# ---- cat body ----
OR, ORD, ORL, CRM = C("#e8913a"), C("#c96f24"), C("#f5a94e"), C("#fdf0d8")
ell(238, 806, 118, 132, OR)          # haunches
ell(548, 806, 118, 132, OR)
ell(393, 664, 222, 268, OR)          # torso
ell(393, 724, 128, 190, CRM)         # chest/belly
for x, y, d in ((238,742,-24),(226,806,-14),(552,742,24),(562,806,14)):
    rell(x, y, 52, 13, d, ORD, 170)  # haunch stripes
# tail curled neatly around the front, striped, cream tip (dark outline pass)
stroke(bez((590,872),(660,928),(470,972),(300,950)), 38, ORD)
stroke(bez((300,950),(190,936),(150,884),(196,848)), 38, ORD)
stroke(bez((590,872),(660,928),(470,972),(300,950)), 31, OR)
stroke(bez((300,950),(190,936),(150,884),(196,848)), 31, OR)
for t in (0.18, 0.38, 0.58, 0.78):
    p = bez((590,872),(660,928),(470,972),(300,950), 40)[int(t*40)]
    capsule(p[0]-6, p[1]-30, p[0]+10, p[1]+28, 9, ORD, 190)
ell(200, 850, 36, 32, CRM)
# front legs primly together + paws
capsule(348, 742, 344, 898, 40, ORL)
capsule(438, 742, 442, 898, 40, ORL)
ell(344, 910, 52, 30, CRM); ell(444, 910, 52, 30, CRM)
for x in (326, 344, 362, 426, 444, 462):
    capsule(x, 896, x, 920, 3, C("#d8b98c"))
# the incriminating pawprint on the cream chest
pawprint(468, 676, 1.15, 24, C("#5d371d"), 225)

# ---- cat head ----
poly([(238,252),(262,86),(392,196)], OR)      # ears
poly([(548,252),(524,86),(394,196)], OR)
poly([(268,224),(282,132),(356,196)], C("#f2a7a0"))
poly([(518,224),(504,132),(430,196)], C("#f2a7a0"))
ell(393, 356, 198, 176, OR)
ell(393, 430, 128, 96, CRM)                   # muzzle/chin
for dx, ln in ((-58,54),(0,66),(58,54)):      # forehead stripes
    capsule(393+dx, 196, 393+dx*1.15, 196+ln, 10, ORD, 200)
for sx, d in ((222,-18),(228,10),(564,18),(558,-10)):
    rell(sx, 372 if d < 0 else 428, 44, 11, d, ORD, 170)  # cheek stripes
# huge innocent eyes, slid away from the mug (to the left)
for cx in (316, 470):
    ell(cx, 348, 47, 56, C("#ffffff"))
    ell(cx-16, 338, 34, 44, C("#3f7d4e"))
    ell(cx-22, 336, 17, 30, C("#1c1c1c"))
    ell(cx-30, 318, 10, 13, C("#ffffff"))
    ell(cx-8, 358, 5, 6, C("#ffffff"), 220)
arc(316, 282, 52, 26, 205, 335, 7, ORD)       # raised brows
arc(470, 282, 52, 26, 205, 335, 7, ORD)
poly([(372,424),(414,424),(393,448)], C("#e2725b"))   # nose
ell(393, 478, 17, 21, C("#8a4a3a"))           # tiny 'o' mouth
ell(393, 478, 10, 14, C("#5d2f24"))
for sgn in (-1, 1):                            # whiskers
    for dy, tilt in ((-16,-26),(2,-4),(20,20)):
        capsule(393+sgn*74, 438+dy, 393+sgn*196, 438+dy+tilt, 3.2, C("#ffffff"), 215)
ell(272, 438, 34, 20, C("#f2a7a0"), 110)      # blush
ell(514, 438, 34, 20, C("#f2a7a0"), 110)

# foreground spill: overlapping ellipses make one organic puddle
for cx, cy, rx, ry, d in ((800,884,190,72,-4),(640,912,170,58,3),
                          (500,940,130,42,-3),(884,852,110,52,10),
                          (700,852,150,48,-6)):
    rell(cx, cy, rx, ry, d, C("#4a2a16"))
for cx, cy, rx, ry, d in ((790,878,150,52,-4),(630,906,128,40,3),
                          (520,934,92,28,-3)):
    rell(cx, cy, rx, ry, d, C("#5d371d"))
rell(742, 862, 118, 15, -5, C("#9a6838"), 130)   # glossy sheen, one piece
rell(566, 928, 76, 10, -3, C("#9a6838"), 95)
pawprint(742, 902, 1.15, -16, C("#2e1a0c"), 215)
pawprint(618, 934, 1.05, 14, C("#2e1a0c"), 205)
pawprint(508, 952, 0.95, -10, C("#2e1a0c"), 195)
for cx, cy, r in ((366,946,12),(972,916,9),(668,990,8)):
    ell(cx, cy, r, r*0.6, C("#4a2a16"))

# ---- tipped mug, opening toward the cat ----
RED, REDD = C("#c93b32"), C("#a52c26")
arc(902, 668, 74, 92, -95, 105, 21, REDD)     # handle up in the air
arc(902, 668, 74, 92, -95, 105, 13, RED)
poly([(664,646),(884,612),(918,786),(700,836)], RED)   # body on its side
poly([(664,646),(884,612),(896,672),(682,706)], C("#dd554b"))  # top light
poly([(700,836),(918,786),(910,742),(706,788)], REDD)          # shade
capsule(716, 700, 880, 664, 9, C("#ffffff"), 90)               # gloss
rell(682, 742, 56, 98, 8, C("#f6ead2"))       # rim
rell(682, 742, 42, 82, 8, C("#3a2110"))       # coffee inside
rell(668, 712, 20, 38, 8, C("#5d371d"))
stroke(bez((652,806),(620,838),(606,862),(588,884)), 10, C("#4a2a16"))  # pour stream
ell(584, 890, 16, 9, C("#4a2a16"))                                     # splash pool
for cx, cy in ((560,862),(612,848),(636,876)):
    ell(cx, cy, 6, 8, C("#4a2a16"))                                    # droplets
# fresh steam curls, short and faint
for x0 in (716, 800):
    stroke(bez((x0,596),(x0-26,552),(x0+26,514),(x0,472)), 6, C("#ffffff"), 105)

# ---- write PNG (2x supersample downscale) ----
out = bytearray()
for y in range(1024):
    out.append(0)
    r0, r1 = rows[2*y], rows[2*y+1]
    for x in range(1024):
        i = x*6
        out.append((r0[i]+r0[i+3]+r1[i]+r1[i+3])//4)
        out.append((r0[i+1]+r0[i+4]+r1[i+1]+r1[i+4])//4)
        out.append((r0[i+2]+r0[i+5]+r1[i+2]+r1[i+5])//4)
def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(out), 9))
       + chunk(b"IEND", b""))
os.makedirs("/output", exist_ok=True)
open("/output/entry.png", "wb").write(png)
