"""Generates web/icons/icon-{192,512}.png (black bg, teal equalizer bars) with stdlib only."""
import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "web" / "icons"


def png(size: int) -> bytes:
    bars = [0.45, 0.75, 0.55, 0.9]
    bw, gap = size * 0.11, size * 0.06
    total = len(bars) * bw + (len(bars) - 1) * gap
    x0, base = (size - total) / 2, size * 0.75
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            c = (0, 0, 0)
            for i, h in enumerate(bars):
                bx = x0 + i * (bw + gap)
                if bx <= x < bx + bw and base - h * size * 0.5 <= y < base:
                    c = (45, 212, 191) if i % 2 == 0 else (251, 191, 36)
            row += bytes(c)
        rows.append(bytes(row))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (192, 512):
        (OUT / f"icon-{s}.png").write_bytes(png(s))
    print("ok")
