# SPDX-License-Identifier: MIT
"""Caught Red-Pawed: a guilty dog beside the ruined Christmas dinner.

Stdlib-only vector poster renderer (own PNG encoder, no PIL) so it runs in
the plain grader sandbox. Rendered at 2x and box-downsampled for smooth
edges; flat saturated shapes keep the file small and the gag readable in
two seconds: huge wide-eyed dog, cranberry-red paws on the table, turkey
carcass, paw-print trail, and one caption that sharpens the lie.
"""
import os, struct, zlib, math

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)

def C(hexs):
    return bytes((int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16)))

def span(y, x0, x1, col):
    y = int(y); x0 = max(0, int(x0)); x1 = min(CW, int(x1))
    if 0 <= y < CH and x1 > x0:
        i = (y * CW + x0) * 3
        px[i:i + (x1 - x0) * 3] = col * (x1 - x0)

def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, x * SS, (x + w) * SS, col)

def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy / SS - cy) / ry) ** 2
        if t < 1:
            dx = rx * math.sqrt(1 - t)
            span(yy, (cx - dx) * SS, (cx + dx) * SS, col)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS; xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * SS, xs[i + 1] * SS, col)

def line(x1, y1, x2, y2, w, col):
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1
    nx, ny = -dy / n * w / 2, dx / n * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
    circle(x1, y1, w / 2, col); circle(x2, y2, w / 2, col)

def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = 48; prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev: line(prev[0], prev[1], p[0], p[1], w, col)
        prev = p

FONT = {
 'A':".#./#.#/###/#.#/#.#", 'B':"##./#.#/##./#.#/##.", 'C':".##/#../#../#../.##",
 'D':"##./#.#/#.#/#.#/##.", 'E':"###/#../##./#../###", 'F':"###/#../##./#../#..",
 'G':".##/#../#.#/#.#/.#.", 'H':"#.#/#.#/###/#.#/#.#", 'I':"###/.#./.#./.#./###",
 'J':"..#/..#/..#/#.#/.#.", 'K':"#.#/#.#/##./#.#/#.#", 'L':"#../#../#../#../###",
 'M':"#.#/###/###/#.#/#.#", 'N':"#.#/###/###/###/#.#", 'O':".#./#.#/#.#/#.#/.#.",
 'P':"##./#.#/##./#../#..", 'Q':".#./#.#/#.#/##./.##", 'R':"##./#.#/##./#.#/#.#",
 'S':".##/#../.#./..#/##.", 'T':"###/.#./.#./.#./.#.", 'U':"#.#/#.#/#.#/#.#/###",
 'V':"#.#/#.#/#.#/#.#/.#.", 'W':"#.#/#.#/#.#/###/#.#", 'X':"#.#/#.#/.#./#.#/#.#",
 'Y':"#.#/#.#/.#./.#./.#.", 'Z':"###/..#/.#./#../###", '0':"###/#.#/#.#/#.#/###",
 '1':".#./##./.#./.#./###", '2':"##./..#/.#./#../###", '3':"##./..#/.#./..#/##.",
 '4':"#.#/#.#/###/..#/..#", '5':"###/#../##./..#/##.", '6':".##/#../##./#.#/.#.",
 '7':"###/..#/.#./.#./.#.", '8':".#./#.#/.#./#.#/.#.", '9':".#./#.#/.##/..#/##.",
 ' ':".../.../.../.../...", '.':".../.../.../.../.#.", '!':".#./.#./.#./.../.#.",
 '-':".../.../###/.../...", "'":".#./.#./.../.../...", '&':".#./#.#/.#./#.#/.##",
 ':':".../.#./.../.#./...", ',':".../.../.../.#./#..",
}
def text(s, cx, y, size, col, spacing=1.35):
    cw = size * 0.62
    total = len(s) * cw * spacing - cw * (spacing - 1)
    x = cx - total / 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split('/')
        cell = size / 5
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == '#':
                    rect(x + c * cell, y + r * cell, cell + 1, cell + 1, col)
        x += cw * spacing
    return total

# palette
WALL, WALL2, FLOOR = C('#7e1f2e'), C('#96273a'), C('#5b3418')
CREAM, GOLD, RED, GREEN, DGREEN = C('#fff3d6'), C('#ffc93c'), C('#e63946'), C('#1f9d63'), C('#0f6b43')
BROWN, DBROWN, TAN, PINK = C('#b06a2c'), C('#6e3d14'), C('#f2c078'), C('#ff9fb2')
WHITE, INK, GREY, SAUCE = C('#ffffff'), C('#241611'), C('#9aa3ad'), C('#c1122f')

def paw(cx, cy, s, col, rot=0):
    ellipse(cx, cy + 8 * s, 20 * s, 15 * s, col)
    for dx, dy in ((-22, -8), (-8, -17), (8, -17), (22, -8)):
        ellipse(cx + dx * s, cy + dy * s, 8 * s, 11 * s, col)

def draw():
    rect(0, 0, 1024, 1024, WALL)
    for x in range(0, 1024, 128):
        rect(x, 0, 64, 760, WALL2)
    rect(0, 760, 1024, 264, FLOOR)
    for y in (820, 900, 980):
        rect(0, y, 1024, 8, C('#472812'))
    # string lights across the top
    arc(512, -260, 620, 420, 18, 162, 6, INK)
    bulb_cols = [GOLD, RED, GREEN, C('#4cc9f0'), PINK]
    for i in range(13):
        a = math.radians(24 + i * 11)
        x, y = 512 + 620 * math.cos(a), -260 + 420 * math.sin(a)
        line(x, y, x, y + 22, 5, INK)
        circle(x, y + 36, 17, bulb_cols[i % 5])
        circle(x - 5, y + 30, 6, WHITE)
    # Christmas tree, left edge, dense with ornaments
    rect(96, 700, 34, 90, DBROWN)
    for cx, cy, w, h in ((113, 150, 150, 300), (113, 300, 210, 340), (113, 470, 265, 360)):
        poly([(cx, cy), (cx - w / 2, cy + h), (cx + w / 2, cy + h)], DGREEN)
        poly([(cx, cy + 26), (cx - w / 2 + 24, cy + h - 8), (cx + w / 2 - 24, cy + h - 8)], GREEN)
    for i, (x, y) in enumerate([(113,210),(80,330),(150,350),(60,500),(170,520),
                                (100,620),(190,660),(40,680),(140,740),(90,760)]):
        circle(x, y, 16, bulb_cols[i % 5]); circle(x - 5, y - 5, 5, WHITE)
    # star
    poly([(113,86),(126,122),(164,122),(134,146),(145,184),(113,160),
          (81,184),(92,146),(62,122),(100,122)], GOLD)
    # wreath right
    circle(900, 235, 88, DGREEN); circle(900, 235, 52, WALL)
    for i in range(10):
        a = i * math.tau / 10
        circle(900 + 72 * math.cos(a), 235 + 72 * math.sin(a), 13, RED if i % 2 else GOLD)
    poly([(900,318),(858,282),(858,330)], RED); poly([(900,318),(942,282),(942,330)], RED)

    # ---- THE DOG: huge, centre, behind the table ----
    # body
    ellipse(560, 640, 265, 270, BROWN)
    ellipse(560, 700, 180, 205, TAN)
    # floppy ears pinned back (guilty)
    ellipse(352, 430, 78, 190, DBROWN)
    ellipse(768, 430, 78, 190, DBROWN)
    ellipse(368, 455, 42, 140, C('#8a5220'))
    ellipse(752, 455, 42, 140, C('#8a5220'))
    # head
    ellipse(560, 415, 225, 205, BROWN)
    ellipse(560, 300, 150, 95, C('#c47c36'))
    # eye patch (one, for character)
    ellipse(655, 385, 78, 72, DBROWN)
    # muzzle
    ellipse(560, 520, 138, 92, TAN)
    ellipse(560, 478, 52, 36, INK)                 # nose
    ellipse(543, 466, 16, 10, WHITE)
    for i in range(6):                              # wobbly guilty mouth
        line(498 + i * 21, 552 + (10 if i % 2 else -4),
             519 + i * 21, 552 + (-4 if i % 2 else 10), 9, INK)
    # one tooth + turkey leg bone poking from mouth corner (the evidence)
    poly([(600, 552), (626, 552), (613, 590)], WHITE)
    line(648, 545, 712, 500, 20, CREAM)
    circle(720, 492, 22, CREAM); circle(700, 478, 20, CREAM)
    # wide shifty eyes, pupils slid sideways toward the cat
    for ex in (465, 655):
        ellipse(ex, 390, 56, 64, WHITE)
        circle(ex - 26, 398, 24, INK)
        circle(ex - 34, 389, 8, WHITE)
    # raised worried brows
    arc(465, 330, 58, 34, 195, 330, 13, DBROWN)
    arc(655, 330, 58, 34, 210, 345, 13, TAN)
    # gravy splodge on forehead + cranberry on cheek
    ellipse(505, 285, 34, 20, C('#8a4b16')); ellipse(488, 306, 14, 22, C('#8a4b16'))
    circle(420, 505, 17, SAUCE); circle(706, 520, 13, SAUCE)
    # crooked Santa hat
    poly([(430, 268), (560, 118), (648, 168), (700, 250), (560, 205)], RED)
    ellipse(560, 252, 168, 42, WHITE)
    circle(648, 168, 42, WHITE)
    # collar + tag
    arc(560, 600, 150, 90, 15, 165, 34, RED)
    line(520, 688, 600, 688, 34, GOLD)
    circle(514, 672, 20, GOLD); circle(514, 704, 20, GOLD)
    circle(606, 672, 20, GOLD); circle(606, 704, 20, GOLD)

    # ---- ruined dinner table, foreground ----
    poly([(70, 1024), (150, 742), (900, 706), (985, 1024)], CREAM)
    poly([(150, 742), (900, 706), (918, 792), (132, 838)], C('#ffe9bd'))
    rect(120, 838, 810, 14, RED)
    # turkey carcass on a platter, left
    ellipse(300, 800, 185, 52, GREY); ellipse(300, 788, 168, 44, C('#cfd6dd'))
    ellipse(300, 752, 118, 62, C('#8a4b16'))
    ellipse(300, 736, 92, 46, C('#c97a33'))
    for dx in (-58, -20, 20, 58):                    # bare ribs
        arc(300 + dx, 756, 30, 48, 195, 345, 11, CREAM)
    line(398, 730, 452, 688, 17, CREAM); circle(460, 680, 19, CREAM); circle(440, 668, 17, CREAM)
    # tipped gravy boat on its side + spill pouring from its spout
    ellipse(655, 862, 135, 30, C('#8a4b16'))
    ellipse(652, 824, 72, 34, C('#7fb3d5'))          # boat body, rolled over
    ellipse(652, 818, 56, 24, C('#a8cdea'))
    ellipse(652, 816, 44, 17, C('#8a4b16'))          # gravy surface inside
    poly([(712, 806), (756, 828), (714, 842)], C('#7fb3d5'))   # spout
    arc(596, 824, 30, 26, 90, 270, 10, C('#5b8db8'))           # handle
    line(748, 830, 724, 856, 13, C('#8a4b16'))                 # pouring stream
    # wine spill + glass shards, squashed sprout: more ruin
    ellipse(892, 762, 58, 16, C('#7a1f3d'))
    poly([(852, 738), (886, 724), (892, 750)], C('#bfe3f2'))
    poly([(906, 732), (934, 748), (902, 756)], C('#bfe3f2'))
    ellipse(520, 952, 34, 20, C('#3f7d2c')); ellipse(520, 946, 24, 13, GREEN)
    # guilty sweat drops flying off the head
    for sx, sy in ((318, 300), (292, 372), (806, 300), (832, 378)):
        poly([(sx, sy - 26), (sx - 15, sy + 12), (sx + 15, sy + 12)], C('#4cc9f0'))
        circle(sx, sy + 10, 15, C('#4cc9f0'))
    # fallen candles, peas, sprouts, broken plate
    line(770, 800, 855, 772, 26, RED); ellipse(868, 762, 12, 20, GOLD); ellipse(868, 766, 6, 11, C('#fff3d6'))
    line(180, 905, 265, 930, 24, GREEN); ellipse(278, 926, 11, 18, GOLD)
    for x, y in [(470,880),(505,905),(440,915),(540,860),(760,900),(800,935),
                 (390,855),(700,940),(250,960),(620,965)]:
        circle(x, y, 15, GREEN); circle(x - 4, y - 4, 5, C('#7ee2a8'))
    ellipse(845, 880, 78, 26, C('#cfd6dd'))
    line(800, 862, 845, 880, 6, GREY); line(845, 880, 895, 866, 6, GREY)
    # mince pies: one intact, one squashed under paw zone
    ellipse(470, 800, 56, 30, C('#d99a4e')); ellipse(470, 790, 44, 20, C('#b06a2c'))
    # dog paws ON the table, cranberry-red (red-pawed, literally)
    ellipse(395, 742, 92, 52, BROWN)
    ellipse(735, 730, 92, 52, BROWN)
    paw(395, 738, 1.9, SAUCE)
    paw(735, 726, 1.9, SAUCE)
    # red paw-print trail across the cloth toward the tree
    paw(560, 905, 1.15, SAUCE); paw(455, 955, 1.0, SAUCE); paw(330, 985, 0.9, SAUCE)
    paw(640, 965, 0.95, SAUCE)
    # tiny cat peeking from behind tree, pointing paw (the accused)
    ellipse(238, 640, 46, 52, C('#3b3f4a'))
    poly([(205, 605), (212, 562), (238, 592)], C('#3b3f4a'))
    poly([(271, 605), (264, 562), (238, 592)], C('#3b3f4a'))
    circle(222, 638, 9, GOLD); circle(254, 638, 9, GOLD)
    circle(222, 638, 4, INK); circle(254, 638, 4, INK)
    line(275, 665, 330, 640, 20, C('#3b3f4a'))
    # caption banner
    rect(162, 24, 700, 94, CREAM)
    rect(162, 104, 700, 14, GOLD)
    text('THE CAT DID IT.', 512, 42, 60, RED, 1.22)

def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * CW * 3; r1 = (2 * y + 1) * CW * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            for k in range(3):
                raw.append((px[i0 + k] + px[i0 + k + 3] +
                            px[i1 + k] + px[i1 + k + 3]) // 4)
    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data +
                struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))
    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
           chunk(b'IEND', b''))
    d = os.path.dirname(path)
    if d: os.makedirs(d, exist_ok=True)
    with open(path, 'wb') as f: f.write(png)

if __name__ == '__main__':
    draw()
    write_png(os.environ.get('OUTPUT_PATH', '/output/entry.png'))
