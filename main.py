# SPDX-License-Identifier: MIT
"""I WAS ASLEEP - a guilty Christmas dog, drawn with pure stdlib.

Composition (total redesign, not a variant of the gravy-muzzle version):
the dog sits at the head of the ruined Christmas table, paws raised in
surrender, side-eyeing the viewer under a tilted halo and a slipped Santa
hat. Its sweater is stretched over an enormous round belly, one button
already popped and flying. In front of it: a completely empty silver
platter (one wishbone left), spilled peas, a broken plate, cranberry
splats and a pawprint trail across the tablecloth. A big banner carries
the alibi: "I WAS ASLEEP."

Renderer: scanline shape fills on a 2x supersampled RGB framebuffer,
box-downsampled to 1024x1024 and written as a zlib PNG. No PIL, no assets.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
SW, SH = W * SS, H * SS
px = bytearray(SW * SH * 3)


def _span(x0, x1, y, c, a=255):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0))
    x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    base = (y * SW + x0) * 3
    n = x1 - x0 + 1
    if a >= 255:
        px[base:base + n * 3] = bytes(c) * n
    else:
        ia = 255 - a
        for i in range(n):
            j = base + i * 3
            px[j] = (c[0] * a + px[j] * ia) // 255
            px[j + 1] = (c[1] * a + px[j + 1] * ia) // 255
            px[j + 2] = (c[2] * a + px[j + 2] * ia) // 255


def rect(x, y, w, h, c, a=255):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(x * SS, (x + w) * SS - 1, yy, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(cx - dx, cx + dx, yy, c, a)


def poly(points, c, a=255):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(xs[i], xs[i + 1], yy, c, a)


def rellipse(cx, cy, rx, ry, deg, c, a=255):
    """Rotated ellipse as a filled polygon."""
    th = math.radians(deg)
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * math.cos(th) - ey * math.sin(th),
                    cy + ex * math.sin(th) + ey * math.cos(th)))
    poly(pts, c, a)


def line(x1, y1, x2, y2, w, c, a=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, c, a)


def arc(cx, cy, rx, ry, start, end, w, c, a=255):
    steps = max(8, int(abs(end - start) * max(rx, ry) / 220))
    prev = None
    for i in range(steps + 1):
        t = math.radians(start + (end - start) * i / steps)
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c, a)
        prev = p


def star(cx, cy, r, c, a=255):
    pts = []
    for i in range(10):
        t = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    poly(pts, c, a)


FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ' ': ("00000",) * 7,
}


def text(cx, cy, s, scale, c, shadow=None):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    y = cy - 7 * scale / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == '1':
                    if shadow:
                        rect(x + col * scale + 3, y + row * scale + 3,
                             scale, scale, shadow)
                    rect(x + col * scale, y + row * scale, scale, scale, c)
        x += 6 * scale


# palette - saturated, mid-bright, almost no near-black
WALL_T, WALL_B = (146, 32, 40), (196, 58, 44)
CREAM = (255, 243, 214)
GOLD = (238, 166, 66)
GOLD_D = (196, 116, 40)
BROWN = (122, 72, 34)
DARK = (58, 34, 24)
RED = (206, 34, 44)
GREEN = (24, 128, 66)
GREEN_D = (16, 96, 50)
PINK = (244, 140, 140)
SILVER = (196, 206, 216)
SILVER_D = (140, 154, 168)


def background():
    for y in range(H):
        t = y / H
        c = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t)
                  for i in range(3))
        rect(0, y, W, 1, c)
    # wallpaper dots
    for yy in range(150, 720, 72):
        for xx in range(36 + (yy // 72 % 2) * 36, W, 72):
            ellipse(xx, yy, 5, 5, (255, 210, 150), 70)
    # Christmas trees flanking the dog
    for cx, flip in ((86, 1), (938, -1)):
        for i, (ty, tw) in enumerate(((210, 150), (330, 190), (470, 230))):
            poly([(cx, ty), (cx - tw / 2, ty + 190), (cx + tw / 2, ty + 190)],
                 GREEN if i % 2 == 0 else GREEN_D)
        for ox, oy, oc in ((-40, 330, RED), (34, 400, (255, 196, 40)),
                           (-58, 520, (80, 190, 255)), (52, 580, RED),
                           (0, 470, (255, 140, 200)), (-30, 640, (255, 196, 40))):
            ellipse(cx + ox * flip, oy, 15, 15, oc)
            ellipse(cx + ox * flip - 5, oy - 5, 5, 5, (255, 255, 255), 200)
        star(cx, 196, 26, (255, 205, 55))
    # garland swag across the top
    arc(512, -60, 560, 210, 25, 155, 16, GREEN)
    for i in range(13):
        t = math.radians(32 + i * 9.6)
        ellipse(512 + 560 * math.cos(t), -60 + 210 * math.sin(t), 11, 11,
                RED if i % 2 else (255, 196, 40))


def banner():
    rect(96, 34, 832, 104, DARK)
    rect(86, 24, 832, 104, CREAM)
    rect(86, 24, 832, 10, RED)
    rect(86, 118, 832, 10, RED)
    text(512, 78, "I WAS ASLEEP.", 10, RED, shadow=(255, 205, 150))


def dog():
    # halo of innocence, tilted - the whole alibi in one ring
    arc(512, 196, 118, 34, 0, 360, 15, (255, 205, 55))
    arc(512, 196, 118, 34, 0, 360, 6, (255, 236, 150))
    # raised surrender arms behind the head
    line(300, 620, 196, 452, 74, GOLD_D)
    line(724, 620, 828, 452, 74, GOLD_D)
    # sweater torso stretched over the enormous belly
    ellipse(512, 716, 316, 272, (168, 24, 36))          # outline shade
    ellipse(512, 706, 306, 264, RED)
    arc(512, 706, 292, 250, 195, 345, 13, (255, 240, 210), 170)
    arc(512, 706, 262, 222, 200, 340, 10, (255, 240, 210), 120)
    ellipse(512, 736, 224, 200, (255, 226, 188))         # cream belly patch
    ellipse(452, 668, 120, 92, (255, 244, 220), 150)     # belly highlight
    for by in (600, 676, 752):                      # straining buttons
        ellipse(512, by, 15, 15, DARK)
        ellipse(507, by - 5, 5, 5, (255, 255, 255), 220)
    line(724, 640, 792, 606, 5, CREAM)                   # popped button thread
    ellipse(812, 598, 17, 17, DARK)                      # button in flight
    for mx, my in ((764, 570), (778, 600), (758, 630)):
        line(mx - 34, my, mx, my - 8, 6, CREAM, 200)     # motion ticks
    # ears
    rellipse(300, 398, 72, 162, 18, BROWN)
    rellipse(724, 398, 72, 162, -18, BROWN)
    rellipse(312, 420, 40, 118, 18, GOLD_D)
    rellipse(712, 420, 40, 118, -18, GOLD_D)
    # head - big, golden, filling the frame
    ellipse(512, 402, 228, 202, GOLD_D)
    ellipse(512, 392, 220, 196, GOLD)
    ellipse(430, 300, 110, 66, (250, 196, 110), 160)     # forehead light
    # slipped Santa hat
    poly([(580, 226), (758, 164), (724, 262), (606, 272)], RED)
    rellipse(664, 248, 92, 30, -20, (255, 252, 246))
    ellipse(768, 168, 38, 38, (255, 252, 246))
    ellipse(754, 154, 14, 14, (255, 255, 255))
    # muzzle
    ellipse(512, 492, 132, 88, (255, 232, 196))
    ellipse(512, 462, 48, 32, DARK)                      # nose
    ellipse(494, 450, 15, 9, (255, 255, 255), 200)
    arc(512, 492, 44, 34, 15, 80, 7, DARK)               # tiny innocent smile
    arc(512, 492, 44, 34, 100, 165, 7, DARK)
    ellipse(512, 540, 26, 14, PINK)                      # tongue tip, caught
    # side-eye: pupils hard left and up, brows raised to the ceiling
    for ex in (424, 600):
        ellipse(ex, 378, 42, 50, (255, 255, 255))
        ellipse(ex - 20, 362, 20, 24, DARK)
        ellipse(ex - 27, 352, 7, 7, (255, 255, 255))
        arc(ex, 322, 46, 26, 200, 335, 10, BROWN)
    ellipse(352, 470, 40, 24, PINK, 130)                 # blush
    ellipse(672, 470, 40, 24, PINK, 130)
    line(268, 660, 198, 486, 78, GOLD)
    line(756, 660, 826, 486, 78, GOLD)
    line(238, 566, 214, 516, 88, RED)
    line(786, 566, 810, 516, 88, RED)
    # surrender paws, pads to the viewer
    for px_, flip in ((188, 1), (836, -1)):
        ellipse(px_, 424, 62, 72, GOLD)
        ellipse(px_, 440, 34, 40, (255, 226, 188))
        for tx in (-38, 0, 38):
            ellipse(px_ + tx, 366, 17, 22, GOLD)
            ellipse(px_ + tx, 368, 9, 12, PINK)
        ellipse(px_, 448, 20, 24, PINK)


def table():
    rect(0, 756, W, 268, (255, 248, 232))
    for xx in range(0, W, 96):                           # tablecloth checks
        rect(xx, 756, 30, 268, RED, 90)
    rect(0, 756, W, 16, (226, 204, 170))
    rect(0, 772, W, 8, RED)
    # the empty platter - the crime scene, centre stage
    ellipse(512, 856, 318, 84, SILVER_D)
    ellipse(512, 846, 318, 84, SILVER)
    ellipse(512, 846, 258, 62, (226, 233, 240))
    ellipse(512, 846, 258, 62, (255, 255, 255), 60)
    # one big licked-clean bone left in the middle of the empty platter
    line(420, 852, 604, 826, 26, (240, 222, 188))
    for bx, by in ((412, 838), (414, 866), (612, 812), (614, 840)):
        ellipse(bx, by, 24, 24, (240, 222, 188))
    arc(512, 846, 210, 48, 15, 120, 9, (255, 255, 255), 170)  # licked shine
    arc(512, 846, 160, 36, 200, 300, 7, (255, 255, 255), 130)
    # fork and knife flanking the platter, dinner formally ruined
    line(150, 790, 196, 884, 12, SILVER_D)
    for fx in (-14, 0, 14):
        line(150 + fx, 790, 142 + fx, 756, 7, SILVER_D)
    line(884, 786, 842, 882, 13, SILVER_D)
    poly([(884, 786), (910, 742), (896, 800)], SILVER)
    for gx, gy in ((580, 852), (612, 836), (560, 866), (640, 856)):
        ellipse(gx, gy, 11, 11, (70, 170, 70))           # stray peas
    for sx, sy, sr in ((470, 868, 20), (512, 880, 14), (660, 830, 12)):
        ellipse(sx, sy, sr, sr // 2, (178, 24, 52), 220)  # cranberry splats
    # overturned bowl + pea spill, left
    poly([(66, 880), (86, 812), (196, 812), (216, 880)], (30, 150, 170))
    ellipse(141, 880, 76, 18, (22, 116, 134))
    for gx, gy in ((250, 892), (286, 908), (228, 918), (322, 892), (262, 940)):
        ellipse(gx, gy, 12, 12, (70, 170, 70))
        ellipse(gx - 4, gy - 4, 4, 4, (200, 255, 200))
    # broken plate shards + tipped candle, right
    poly([(796, 896), (880, 862), (896, 908)], (255, 255, 255))
    poly([(852, 924), (940, 900), (928, 946)], (240, 244, 248))
    poly([(806, 934), (866, 918), (852, 956)], (255, 255, 255))
    rellipse(912, 824, 58, 20, -32, (255, 226, 160))
    ellipse(958, 796, 12, 12, DARK)
    # pawprint trail across the cloth, platter to edge
    for tx, ty, flip in ((300, 962, 1), (392, 986, -1), (668, 966, -1),
                         (756, 990, 1)):
        ellipse(tx, ty, 22, 16, BROWN, 200)
        for dx in (-20, 0, 20):
            ellipse(tx + dx, ty - 22, 8, 10, BROWN, 200)
    # sparkles of fake innocence
    for sx, sy in ((252, 250), (788, 300), (180, 600), (852, 620)):
        star(sx, sy, 20, (255, 236, 150))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = (y * W + x) * 3
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) // 4
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) // 4
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) // 4
    return out


def write_png(path, rgb):
    raw = b''.join(b'\x00' + bytes(rgb[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data
                + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def validate(path, rgb, size):
    assert size <= 1048576, f'PNG {size} bytes over 1 MiB gate'
    with open(path, 'rb') as f:
        head = f.read(24)
    assert head[:8] == b'\x89PNG\r\n\x1a\n'
    w, h = struct.unpack('>II', head[16:24])
    assert (w, h) == (1024, 1024), f'dimensions {w}x{h}'
    saturated = sum(1 for i in range(0, len(rgb), 3 * 7)
                    if max(rgb[i:i + 3]) - min(rgb[i:i + 3]) > 80)
    frac = saturated / (len(rgb) // 21)
    assert frac > 0.30, f'saturated fraction {frac:.2f} too pale'
    print(f'PASS {path}: {w}x{h}, {size} bytes, saturated {frac:.2f}')


def main():
    background()
    dog()
    table()
    banner()
    rgb = downsample()
    out = os.environ.get('OUTPUT_PATH', '/output/entry.png')
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        size = write_png(out, rgb)
    except OSError:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           'entry.png')
        size = write_png(out, rgb)
    validate(out, rgb, size)


if __name__ == '__main__':
    main()
