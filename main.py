#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A flat-shape scene drawn with a small stdlib rasterizer (supersampled 2x,
box-downscaled) and written as a PNG. The gag: a haloed cat sits in perfect
innocence while the escaped blue bird perches on its tilted halo, beside the
open, empty cage with the gold key still turned in the lock and a trail of
blue feathers leading straight to the cat.
"""
import math
import os
import struct
import zlib

SS = 2            # supersample factor
FINAL_SIZE = 1024  # final image is 1024x1024
W = FINAL_SIZE * SS  # render size


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def span(self, y, x0, x1, color, alpha=1.0):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(self.w - 1, int(round(x1)))
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            r, g, b = color
            ia = 1.0 - alpha
            for i in range(base, base + n * 3, 3):
                self.px[i] = int(r * alpha + self.px[i] * ia)
                self.px[i + 1] = int(g * alpha + self.px[i + 1] * ia)
                self.px[i + 2] = int(b * alpha + self.px[i + 2] * ia)

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self.span(y, x0 * SS, x1 * SS, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cy, ry, cx, rx = cy * SS, ry * SS, cx * SS, rx * SS
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], color, alpha)

    def stamp(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist * SS / max(1.0, width * SS * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.stamp(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                       width / 2, color, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, alpha=1.0, rot=0.0):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) * SS / 6))
        cr, sr = math.cos(rot), math.sin(rot)
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            self.stamp(cx + ex * cr - ey * sr, cy + ex * sr + ey * cr,
                       width / 2, color, alpha)

    def curve(self, pts, width, color, alpha=1.0):
        # Catmull-Rom through pts, stamped as a thick stroke.
        p = [pts[0]] + list(pts) + [pts[-1]]
        for i in range(len(p) - 3):
            for j in range(25):
                t = j / 25
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p[i + 1][0]) + (-p[i][0] + p[i + 2][0]) * t +
                           (2 * p[i][0] - 5 * p[i + 1][0] + 4 * p[i + 2][0] - p[i + 3][0]) * t2 +
                           (-p[i][0] + 3 * p[i + 1][0] - 3 * p[i + 2][0] + p[i + 3][0]) * t3)
                y = 0.5 * ((2 * p[i + 1][1]) + (-p[i][1] + p[i + 2][1]) * t +
                           (2 * p[i][1] - 5 * p[i + 1][1] + 4 * p[i + 2][1] - p[i + 3][1]) * t2 +
                           (-p[i][1] + 3 * p[i + 1][1] - 3 * p[i + 2][1] + p[i + 3][1]) * t3)
                self.stamp(x, y, width / 2, color, alpha)

    def gradient_wall(self, y1, top, bottom):
        for y in range(int(y1 * SS) + 1):
            t = y / (y1 * SS)
            color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self.span(y, 0, self.w - 1, color)


# Palette
CREAM_TOP = (250, 238, 210)
CREAM_BOT = (243, 216, 170)
FLOOR = (185, 122, 78)
FLOOR_DARK = (158, 100, 60)
RUG = (226, 114, 91)
RUG_IN = (238, 150, 120)
CAT = (242, 152, 62)
CAT_DARK = (196, 104, 36)
CAT_CREAM = (255, 228, 196)
INK = (64, 42, 32)
PINK = (232, 116, 138)
GOLD = (250, 196, 44)
GOLD_DARK = (222, 158, 24)
TEAL = (38, 110, 118)
TEAL_DARK = (26, 82, 90)
TEAL_LITE = (84, 158, 164)
BIRD = (66, 166, 230)
BIRD_DARK = (40, 124, 192)
BIRD_BELLY = (205, 238, 252)
SHADOW = (120, 78, 48)


def feather(c, cx, cy, size, angle, color=BIRD):
    cr, sr = math.cos(angle), math.sin(angle)
    pts = []
    for t in range(21):
        a = t / 20 * math.pi
        ex, ey = size * math.cos(a), size * 0.36 * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    for t in range(20, -1, -1):
        a = t / 20 * math.pi
        ex, ey = size * math.cos(a), -size * 0.36 * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    c.polygon(pts, color)
    c.line(cx - size * cr, cy - size * sr, cx + size * cr, cy + size * sr,
           max(2.5, size * 0.09), BIRD_DARK)


def draw_cat(c, cx):
    # Body and chest.
    c.ellipse(cx, 735, 168, 180, CAT)
    c.ellipse(cx, 775, 96, 140, CAT_CREAM)
    # Haunches and feet.
    c.ellipse(cx - 128, 845, 72, 62, CAT)
    c.ellipse(cx + 128, 845, 72, 62, CAT)
    c.ellipse(cx - 92, 898, 62, 30, CAT)
    c.ellipse(cx + 92, 898, 62, 30, CAT)
    for fx in (cx - 108, cx - 82, cx + 82, cx + 108):
        c.line(fx, 884, fx, 906, 6, CAT_DARK)
    # Front legs pressed together in perfect innocence.
    c.rect(cx - 62, 720, cx - 6, 892, CAT)
    c.rect(cx + 6, 720, cx + 62, 892, CAT)
    c.ellipse(cx - 34, 720, 28, 26, CAT)
    c.ellipse(cx + 34, 720, 28, 26, CAT)
    c.ellipse(cx - 34, 892, 34, 24, CAT)
    c.ellipse(cx + 34, 892, 34, 24, CAT)
    c.line(cx, 730, cx, 884, 7, CAT_DARK)
    # Tail curled around the front, striped, tip flicking up at the side.
    c.curve([(cx + 168, 792), (cx + 238, 848), (cx + 196, 910),
             (cx + 60, 928), (cx - 84, 924)], 44, CAT)
    for tx, ty in [(cx + 222, 868), (cx + 168, 904), (cx + 84, 920)]:
        c.line(tx, ty - 19, tx + 6, ty + 19, 13, CAT_DARK)
    # Ears.
    c.polygon([(cx - 138, 408), (cx - 168, 262), (cx - 40, 330)], CAT)
    c.polygon([(cx + 138, 408), (cx + 168, 262), (cx + 40, 330)], CAT)
    c.polygon([(cx - 128, 382), (cx - 144, 300), (cx - 66, 342)], (255, 182, 182))
    c.polygon([(cx + 128, 382), (cx + 144, 300), (cx + 66, 342)], (255, 182, 182))
    # Head.
    c.ellipse(cx, 478, 172, 150, CAT)
    for dx in (-58, 0, 58):
        c.line(cx + dx, 342, cx + dx, 392, 15, CAT_DARK)
    c.ellipse(cx - 150, 520, 34, 20, (248, 170, 120))   # blush
    c.ellipse(cx + 150, 520, 34, 20, (248, 170, 120))
    # Muzzle, nose, smug little mouth.
    c.ellipse(cx, 552, 82, 52, CAT_CREAM)
    c.polygon([(cx - 19, 528), (cx + 19, 528), (cx, 552)], PINK)
    c.arc(cx - 24, 548, 24, 20, 0.15 * math.pi, 0.95 * math.pi, 8, INK)
    c.arc(cx + 24, 548, 24, 20, 0.05 * math.pi, 0.85 * math.pi, 8, INK)
    # Eyes serenely closed.
    c.arc(cx - 82, 462, 40, 30, 0.08 * math.pi, 0.92 * math.pi, 13, INK)
    c.arc(cx + 82, 462, 40, 30, 0.08 * math.pi, 0.92 * math.pi, 13, INK)
    # Whiskers.
    for dy, tilt in [(532, -14), (556, 4), (578, 20)]:
        c.line(cx - 72, dy, cx - 205, dy + tilt, 6, (140, 104, 78))
        c.line(cx + 72, dy, cx + 172, dy + tilt, 6, (140, 104, 78))
    # One blue feather stuck to the cheek.
    feather(c, cx + 142, 516, 30, -0.65)


def draw_bird(c, cx, cy):
    # Perched on the halo, looking down at its accomplice.
    c.polygon([(cx - 58, cy + 8), (cx - 128, cy - 26), (cx - 118, cy + 34),
               (cx - 52, cy + 34)], BIRD_DARK)                    # tail
    c.ellipse(cx, cy, 66, 52, BIRD)                               # body
    c.ellipse(cx + 16, cy + 20, 42, 32, BIRD_BELLY)               # belly
    c.ellipse(cx - 8, cy - 2, 44, 30, BIRD_DARK)                  # wing
    c.arc(cx - 8, cy - 2, 30, 19, 0.1 * math.pi, 0.9 * math.pi, 6, BIRD)
    c.ellipse(cx + 58, cy - 44, 40, 38, BIRD)                     # head
    c.polygon([(cx + 38, cy - 78), (cx + 52, cy - 112), (cx + 66, cy - 76)], BIRD_DARK)
    c.polygon([(cx + 92, cy - 52), (cx + 132, cy - 38), (cx + 92, cy - 24)],
              (250, 180, 40))                                     # beak
    c.ellipse(cx + 66, cy - 52, 8, 10, INK)                       # eye
    c.stamp(cx + 69, cy - 56, 3, (255, 255, 255))
    c.ellipse(cx + 44, cy - 30, 14, 10, (150, 205, 245))          # cheek
    for fx in (cx - 14, cx + 22):                                 # feet on halo
        c.line(fx, cy + 46, fx, cy + 66, 7, (250, 180, 40))
        c.line(fx - 12, cy + 68, fx + 14, cy + 68, 7, (250, 180, 40))


def draw_cage(c):
    x0, x1, top, base = 706, 966, 196, 716
    cx = (x0 + x1) / 2
    # Stand.
    c.line(cx, base + 26, cx, 884, 16, TEAL_DARK)
    c.line(cx - 96, 900, cx + 96, 900, 16, TEAL_DARK)
    c.line(cx, 850, cx - 84, 898, 12, TEAL_DARK)
    c.line(cx, 850, cx + 84, 898, 12, TEAL_DARK)
    # Empty perch, knocked askew.
    c.line(cx - 92, 462, cx + 92, 442, 15, (196, 140, 84))
    # Dome and vertical bars.
    for i in range(13):
        bx = x0 + 14 + i * (x1 - x0 - 28) / 12
        t = (bx - cx) / ((x1 - x0) / 2)
        by = top + 118 * (1 - math.sqrt(max(0.0, 1 - t * t)))
        c.line(bx, by, bx, base, 8, TEAL)
    c.arc(cx, top + 118, (x1 - x0) / 2, 118, math.pi, 2 * math.pi, 13, TEAL_DARK)
    for ry in (392, 556):
        c.line(x0, ry, x1, ry, 9, TEAL)
    c.line(x0, top + 118, x0, base, 13, TEAL_DARK)
    c.line(x1, top + 118, x1, base, 13, TEAL_DARK)
    # Finial ring.
    c.arc(cx, top - 26, 24, 24, 0, 2 * math.pi, 10, GOLD_DARK)
    c.stamp(cx, top + 2, 13, GOLD)
    # Base tray.
    c.rect(x0 - 16, base, x1 + 16, base + 34, TEAL_DARK)
    c.rect(x0 - 16, base, x1 + 16, base + 12, TEAL_LITE)
    # The door, swung wide open toward the cat.
    hinge_x, door_w, dy0, dy1 = x0 + 6, 124, 420, 648
    skew = 62
    door = [(hinge_x, dy0), (hinge_x - door_w, dy0 + skew),
            (hinge_x - door_w, dy1 + skew), (hinge_x, dy1)]
    c.polygon(door, (255, 246, 224), alpha=0.55)
    for i in range(5):
        t = i / 4
        c.line(hinge_x - door_w * t, dy0 + skew * t,
               hinge_x - door_w * t, dy1 + skew * t, 8, TEAL)
    c.line(door[0][0], door[0][1], door[1][0], door[1][1], 11, TEAL_DARK)
    c.line(door[1][0], door[1][1], door[2][0], door[2][1], 11, TEAL_DARK)
    c.line(door[2][0], door[2][1], door[3][0], door[3][1], 11, TEAL_DARK)
    c.line(door[3][0], door[3][1], door[0][0], door[0][1], 11, TEAL_DARK)
    mid_y = (dy0 + dy1) / 2 + skew
    c.line(hinge_x, (dy0 + dy1) / 2, hinge_x - door_w, mid_y, 9, TEAL)
    # Gold key still turned in the lock.
    kx, ky = hinge_x - door_w - 6, mid_y
    c.arc(kx - 34, ky, 24, 24, 0, 2 * math.pi, 11, GOLD_DARK)
    c.line(kx - 12, ky, kx + 44, ky, 13, GOLD)
    c.line(kx + 30, ky, kx + 30, ky + 26, 11, GOLD)
    c.line(kx + 44, ky, kx + 44, ky + 20, 11, GOLD)


def render():
    c = Canvas(W, W)
    c.gradient_wall(792, CREAM_TOP, CREAM_BOT)
    # A crooked framed fish picture: the cat has been here before.
    c.polygon([(66, 300), (196, 282), (206, 402), (76, 420)], (150, 100, 60))
    c.polygon([(80, 310), (186, 296), (194, 392), (88, 406)], (214, 238, 244))
    c.ellipse(132, 352, 40, 20, (96, 178, 205))
    c.polygon([(168, 352), (192, 334), (192, 370)], (70, 150, 185))
    c.stamp(112, 346, 5, INK)
    c.rect(0, 752, 1024, 792, (255, 246, 226))          # baseboard
    c.rect(0, 792, 1024, 1024, FLOOR)
    for fy in (852, 918, 978):
        c.line(0, fy, 1024, fy, 6, FLOOR_DARK)
    for fx, fy in [(180, 884), (560, 950), (880, 884), (330, 1000)]:
        c.arc(fx, fy, 22, 8, 0, 2 * math.pi, 5, FLOOR_DARK)
    # Rug under the cat.
    c.ellipse(352, 902, 338, 98, RUG)
    c.arc(352, 902, 300, 80, 0, 2 * math.pi, 10, RUG_IN)
    c.arc(352, 902, 238, 58, 0, 2 * math.pi, 8, (255, 214, 180))
    # Soft shadow under the cage stand.
    c.ellipse(836, 912, 170, 30, SHADOW, alpha=0.18)

    draw_cage(c)
    draw_cat(c, 352)

    # Halo, tilted under the bird's weight.
    c.arc(352, 272, 118, 30, 0, 2 * math.pi, 17, GOLD, rot=-0.10)
    c.arc(352, 272, 118, 30, 0.15 * math.pi, 0.75 * math.pi, 7,
          (255, 226, 130), rot=-0.10)
    draw_bird(c, 292, 196)

    # Feather trail: cage door -> halo, the escape route.
    feather(c, 640, 430, 34, -0.7)
    feather(c, 566, 372, 30, -0.5)
    feather(c, 500, 322, 27, -0.35)
    feather(c, 446, 282, 24, -0.2)
    feather(c, 700, 520, 30, 0.5)
    return c


def downscale(c):
    out = bytearray(1024 * 1024 * 3)
    src, w = c.px, c.w
    for y in range(1024):
        r0 = (2 * y) * w * 3
        r1 = (2 * y + 1) * w * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
    return out


def write_png(path, rgb, size=FINAL_SIZE):
    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downscale(render()))


if __name__ == "__main__":
    main()
