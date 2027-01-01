#!/usr/bin/env python3
"""High-resolution white combat FX textures with alpha. Runtime tints them by element."""
from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parent / "FxArt"


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return low if value < low else high if value > high else value


def smooth(edge0: float, edge1: float, x: float) -> float:
    t = clamp((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def write_png(path: Path, width: int, height: int, pixels: bytes) -> None:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + pixels[y * width * 4:(y + 1) * width * 4] for y in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    )


def emit(width: int, height: int, shader) -> bytes:
    pixels = bytearray(width * height * 4)
    for y in range(height):
        v = (y + 0.5) / height * 2.0 - 1.0
        for x in range(width):
            u = (x + 0.5) / width * 2.0 - 1.0
            lum, alpha = shader(u, v)
            lum = clamp(lum)
            alpha = clamp(alpha)
            i = (y * width + x) * 4
            c = int(lum * 255.0 + 0.5)
            pixels[i:i + 4] = bytes((c, c, c, int(alpha * 255.0 + 0.5)))
    return bytes(pixels)


def glow_falloff(distance: float, radius: float, power: float = 1.6) -> float:
    if distance >= radius:
        return 0.0
    t = 1.0 - distance / radius
    return t ** power


def slash(u: float, v: float) -> tuple[float, float]:
    # Curved energy blade, not a moon: hot core, outer bloom, tapered tips.
    cx, cy = 0.18, 0.02
    dx, dy = u - cx, v - cy
    radius = math.hypot(dx, dy)
    angle = math.atan2(dy, dx)
    target = 0.62
    along = abs(angle)
    if along > 1.15:
        return 0.0, 0.0
    taper = smooth(1.15, 0.18, along)
    thickness = 0.055 + 0.05 * taper
    dist = abs(radius - target)
    core = glow_falloff(dist, thickness * 0.42, 1.15)
    body = glow_falloff(dist, thickness, 1.45)
    bloom = glow_falloff(dist, thickness * 2.8, 2.1)
    streak = glow_falloff(abs(radius - target + 0.08), 0.035, 1.8) * taper * 0.35
    alpha = clamp((core * 0.95 + body * 0.75 + bloom * 0.45 + streak) * taper)
    lum = clamp(0.55 + core * 0.7 + body * 0.25)
    return lum, alpha


def burst(u: float, v: float) -> tuple[float, float]:
    r = math.hypot(u, v)
    a = math.atan2(v, u)
    core = glow_falloff(r, 0.22, 1.2)
    halo = glow_falloff(r, 0.72, 2.0)
    rays = 0.0
    for i in range(16):
        ang = i * math.pi / 8.0
        da = abs((a - ang + math.pi) % (2.0 * math.pi) - math.pi)
        length = 0.92 if i % 2 == 0 else 0.62
        width = 0.045 if i % 2 == 0 else 0.028
        rays = max(rays, glow_falloff(da * (0.35 + r), width, 1.3) * glow_falloff(r, length, 1.15))
    alpha = clamp(core + halo * 0.55 + rays * 0.9)
    lum = clamp(0.5 + core * 0.8 + rays * 0.35)
    return lum, alpha


def flame(u: float, v: float) -> tuple[float, float]:
    # Soft turbulent tongue with a hot inner core.
    y = v * 0.92 + 0.18
    wobble = 0.08 * math.sin(y * 9.0) + 0.04 * math.sin(y * 17.0 + 1.7)
    x = u - wobble * (0.35 + 0.65 * clamp(y + 0.2))
    width = 0.34 * (1.0 - smooth(-0.85, 0.95, y))
    if y < -0.92 or y > 0.98:
        return 0.0, 0.0
    dist = abs(x) / max(width, 0.02)
    body = glow_falloff(dist, 1.0, 1.35) * smooth(-0.95, -0.55, y) * smooth(1.0, 0.55, y)
    core = glow_falloff(math.hypot(x * 1.6, y + 0.18), 0.28, 1.2)
    alpha = clamp(body * 0.85 + core * 0.7)
    lum = clamp(0.45 + core * 0.8 + body * 0.25)
    return lum, alpha


def bolt(u: float, v: float) -> tuple[float, float]:
    # Jagged lightning with two short branches and a wide glow.
    points = [
        (-0.98, 0.02), (-0.72, -0.18), (-0.50, 0.16), (-0.28, -0.22),
        (-0.06, 0.20), (0.16, -0.14), (0.38, 0.18), (0.62, -0.10), (0.98, 0.06),
    ]
    branches = [
        [(-0.28, -0.22), (-0.18, -0.48), (-0.02, -0.62)],
        [(0.38, 0.18), (0.50, 0.42), (0.70, 0.55)],
    ]

    def dist_to_poly(poly):
        best = 9.0
        for i in range(len(poly) - 1):
            x1, y1 = poly[i]
            x2, y2 = poly[i + 1]
            vx, vy = x2 - x1, y2 - y1
            length = vx * vx + vy * vy
            t = 0.0 if length == 0 else clamp(((u - x1) * vx + (v - y1) * vy) / length)
            dx, dy = u - (x1 + vx * t), v - (y1 + vy * t)
            best = min(best, math.hypot(dx, dy))
        return best

    d = dist_to_poly(points)
    for branch in branches:
        d = min(d, dist_to_poly(branch) + 0.01)
    core = glow_falloff(d, 0.035, 1.05)
    body = glow_falloff(d, 0.08, 1.4)
    bloom = glow_falloff(d, 0.22, 2.0)
    alpha = clamp(core + body * 0.8 + bloom * 0.55)
    lum = clamp(0.55 + core * 0.7)
    return lum, alpha


def spark(u: float, v: float) -> tuple[float, float]:
    r = math.hypot(u, v)
    ax, ay = abs(u), abs(v)
    star = glow_falloff(ax * 7.5 + ay * 0.55, 1.0, 1.25) + glow_falloff(ay * 7.5 + ax * 0.55, 1.0, 1.25)
    diag = glow_falloff(abs(u - v) * 8.0 + abs(u + v) * 0.7, 1.0, 1.4) * 0.45
    core = glow_falloff(r, 0.16, 1.15)
    halo = glow_falloff(r, 0.55, 2.1)
    alpha = clamp(core + star * 0.85 + diag + halo * 0.35)
    lum = clamp(0.55 + core * 0.7)
    return lum, alpha


def glow(u: float, v: float) -> tuple[float, float]:
    r = math.hypot(u, v)
    core = glow_falloff(r, 0.28, 1.1)
    mid = glow_falloff(r, 0.62, 1.7)
    outer = glow_falloff(r, 0.98, 2.3)
    alpha = clamp(core * 0.95 + mid * 0.55 + outer * 0.28)
    lum = clamp(0.5 + core * 0.75)
    return lum, alpha


def ring(u: float, v: float) -> tuple[float, float]:
    r = math.hypot(u, v)
    dist = abs(r - 0.62)
    core = glow_falloff(dist, 0.035, 1.1)
    body = glow_falloff(dist, 0.08, 1.45)
    bloom = glow_falloff(dist, 0.20, 2.0)
    alpha = clamp(core + body * 0.75 + bloom * 0.45)
    lum = clamp(0.55 + core * 0.7)
    return lum, alpha


def shard(u: float, v: float) -> tuple[float, float]:
    # Faceted crystal: pointed top, wider middle, bright ridge.
    y = v
    half = 0.16 + 0.18 * (1.0 - abs(y + 0.05))
    if y < -0.92 or y > 0.92:
        return 0.0, 0.0
    if y > 0.18:
        half *= smooth(0.92, 0.18, y)
    dist = abs(u) - half
    body = glow_falloff(max(dist, 0.0), 0.10, 1.4) if dist > 0 else 1.0
    edge = glow_falloff(abs(dist), 0.05, 1.2)
    ridge = glow_falloff(abs(u), 0.045, 1.3) * smooth(-0.9, -0.2, y) * smooth(0.9, 0.2, y)
    facet = 0.18 * (1.0 if u > 0 else 0.0)
    alpha = clamp(body * 0.8 + edge * 0.45)
    lum = clamp(0.55 + ridge * 0.55 + edge * 0.25 + facet)
    return lum, alpha


def shield(u: float, v: float) -> tuple[float, float]:
    # Hex energy barrier with inner ring and rim light.
    ax, ay = abs(u), abs(v)
    hex_d = max(ax * 0.866 + ay * 0.5, ay) - 0.62
    rim = glow_falloff(abs(hex_d), 0.045, 1.15)
    fill = 0.22 if hex_d < 0 else 0.0
    inner = glow_falloff(abs(math.hypot(u, v) - 0.34), 0.04, 1.3) * (1.0 if hex_d < 0.02 else 0.0)
    bloom = glow_falloff(max(hex_d, 0.0), 0.16, 1.8)
    alpha = clamp(rim + fill + inner * 0.7 + bloom * 0.4)
    lum = clamp(0.5 + rim * 0.7 + inner * 0.35)
    return lum, alpha


def leaf(u: float, v: float) -> tuple[float, float]:
    # Pointed leaf with a centre vein, still white for tinting.
    y = v
    width = 0.34 * math.sin(clamp((y + 0.92) / 1.84) * math.pi)
    if y < -0.92 or y > 0.92:
        return 0.0, 0.0
    dist = abs(u) - width
    body = 1.0 if dist <= 0 else glow_falloff(dist, 0.08, 1.5)
    vein = glow_falloff(abs(u), 0.035, 1.25) * body
    side = glow_falloff(abs(abs(u) - width * 0.45), 0.03, 1.4) * body * 0.35
    alpha = clamp(body * 0.82)
    lum = clamp(0.5 + vein * 0.55 + side)
    return lum, alpha


ASSETS = {
    "slash.png": (512, 512, slash),
    "burst.png": (512, 512, burst),
    "flame.png": (512, 512, flame),
    "bolt.png": (2048, 512, bolt),
    "spark.png": (512, 512, spark),
    "glow.png": (512, 512, glow),
    "ring.png": (512, 512, ring),
    "shard.png": (512, 512, shard),
    "shield.png": (512, 512, shield),
    "leaf.png": (512, 512, leaf),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (width, height, shader) in ASSETS.items():
        write_png(OUT / name, width, height, emit(width, height, shader))
        print(f"wrote {name} {width}x{height}")


if __name__ == "__main__":
    main()
