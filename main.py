#!/usr/bin/env python3
"""One image: a dog pretending it never touched the sofa cushion.

A flat, warm living-room illustration drawn procedurally with nothing but
the Python standard library. The golden retriever sits with its back to
the viewer, radiating innocence, while white cushion fluff clings to its
back and tail and a torn cushion bursts on the sofa behind it.

Writes a 1024x1024 PNG to /output/entry.png.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# Warm room, teal sofa, golden dog, white fluff: the palette is chosen so
# the dog and the evidence on its back read clearly even as a thumbnail.
WALL = (246, 220, 188)
WALL_SHADE = (238, 205, 168)
FLOOR = (176, 122, 74)
FLOOR_DARK = (150, 100, 58)
SKY = (191, 227, 234)
SUN = (250, 205, 92)
FRAME = (122, 82, 52)
SOFA = (37, 102, 95)
SOFA_LIGHT = (52, 128, 118)
SOFA_DARK = (27, 78, 72)
PILLOW = (232, 178, 76)
CREAM = (250, 240, 220)
FLUFF = (255, 252, 246)
FLUFF_SHADE = (226, 218, 205)
TEAR = (74, 52, 40)
RUG = (196, 96, 66)
RUG_RING = (232, 178, 120)
DOG = (227, 163, 79)
DOG_LIGHT = (242, 190, 110)
DOG_DARK = (196, 127, 51)
DOG_OUTLINE = (146, 90, 38)
PAW = (250, 226, 184)


class Canvas:
    """A tiny RGB raster with flat-shape primitives."""

    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.pixels = bytearray(background * (width * height))

    def set_pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            index = (y * self.width + x) * 3
            self.pixels[index:index + 3] = bytes(color)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.height, y1)):
            start = (y * self.width + max(0, x0)) * 3
            end = (y * self.width + min(self.width, x1)) * 3
            self.pixels[start:end] = bytes(color) * ((end - start) // 3)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(cy - ry, cy + ry + 1):
            if not 0 <= y < self.height:
                continue
            t = (y - cy) / ry
            half = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
            self.rect(cx - half, y, cx + half + 1, y + 1, color)

    def circle(self, cx, cy, radius, color):
        self.ellipse(cx, cy, radius, radius, color)

    def rounded_rect(self, x0, y0, x1, y1, radius, color):
        self.rect(x0 + radius, y0, x1 - radius, y1, color)
        self.rect(x0, y0 + radius, x1, y1 - radius, color)
        for cx, cy in ((x0 + radius, y0 + radius), (x1 - radius, y0 + radius),
                       (x0 + radius, y1 - radius), (x1 - radius, y1 - radius)):
            self.circle(cx, cy, radius, color)

    def polygon(self, points, color):
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(self.height, max(ys) + 1)):
            crossings = []
            for i, (x_a, y_a) in enumerate(points):
                x_b, y_b = points[(i + 1) % len(points)]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    crossings.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            crossings.sort()
            for i in range(0, len(crossings) - 1, 2):
                self.rect(int(crossings[i]), y, int(crossings[i + 1]) + 1,
                          y + 1, color)

    def thick_line(self, points, radius, color):
        for (x_a, y_a), (x_b, y_b) in zip(points, points[1:]):
            steps = max(1, int(math.hypot(x_b - x_a, y_b - y_a)))
            for step in range(steps + 1):
                t = step / steps
                self.circle(int(x_a + (x_b - x_a) * t),
                            int(y_a + (y_b - y_a) * t), radius, color)

    def fluff(self, cx, cy, scale=1.0):
        """A puff of cushion stuffing: shaded base, bright overlapping lobes."""
        lobes = ((0, 6, 26), (-24, 2, 19), (24, 2, 19), (-12, -12, 18),
                 (13, -13, 17), (0, -20, 15))
        for dx, dy, radius in lobes:
            self.circle(cx + int(dx * scale), cy + int((dy + 5) * scale),
                        max(3, int(radius * scale)), FLUFF_SHADE)
        for dx, dy, radius in lobes:
            self.circle(cx + int(dx * scale), cy + int(dy * scale),
                        max(3, int(radius * scale)), FLUFF)


def encode_png(canvas):
    """Encode the canvas as a PNG using only zlib and struct."""
    raw = bytearray()
    row_bytes = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)
        raw.extend(canvas.pixels[y * row_bytes:(y + 1) * row_bytes])

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", canvas.width, canvas.height,
                         8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def draw_room(c):
    c.rect(0, 0, WIDTH, 705, WALL)
    c.rect(0, 640, WIDTH, 705, WALL_SHADE)
    c.rect(0, 705, WIDTH, HEIGHT, FLOOR)
    for y in (760, 830, 905, 975):
        c.rect(0, y, WIDTH, y + 5, FLOOR_DARK)
    for x in (150, 430, 720):
        c.rect(x, 705, x + 5, 760, FLOOR_DARK)
        c.rect(x + 190, 830, x + 195, 905, FLOOR_DARK)

    # Window with morning light on the left.
    c.rounded_rect(66, 84, 308, 428, 14, FRAME)
    c.rect(84, 102, 290, 410, SKY)
    c.circle(238, 168, 42, SUN)
    c.ellipse(140, 330, 95, 62, (150, 205, 160))
    c.ellipse(258, 352, 80, 52, (120, 190, 140))
    c.rect(180, 102, 194, 410, FRAME)
    c.rect(84, 248, 290, 262, FRAME)
    c.polygon([(66, 84), (128, 84), (104, 428), (66, 428)], (214, 110, 84))
    c.polygon([(308, 84), (250, 84), (274, 428), (308, 428)], (214, 110, 84))

    # Framed picture on the right.
    c.rounded_rect(726, 96, 956, 312, 10, FRAME)
    c.rect(744, 114, 938, 294, (250, 240, 220))
    c.circle(884, 162, 28, SUN)
    c.polygon([(744, 294), (820, 190), (884, 294)], SOFA_LIGHT)
    c.polygon([(824, 294), (884, 214), (938, 294)], SOFA)

    # Rug the dog has chosen for its alibi.
    c.ellipse(512, 872, 398, 132, RUG)
    c.ellipse(512, 872, 340, 104, RUG_RING)
    c.ellipse(512, 872, 282, 80, RUG)


def draw_sofa(c):
    # Back, seat cushions, and arms of a deep teal sofa.
    c.rounded_rect(196, 372, 848, 640, 56, SOFA_DARK)
    c.rounded_rect(216, 388, 828, 622, 48, SOFA)
    c.rect(516, 400, 528, 610, SOFA_DARK)
    c.rounded_rect(232, 566, 512, 688, 30, SOFA_LIGHT)
    c.rounded_rect(532, 566, 812, 688, 30, SOFA_LIGHT)
    c.rounded_rect(148, 470, 268, 724, 48, SOFA)
    c.rounded_rect(776, 470, 896, 724, 48, SOFA)
    c.rounded_rect(168, 492, 248, 700, 36, SOFA_LIGHT)
    c.rounded_rect(796, 492, 876, 700, 36, SOFA_LIGHT)
    c.rect(216, 716, 240, 762, FRAME)
    c.rect(804, 716, 828, 762, FRAME)

    # The innocent mustard pillow, untouched on the left.
    c.polygon([(286, 452), (424, 428), (448, 566), (310, 590)], PILLOW)
    c.polygon([(306, 472), (406, 454), (424, 546), (324, 564)],
              (240, 196, 96))

    # The victim: a cream cushion torn open on the right, stuffing escaping.
    # It sits high and right so the tear stays visible past the dog's head.
    c.polygon([(652, 428), (788, 412), (806, 552), (672, 570)], CREAM)
    c.polygon([(672, 448), (768, 434), (784, 532), (690, 548)],
              (255, 248, 232))
    tear = [(706, 478), (734, 458), (744, 484), (770, 470), (764, 502),
            (784, 516), (750, 522), (740, 546), (722, 522), (690, 530),
            (704, 504), (684, 492)]
    c.polygon(tear, TEAR)
    c.fluff(738, 500, 1.2)
    c.fluff(688, 462, 0.75)
    c.fluff(792, 536, 0.8)
    c.fluff(752, 572, 0.65)

    # Stuffing still in the air around the scene of the crime.
    for cx, cy, scale in ((596, 428, 0.55), (792, 438, 0.6),
                          (828, 520, 0.5), (612, 596, 0.5),
                          (700, 640, 0.55), (560, 500, 0.42)):
        c.fluff(cx, cy, scale)


def draw_dog(c):
    # Soft shadow, then the dog from behind: big, golden, and blameless.
    c.ellipse(522, 952, 252, 52, (168, 78, 54))

    # Tail curling out to the right, with evidence stuck to it.
    c.thick_line([(648, 880), (742, 906), (818, 876), (852, 812)],
                 34, DOG_OUTLINE)
    c.thick_line([(648, 876), (740, 900), (812, 872), (846, 810)],
                 27, DOG_LIGHT)

    # Haunches and hind paws planted wide in a sit.
    c.ellipse(348, 858, 104, 118, DOG_OUTLINE)
    c.ellipse(676, 858, 104, 118, DOG_OUTLINE)
    c.ellipse(352, 852, 94, 108, DOG)
    c.ellipse(672, 852, 94, 108, DOG)
    c.ellipse(318, 956, 66, 30, PAW)
    c.ellipse(706, 956, 66, 30, PAW)
    for x in (296, 322, 684, 710):
        c.thick_line([(x, 940), (x, 962)], 4, DOG_DARK)

    # Body: a broad golden back tapering up to the shoulders.
    c.ellipse(512, 742, 196, 232, DOG_OUTLINE)
    c.ellipse(512, 736, 186, 224, DOG)
    c.ellipse(512, 716, 128, 176, DOG_LIGHT)
    c.polygon([(392, 612), (632, 612), (596, 540), (428, 540)], DOG)

    # Head from behind, tilted a fraction — the picture of innocence.
    c.ellipse(404, 512, 58, 118, DOG_OUTLINE)
    c.ellipse(620, 512, 58, 118, DOG_OUTLINE)
    c.ellipse(408, 508, 48, 108, DOG_DARK)
    c.ellipse(616, 508, 48, 108, DOG_DARK)
    c.circle(512, 478, 140, DOG_OUTLINE)
    c.circle(512, 472, 131, DOG)
    c.ellipse(512, 438, 92, 78, DOG_LIGHT)
    # A soft tuft on top of the head, kept low so the silhouette stays dog.
    c.ellipse(512, 352, 52, 24, DOG)

    # The evidence: white fluff clinging to back, shoulder, and tail.
    c.fluff(512, 700, 1.25)
    c.fluff(428, 796, 0.95)
    c.fluff(600, 812, 0.85)
    c.fluff(560, 606, 0.7)
    c.fluff(824, 852, 0.9)
    c.fluff(742, 902, 0.65)


def draw_trail(c):
    # A dotted trail of stuffing leads from the sofa straight to the dog.
    for cx, cy, scale in ((664, 712, 0.55), (612, 756, 0.48),
                          (700, 790, 0.42), (356, 742, 0.45),
                          (300, 800, 0.5), (770, 716, 0.45),
                          (238, 884, 0.55), (806, 946, 0.5)):
        c.fluff(cx, cy, scale)


def render():
    canvas = Canvas(WIDTH, HEIGHT, WALL)
    draw_room(canvas)
    draw_sofa(canvas)
    draw_dog(canvas)
    draw_trail(canvas)
    return canvas


def main() -> None:
    output_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, "entry.png")
    with open(path, "wb") as handle:
        handle.write(encode_png(render()))


if __name__ == "__main__":
    main()
