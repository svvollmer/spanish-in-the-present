#!/usr/bin/env python3
"""Generate the home-screen icons.

    python3 tools/build_icons.py

No Pillow, no ImageMagick, no dependency at all: the icon is flat geometry, so it is drawn
straight into a pixel buffer and written with a ~20-line PNG encoder. That keeps the icons
reproducible from source on any machine, which a committed binary from someone's design tool
would not be.

The mark is the book itself: an ink-blue field, a paper page, one ochre rule and two lines of
text. Colours are the site's own tokens. Drawn full-bleed and square on purpose — iOS and
Android apply their own corner mask, so rounding it here would show a dark halo behind theirs.
Everything that matters sits inside the middle 80%, which is the maskable safe zone.
"""

import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INK = (0x1d, 0x2a, 0x44)
PAPER = (0xf3, 0xf4, 0xf1)
OCHRE = (0xb8, 0x86, 0x2b)
RULE = (0xc9, 0xcc, 0xc4)

# (x0, y0, x1, y1, colour) in unit coordinates, painted in order.
SHAPES = [
    (0.00, 0.00, 1.00, 1.00, INK),      # field
    (0.18, 0.13, 0.82, 0.87, PAPER),    # the page
    (0.26, 0.40, 0.74, 0.437, OCHRE),   # the structural rule
    (0.26, 0.55, 0.66, 0.578, RULE),    # a line of text
    (0.26, 0.65, 0.57, 0.678, RULE),    # a shorter one
]

SS = 4  # supersampling factor, for clean edges without a graphics library


def render(size):
    """Return `size` rows of (r, g, b), supersampled then averaged."""
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            r = g = b = 0
            for sy in range(SS):
                fy = (y + (sy + 0.5) / SS) / size
                for sx in range(SS):
                    fx = (x + (sx + 0.5) / SS) / size
                    c = INK
                    for x0, y0, x1, y1, col in SHAPES:
                        if x0 <= fx < x1 and y0 <= fy < y1:
                            c = col
                    r += c[0]; g += c[1]; b += c[2]
            n = SS * SS
            row.append((r // n, g // n, b // n))
        rows.append(row)
    return rows


def write_png(path, rows):
    size = len(rows)
    raw = b"".join(b"\x00" + bytes(v for px in row for v in px) for row in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    # 180 for iOS apple-touch-icon; 192 and 512 are what the web app manifest asks for.
    for size in (180, 192, 512):
        path = os.path.join(ROOT, "icon-%d.png" % size)
        n = write_png(path, render(size))
        print("  icon-%d.png  %5.1f KB" % (size, n / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
