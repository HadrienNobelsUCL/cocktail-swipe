"""Generates the app icons (pink-purple gradient with a white cocktail glass). Stdlib only."""
import os, struct, zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app")


def png(size):
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            u, v = x / size, y / size
            r, g, b = int(255 - 132 * v), int(77 - 30 * v), int(109 + 138 * v)
            # glass: triangle bowl, stem, base
            bowl = 0.2 <= v <= 0.52 and abs(u - 0.5) <= 0.3 * (0.52 - v) / 0.32
            stem = 0.52 < v <= 0.78 and abs(u - 0.5) <= 0.02
            base = 0.78 < v <= 0.82 and abs(u - 0.5) <= 0.13
            if bowl or stem or base:
                r, g, b = 255, 255, 255
            row += bytes((r, g, b))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


for s in (192, 512):
    with open(os.path.join(OUT, f"icon-{s}.png"), "wb") as f:
        f.write(png(s))
print("icons written")
