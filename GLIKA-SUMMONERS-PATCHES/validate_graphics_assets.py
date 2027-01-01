#!/usr/bin/env python3
"""Validate the graphics package consumed by the Unity runtime patches.

Uses only the Python standard library so it also runs on a clean GitHub runner.
"""
from pathlib import Path
import json
import struct
import sys

ROOT = Path(__file__).resolve().parent
ART = ROOT / "Art"
MENU = ROOT / "MenuArt"
FX = ROOT / "FxArt"
CATALOG = ROOT / "Data" / "CreatureCatalog.v1.json"

EXPECTED_MENU = {
    "backdrop.jpg",
    "arena_deepwood.jpg",
    "arena_emerald.jpg",
    "arena_fire.jpg",
    "arena_frozen.jpg",
    "arena_void.jpg",
    "EMERALD_CLOAK.jpg",
    "IGNIS_SIGIL.jpg",
    "MATRIX_CORE.jpg",
    "TITAN_PLATE.jpg",
    "VOLT_TALISMAN.jpg",
}
EXPECTED_FX = {
    "bolt.png", "burst.png", "flame.png", "glow.png", "leaf.png",
    "ring.png", "shard.png", "shield.png", "slash.png", "spark.png",
}


def png_size(path):
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError(f"not a valid PNG header: {path}")
    return struct.unpack(">II", data[16:24])


def jpeg_size(path):
    data = path.read_bytes()
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        raise ValueError(f"not a valid JPEG: {path}")
    i = 2
    sof = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        while i < len(data) and data[i] == 0xFF:
            i += 1
        if i >= len(data):
            break
        marker = data[i]
        i += 1
        if marker in {0xD8, 0xD9} or 0xD0 <= marker <= 0xD7 or marker == 0x01:
            continue
        if i + 2 > len(data):
            break
        segment_length = int.from_bytes(data[i:i + 2], "big")
        if segment_length < 2 or i + segment_length > len(data):
            break
        if marker in sof:
            if segment_length < 7:
                break
            height = int.from_bytes(data[i + 3:i + 5], "big")
            width = int.from_bytes(data[i + 5:i + 7], "big")
            return width, height
        i += segment_length
    raise ValueError(f"could not read JPEG dimensions: {path}")


def require(condition, message):
    if not condition:
        raise SystemExit("GRAPHICS VALIDATION FAILED: " + message)


catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
creatures = catalog.get("creatures", [])
require(bool(creatures), "catalog contains no creatures")
names = [str(row.get("name", "")).strip() for row in creatures]
require(all(names), "catalog has an empty creature name")
require(len({name.casefold() for name in names}) == len(names),
        "catalog contains duplicate creature display names")

art_files = {p.stem.casefold(): p for p in ART.glob("*.png")}
missing = [name for name in names if name.casefold() not in art_files]
require(not missing, "missing creature portraits: " + ", ".join(missing))

for name in names:
    path = art_files[name.casefold()]
    width, height = png_size(path)
    require(width >= 512 and height >= 512,
            f"creature portrait {path.name} is too small ({width}x{height}; minimum 512x512)")
    ratio = width / height
    require(0.80 <= ratio <= 1.25,
            f"creature portrait {path.name} must be near-square, got {width}x{height}")

actual_menu = {p.name for p in MENU.glob("*.jpg")}
require(actual_menu == EXPECTED_MENU,
        "MenuArt set mismatch; missing=" + ", ".join(sorted(EXPECTED_MENU - actual_menu)) +
        "; unexpected=" + ", ".join(sorted(actual_menu - EXPECTED_MENU)))

for filename in EXPECTED_MENU:
    path = MENU / filename
    width, height = jpeg_size(path)
    if filename.startswith("arena_") or filename == "backdrop.jpg":
        require(width >= 1280 and height >= 600 and 1.60 <= width / height <= 2.40,
                f"scene background {filename} must be >=1280x600 and widescreen, got {width}x{height}")
    else:
        require(width >= 512 and height >= 512 and 0.80 <= width / height <= 1.25,
                f"equipment card {filename} must be >=512x512 and near-square, got {width}x{height}")

actual_fx = {p.name for p in FX.glob("*.png")}
require(actual_fx == EXPECTED_FX,
        "FxArt set mismatch; missing=" + ", ".join(sorted(EXPECTED_FX - actual_fx)) +
        "; unexpected=" + ", ".join(sorted(actual_fx - EXPECTED_FX)))
for path in FX.glob("*.png"):
    width, height = png_size(path)
    require(width >= 128 and height >= 128,
            f"effect texture {path.name} is too small ({width}x{height})")

print(f"PASS: {len(names)} catalog portraits, {len(art_files)} total character images, "
      f"{len(EXPECTED_MENU)} menu images, and {len(EXPECTED_FX)} effect textures.")
print("NOTE: extra character images may represent bosses, summons, or special encounter art.")
