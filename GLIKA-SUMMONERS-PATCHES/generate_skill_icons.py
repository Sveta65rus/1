#!/usr/bin/env python3
"""Original GLIKA Matrix skill icons. No third-party game art."""
from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parent / "UiArt"
SIZE = 256


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return low if value < low else high if value > high else value


def write_png(path: Path, width: int, height: int, pixels: bytes) -> None:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + pixels[y * width * 4:(y + 1) * width * 4] for y in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    )


def glow(distance: float, radius: float, power: float = 1.6) -> float:
    if distance >= radius:
        return 0.0
    t = 1.0 - distance / radius
    return t ** power


def plate(u: float, v: float) -> tuple[float, float, float, float]:
    ax, ay = abs(u), abs(v)
    edge = max(ax, ay)
    rim = glow(abs(edge - 0.86), 0.08, 1.3) if edge < 0.96 else 0.0
    fill = 0.18 if edge < 0.84 else 0.0
    return 0.02, 0.18 + rim * 0.7, 0.08, clamp(fill + rim)


def mix(dst, src):
    sr, sg, sb, sa = src
    dr, dg, db, da = dst
    out_a = sa + da * (1.0 - sa)
    if out_a <= 0.0:
        return 0.0, 0.0, 0.0, 0.0
    return (
        (sr * sa + dr * da * (1.0 - sa)) / out_a,
        (sg * sa + dg * da * (1.0 - sa)) / out_a,
        (sb * sa + db * da * (1.0 - sa)) / out_a,
        out_a,
    )


def neon(amount: float, color: tuple[float, float, float]) -> tuple[float, float, float, float]:
    a = clamp(amount)
    return color[0], color[1], color[2], a


def slash_mark(u: float, v: float) -> float:
    # Diagonal energy cut with a hot core.
    d = abs(u * 0.72 + v * 0.70)
    along = abs(u * 0.70 - v * 0.72)
    if along > 0.62:
        return 0.0
    taper = clamp(1.0 - along / 0.62)
    return (glow(d, 0.045, 1.15) * 1.1 + glow(d, 0.12, 1.7) * 0.55) * taper


def shield_mark(u: float, v: float) -> float:
    y = v + 0.04
    width = 0.46 * (1.0 - max(0.0, y) * 0.55)
    if y < -0.52 or y > 0.50:
        return 0.0
    dist = abs(u) - width
    rim = glow(abs(dist), 0.05, 1.25) if dist < 0.08 else 0.0
    fill = 0.22 if dist < 0.0 else 0.0
    vein = glow(abs(u), 0.03, 1.2) * (0.5 if dist < 0 else 0.0)
    return clamp(rim + fill + vein)


def butterfly(u: float, v: float) -> float:
    # Simple original wing pair, not a copied emblem.
    left = math.hypot(u + 0.20, v * 1.15)
    right = math.hypot(u - 0.20, v * 1.15)
    wing = glow(left, 0.28, 1.35) + glow(right, 0.28, 1.35)
    body = glow(math.hypot(u, v * 0.7), 0.07, 1.2)
    return clamp(wing * 0.85 + body)


def bolt_mark(u: float, v: float) -> float:
    path = abs(u - (0.18 if v > 0.08 else -0.10 if v > -0.18 else 0.16))
    if abs(v) > 0.58:
        return 0.0
    return glow(path, 0.05, 1.2) + glow(path, 0.13, 1.8) * 0.45


def ring_mark(u: float, v: float) -> float:
    r = math.hypot(u, v)
    return glow(abs(r - 0.34), 0.05, 1.2) + glow(abs(r - 0.34), 0.14, 1.8) * 0.4


def crosshair(u: float, v: float) -> float:
    r = math.hypot(u, v)
    ring = glow(abs(r - 0.32), 0.045, 1.2)
    axes = 0.0
    if abs(u) < 0.04 and 0.12 < abs(v) < 0.50:
        axes = 0.9
    if abs(v) < 0.04 and 0.12 < abs(u) < 0.50:
        axes = 0.9
    return clamp(ring + axes)


def bars(u: float, v: float) -> float:
    mark = 0.0
    for i, x in enumerate((-0.22, 0.0, 0.22)):
        if abs(u - x) < 0.07 and abs(v) < 0.18 + i * 0.12:
            mark = 0.95
    return mark


def pause_mark(u: float, v: float) -> float:
    if abs(v) < 0.34 and (abs(u + 0.14) < 0.07 or abs(u - 0.14) < 0.07):
        return 0.95
    return 0.0


def auto_mark(u: float, v: float) -> float:
    r = math.hypot(u, v)
    ring = glow(abs(r - 0.34), 0.05, 1.2)
    arrow = 0.0
    if u > 0.02 and abs(v) < 0.16 and u < 0.28:
        arrow = 0.9
    return clamp(ring + arrow)


ICONS = {
    "skill_attack.png": ((1.0, 0.42, 0.28), slash_mark),
    "skill_defend.png": ((0.35, 0.72, 1.0), shield_mark),
    "skill_cast.png": ((0.25, 1.0, 0.48), bolt_mark),
    "skill_ultimate.png": ((0.78, 0.42, 1.0), butterfly),
    "skill_target.png": ((0.25, 1.0, 0.48), crosshair),
    "skill_auto.png": ((0.25, 1.0, 0.48), auto_mark),
    "skill_speed.png": ((1.0, 0.82, 0.28), bars),
    "skill_pause.png": ((0.85, 0.90, 0.92), pause_mark),
}


def render(color, mark) -> bytes:
    pixels = bytearray(SIZE * SIZE * 4)
    for y in range(SIZE):
        v = (y + 0.5) / SIZE * 2.0 - 1.0
        for x in range(SIZE):
            u = (x + 0.5) / SIZE * 2.0 - 1.0
            pixel = plate(u, v)
            amount = mark(u, v)
            if amount > 0.0:
                pixel = mix(pixel, neon(amount, color))
                pixel = mix(pixel, neon(amount * 0.35, (1.0, 1.0, 1.0)))
            i = (y * SIZE + x) * 4
            pixels[i:i + 4] = bytes(int(clamp(c) * 255.0 + 0.5) for c in pixel)
    return bytes(pixels)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (color, mark) in ICONS.items():
        write_png(OUT / name, SIZE, SIZE, render(color, mark))
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
