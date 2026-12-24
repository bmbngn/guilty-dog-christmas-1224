#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""CAUGHT RED-PAWED - gravy muzzle, turkey leg, ruined Christmas.

One 1024x1024 PNG, stdlib only, flat vector-style shapes on a 2x
supersampled canvas box-downscaled for clean edges.
New composition (resubmit): the dog fills the foreground and stares at
the camera with fake innocence while the evidence convicts him - gravy
dripping off his muzzle, a turkey drumstick clamped in his mouth, one
paw planted squarely on a dinner plate, gravy paw-prints across the
tablecloth, tipped gravy boat and wine glass, peas everywhere, and the
picked-over turkey on its platter beside the Christmas tree.
"""
import math, os, random, struct, sys, zlib

S = 2
W = H = 1024 * S
random.seed(2512)


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def span(self, y, x0, x1, col):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        if len(col) == 3:
            self.buf[i:i + n * 3] = bytes(col) * n
        else:
            a = col[3] / 255.0; b = 1 - a
            r, g, bl = col[0], col[1], col[2]
            buf = self.buf
            for k in range(i, i + n * 3, 3):
                buf[k] = int(r * a + buf[k] * b)
                buf[k + 1] = int(g * a + buf[k + 1] * b)
                buf[k + 2] = int(bl * a + buf[k + 2] * b)

    def vgrad(self, y0, y1, top, bot):
        for y in range(int(y0 * S), int(y1 * S)):
            t = (y / S - y0) / max(1, y1 - y0)
            col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self.span(y, 0, W - 1, col)

    def rect(self, x, y, w, h, col):
        for yy in range(int(y * S), int((y + h) * S)):
            self.span(yy, x * S, (x + w) * S - 1, col)

    def ellipse(self, cx, cy, rx, ry, col):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            dy = (yy / S - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, (cx - dx) * S, (cx + dx) * S, col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def poly(self, pts, col):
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
                self.span(yy, xs[i] * S, xs[i + 1] * S, col)

    def rrect(self, x, y, w, h, r, col):
        self.rect(x + r, y, w - 2 * r, h, col)
        self.rect(x, y + r, w, h - 2 * r, col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col)

    def line(self, x1, y1, x2, y2, w, col):
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
        self.circle(x1, y1, w / 2, col)
        self.circle(x2, y2, w / 2, col)

    def curve(self, pts, w, col):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col)

    def arc(self, cx, cy, rx, ry, a0, a1, w, col):
        pts = []
        steps = max(8, int(abs(a1 - a0) / 0.12))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.curve(pts, w, col)

    def bez(self, p0, p1, p2, w, col):
        pts = []
        for i in range(25):
            t = i / 24
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            pts.append((x, y))
        self.curve(pts, w, col)

    def save(self, path):
        out = bytearray(1024 * 1024 * 3)
        buf = self.buf
        for y in range(1024):
            r0 = (2 * y) * W * 3; r1 = (2 * y + 1) * W * 3
            o = y * 1024 * 3
            for x in range(1024):
                i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
                out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
                out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
                out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
        raw = b''.join(b'\x00' + bytes(out[y * 3072:(y + 1) * 3072]) for y in range(1024))

        def chunk(tag, data):
            c = struct.pack('>I', len(data)) + tag + data
            return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

        png = (b'\x89PNG\r\n\x1a\n'
               + chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0))
               + chunk(b'IDAT', zlib.compress(raw, 9))
               + chunk(b'IEND', b''))
        d = os.path.dirname(path)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(path, 'wb') as f:
            f.write(png)
        return len(png)


# ---------- palette ----------
WALL = (30, 92, 70); WALL_D = (20, 68, 52)
PINE = (24, 110, 62); PINE_D = (16, 82, 46); PINE_L = (44, 140, 82)
RED = (214, 40, 52); RED_D = (168, 28, 40); GOLD = (246, 188, 52)
CREAM = (252, 244, 224); CLOTH = (250, 240, 218); CLOTH_D = (228, 210, 180)
FUR = (216, 150, 82); FUR_D = (178, 112, 54); FUR_L = (240, 190, 122)
MUZZLE = (250, 226, 186); INK = (44, 30, 24); WHITE = (252, 250, 244)
GRAVY = (122, 66, 30); GRAVY_D = (92, 46, 20); TURKEY = (176, 96, 44)
TURKEY_D = (138, 68, 30); WINE = (150, 26, 48); PEA = (84, 176, 72)
CARROT = (246, 132, 40); SILVER = (200, 208, 216); BLUE = (64, 130, 220)


def star(c, cx, cy, r, col):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.poly(pts, col)


def ornament(c, x, y, r, col):
    c.circle(x, y, r, col)
    c.circle(x - r * 0.35, y - r * 0.35, r * 0.32, (255, 255, 255, 170))


def background(c):
    c.vgrad(0, 830, WALL, WALL_D)
    c.ellipse(580, 420, 440, 410, (255, 224, 150, 34))    # warm lamplight
    c.rect(0, 830, 1024, 194, (128, 78, 44))              # floor
    for i in range(6):
        c.line(0, 846 + i * 32, 1024, 846 + i * 32, 4, (102, 60, 32))
    # garland swag with lights across the top
    cols = [RED, GOLD, BLUE, (244, 114, 160), (120, 230, 150)]
    for x0, x1 in ((-20, 512), (512, 1044)):
        pts = []
        for i in range(33):
            t = i / 32
            pts.append((x0 + (x1 - x0) * t, 8 + 300 * t * (1 - t)))
        c.curve(pts, 15, PINE_D)
        c.curve(pts, 8, PINE)
        for i in range(9):
            t = (i + 0.5) / 9
            x = x0 + (x1 - x0) * t; y = 8 + 300 * t * (1 - t)
            ornament(c, x, y + 12, 11, cols[i % len(cols)])
    # wreath, top right
    c.circle(898, 238, 84, PINE_D); c.circle(898, 238, 72, PINE)
    c.circle(898, 238, 44, WALL_D)
    for i in range(10):
        a = i / 10 * 6.283
        ornament(c, 898 + 60 * math.cos(a), 238 + 60 * math.sin(a), 10,
                 RED if i % 2 else GOLD)
    c.poly([(898, 322), (862, 288), (862, 340)], RED)     # bow
    c.poly([(898, 322), (934, 288), (934, 340)], RED)
    c.circle(898, 316, 13, RED_D)


def tree(c):
    cx = 158
    c.rect(cx - 20, 700, 40, 70, (110, 66, 38))
    tiers = [(86, 150, 330), (122, 290, 480), (158, 430, 640), (188, 560, 790)]
    for half, top, bot in tiers:
        c.poly([(cx, top), (cx - half, bot), (cx + half, bot)], PINE_D)
        c.poly([(cx, top + 16), (cx - half * 0.82, bot - 14), (cx + half * 0.82, bot - 14)], PINE)
    # tinsel arcs + ornaments + lights
    cols = [RED, GOLD, BLUE, (244, 114, 160), WHITE]
    for k, (half, top, bot) in enumerate(tiers):
        c.arc(cx, top + 40, half * 0.72, (bot - top) * 0.52, 0.25, 2.9, 6, GOLD)
        for i in range(6):
            t = (i + 0.5) / 6
            x = cx - half * 0.78 + 2 * half * 0.78 * t
            y = top + (bot - top) * (0.35 + 0.5 * abs(t - 0.5) * 2) + random.uniform(-8, 8)
            ornament(c, x, y, 12, cols[(i + k) % len(cols)])
    star(c, cx, 118, 40, GOLD)
    star(c, cx, 118, 24, (255, 226, 130))
    # gifts under the tree
    for x, y, w, h, col, rib in ((52, 806, 96, 74, RED, GOLD),
                                 (150, 826, 84, 60, BLUE, WHITE),
                                 (96, 764, 70, 52, (140, 84, 200), GOLD)):
        c.rrect(x, y, w, h, 8, col)
        c.rect(x + w / 2 - 7, y, 14, h, rib)
        c.rect(x, y + 12, w, 10, rib)


def table(c):
    # tabletop in perspective + front drape
    c.poly([(70, 668), (954, 668), (1024, 892), (0, 892)], CLOTH)
    c.poly([(0, 892), (1024, 892), (1024, 1024), (0, 1024)], CLOTH_D)
    for x in range(60, 1024, 92):                          # drape folds
        c.line(x, 900, x - 14, 1024, 7, (206, 186, 152))
    c.line(0, 892, 1024, 892, 8, (206, 186, 152))
    # red runner down the middle
    c.poly([(452, 668), (724, 668), (800, 892), (376, 892)], RED_D)
    c.poly([(470, 668), (706, 668), (776, 892), (400, 892)], RED)
    c.line(470, 668, 400, 892, 5, GOLD); c.line(706, 668, 776, 892, 5, GOLD)


def dog(c):
    # torso behind the table, chest cream
    c.ellipse(600, 700, 218, 205, FUR)
    c.ellipse(600, 720, 138, 160, MUZZLE)
    c.ellipse(600, 700, 218, 205, (0, 0, 0, 0))
    # long floppy ears framing the face
    c.ellipse(416, 438, 62, 158, FUR_D)
    c.ellipse(784, 438, 62, 158, FUR_D)
    c.ellipse(428, 452, 40, 128, (150, 90, 42))
    c.ellipse(772, 452, 40, 128, (150, 90, 42))
    # head - huge, centre frame
    c.ellipse(600, 372, 192, 178, FUR)
    c.ellipse(600, 300, 168, 118, FUR_L)                  # forehead light
    c.ellipse(600, 372, 192, 178, (0, 0, 0, 0))
    c.ellipse(600, 452, 150, 112, FUR)
    # Santa hat flopped sideways on top: big red cone, white brim, pom
    c.poly([(448, 254), (606, 104), (752, 292), (652, 262)], RED)
    c.poly([(448, 254), (606, 104), (640, 190), (540, 262)], (232, 66, 76))
    c.line(440, 260, 666, 240, 46, WHITE)                 # brim
    c.circle(754, 296, 36, WHITE); c.circle(740, 282, 14, (255, 255, 255))
    # guilty eyes: huge whites, pupils slid sideways away from the turkey
    for cx in (520, 680):
        c.ellipse(cx, 356, 44, 50, WHITE)
        c.circle(cx - 20, 348, 21, INK)
        c.circle(cx - 27, 340, 7, WHITE)
    # worried raised brows, inner ends up
    c.line(472, 292, 556, 276, 15, FUR_D)
    c.line(728, 292, 644, 276, 15, FUR_D)
    # muzzle + nose
    c.ellipse(600, 486, 122, 86, MUZZLE)
    c.ellipse(600, 486, 122, 86, (0, 0, 0, 0))
    c.ellipse(600, 442, 48, 35, INK)
    c.ellipse(584, 430, 16, 10, (140, 130, 125))
    c.line(600, 474, 600, 500, 7, FUR_D)
    # gravy smeared round the mouth - the smoking gun
    c.ellipse(548, 524, 32, 20, GRAVY)
    c.ellipse(648, 530, 28, 18, GRAVY)
    c.ellipse(600, 550, 36, 15, GRAVY_D)
    c.line(576, 554, 574, 582, 10, GRAVY)                 # short drips
    c.line(622, 556, 626, 586, 9, GRAVY)
    c.circle(574, 586, 7, GRAVY); c.circle(627, 590, 6, GRAVY)
    c.ellipse(492, 470, 18, 13, GRAVY)                    # cheek splat
    c.ellipse(706, 462, 15, 11, GRAVY)
    # turkey drumstick clamped in the mouth, bone sticking out
    c.ellipse(752, 530, 84, 56, TURKEY)
    c.ellipse(736, 514, 58, 34, (206, 128, 66))
    c.ellipse(700, 548, 40, 26, TURKEY_D)
    c.line(820, 548, 884, 584, 22, WHITE)
    c.circle(890, 574, 17, WHITE); c.circle(894, 600, 17, WHITE)
    c.arc(600, 500, 62, 34, 0.35, 1.5, 8, INK)            # clamped mouth line
    # tinsel garland caught around the neck
    c.arc(600, 560, 168, 96, 0.35, 2.8, 17, PINE)
    for i in range(7):
        a = 0.55 + i * 0.34
        ornament(c, 600 + 168 * math.cos(a), 560 + 96 * math.sin(a), 11,
                 RED if i % 2 else GOLD)
    # ornament dangling from one ear (second-glance detail)
    c.line(404, 560, 396, 606, 4, GOLD)
    ornament(c, 396, 626, 21, RED)


def paw_print(c, x, y, s=1.0):
    c.ellipse(x, y, 17 * s, 13 * s, GRAVY + (200,))
    for dx, dy in ((-20, -13), (-7, -19), (7, -19), (20, -13)):
        c.ellipse(x + dx * s, y + dy * s, 7 * s, 9 * s, GRAVY + (200,))


def mess(c):
    # picked-over turkey on its platter, left foreground
    c.ellipse(232, 796, 168, 42, SILVER)
    c.ellipse(232, 786, 168, 40, (226, 232, 238))
    c.ellipse(232, 738, 126, 76, TURKEY)
    c.ellipse(208, 712, 84, 46, (206, 128, 66))
    c.ellipse(300, 756, 52, 36, TURKEY_D)                 # carved side
    c.ellipse(306, 748, 36, 24, (240, 214, 176))          # exposed meat
    c.line(140, 712, 92, 668, 20, WHITE)                  # remaining drumstick bone
    c.circle(86, 660, 15, WHITE); c.circle(104, 652, 15, WHITE)
    c.ellipse(150, 700, 44, 34, TURKEY_D)
    for x, y in ((196, 782), (258, 790), (322, 778)):     # cranberries
        c.circle(x, y, 11, (196, 30, 56)); c.circle(x - 3, y - 3, 3, WHITE)
    # tilted candle, still lit, wax dripping
    c.line(372, 716, 356, 640, 20, RED)
    c.ellipse(356, 636, 26, 10, GOLD)
    c.poly([(344, 622), (366, 622), (358, 592)], CARROT)
    c.ellipse(355, 612, 6, 10, (255, 232, 140))
    c.line(366, 646, 372, 686, 8, CREAM)
    # plate the paw is planted on
    c.ellipse(470, 838, 126, 40, WHITE)
    c.ellipse(470, 832, 126, 38, (238, 240, 244))
    c.ellipse(470, 832, 88, 26, (214, 220, 228))
    c.ellipse(414, 824, 34, 17, (250, 238, 200))          # squashed mash
    c.ellipse(530, 840, 40, 15, GRAVY)
    # front legs reach onto the table; big paws land in the food
    c.ellipse(500, 676, 62, 52, FUR)                      # shoulders
    c.ellipse(706, 676, 62, 52, FUR)
    c.line(492, 690, 452, 812, 84, FUR)
    c.line(520, 700, 484, 806, 14, FUR_D)
    c.ellipse(452, 826, 68, 36, FUR_L)
    c.ellipse(452, 838, 68, 26, GRAVY + (110,))           # gravy-soaked paw
    for dx in (-42, -15, 15, 42):
        c.line(452 + dx, 806, 452 + dx, 836, 7, FUR_D)
    c.line(716, 700, 796, 816, 84, FUR)
    c.line(744, 710, 820, 812, 14, FUR_D)
    c.ellipse(802, 830, 68, 36, FUR_L)
    for dx in (-42, -15, 15, 42):
        c.line(802 + dx, 810, 802 + dx, 840, 7, FUR_D)
    # gravy paw-print trail across the cloth
    paw_print(c, 356, 878, 0.95); paw_print(c, 560, 884, 1.05)
    paw_print(c, 676, 862, 0.9); paw_print(c, 612, 792, 0.8)
    # tipped gravy boat + spreading puddle, right
    c.ellipse(908, 826, 96, 28, GRAVY)
    c.ellipse(908, 820, 70, 20, GRAVY_D)
    c.ellipse(910, 772, 72, 40, WHITE)                    # boat body, tipped
    c.ellipse(910, 758, 62, 28, (224, 228, 234))
    c.ellipse(916, 756, 48, 19, GRAVY)                    # gravy inside rim
    c.poly([(968, 748), (1002, 730), (976, 776)], WHITE)  # spout
    c.arc(844, 766, 24, 30, 1.2, 4.6, 11, SILVER)         # handle
    c.ellipse(910, 806, 40, 14, SILVER)                   # foot
    c.line(958, 772, 934, 816, 14, GRAVY)                 # pouring out
    # fallen wine glass + wine splat
    c.ellipse(150, 892, 84, 22, WINE + (215,))
    c.line(196, 856, 262, 884, 9, (210, 226, 236))
    c.ellipse(282, 888, 34, 20, (210, 226, 236, 150))
    c.ellipse(196, 852, 30, 12, (210, 226, 236, 170))
    # scattered peas, carrots, sprouts everywhere
    for x, y in ((330, 856), (392, 884), (640, 846), (724, 884), (862, 884),
                 (120, 830), (540, 762), (668, 752), (306, 822), (958, 856)):
        c.circle(x, y, 10, PEA); c.circle(x - 3, y - 3, 3, (190, 240, 170))
    for x, y, a in ((368, 828, 0.6), (606, 866, -0.4), (756, 772, 1.1),
                    (188, 862, 0.2)):
        c.line(x, y, x + 34 * math.cos(a), y + 34 * math.sin(a), 13, CARROT)
    for x, y in ((428, 876), (700, 806), (96, 872)):
        c.circle(x, y, 14, (110, 190, 96)); c.arc(x, y, 9, 9, 0, 6.29, 4, PINE)
    # broken Christmas cracker, right foreground
    c.line(846, 930, 902, 906, 30, PURP if False else (140, 84, 200))
    c.line(924, 900, 978, 922, 30, (140, 84, 200))
    c.line(884, 914, 902, 906, 34, GOLD); c.line(924, 900, 940, 906, 34, GOLD)
    # stray ornament rolled onto the cloth
    ornament(c, 652, 922, 20, BLUE)


def main():
    c = Canvas()
    background(c)
    tree(c)
    dog(c)
    table(c)
    mess(c)
    path = sys.argv[1] if len(sys.argv) > 1 else '/output/entry.png'
    n = c.save(path)
    print(f'wrote {path} {n} bytes')


if __name__ == '__main__':
    main()
