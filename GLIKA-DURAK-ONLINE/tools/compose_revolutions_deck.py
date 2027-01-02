"""Собирает 36 карт Дурака: шаблон + арты роботов + читаемые ранг и масть."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(r"C:\Users\Asus\.cursor\projects\c-Users-Asus-Projects-GLIKA-DURAK-ONLINE\assets")
OUT = ROOT / "client" / "public" / "cards" / "revolutions"
FONT = ROOT / "client" / "public" / "fonts" / "Exo2.ttf"
SUIT_FONT = Path(r"C:\Windows\Fonts\segoeuib.ttf")
W, H = 480, 652
INNER = (46, 46, 434, 606)
SUITS = ("spades", "clubs", "hearts", "diamonds")
RANKS = (6, 7, 8, 9, 10, 11, 12, 13, 14)
RANK_MARK = {11: "J", 12: "Q", 13: "K", 14: "A"}
FACE = {11: "jack", 12: "queen", 13: "king"}
SUIT_GLYPH = {"spades": "♠", "clubs": "♣", "hearts": "♥", "diamonds": "♦"}
COLOR = {
    "spades": (232, 238, 245, 255),
    "clubs": (61, 255, 138, 255),
    "hearts": (255, 59, 74, 255),
    "diamonds": (255, 210, 90, 255),
}
PIPS = {
    6: [(0.40, 0.36), (0.60, 0.36), (0.40, 0.50), (0.60, 0.50), (0.40, 0.64), (0.60, 0.64)],
    7: [(0.40, 0.36), (0.60, 0.36), (0.50, 0.44), (0.40, 0.52), (0.60, 0.52), (0.40, 0.64), (0.60, 0.64)],
    8: [(0.40, 0.36), (0.60, 0.36), (0.50, 0.43), (0.40, 0.50), (0.60, 0.50), (0.50, 0.57), (0.40, 0.64), (0.60, 0.64)],
    9: [(0.40, 0.35), (0.60, 0.35), (0.40, 0.45), (0.60, 0.45), (0.50, 0.50), (0.40, 0.55), (0.60, 0.55), (0.40, 0.65), (0.60, 0.65)],
    10: [(0.40, 0.35), (0.60, 0.35), (0.50, 0.41), (0.40, 0.47), (0.60, 0.47), (0.40, 0.55), (0.60, 0.55), (0.50, 0.61), (0.40, 0.66), (0.60, 0.66)],
}
_FONTS: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    key = (str(path), size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(str(path), size)
    return _FONTS[key]


def cover(path: Path, width: int, height: int) -> Image.Image:
    image = Image.open(path).convert("RGB")
    scale = max(width / image.width, height / image.height)
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    left = (image.width - width) // 2
    top = (image.height - height) // 2
    return image.crop((left, top, left + width, top + height))


def template() -> Image.Image:
    raw = Image.open(ASSETS / "robot-template.jpg").convert("RGB")
    return cover_image(raw.crop((278, 122, 834, 998)), W, H).convert("RGBA")


def cover_image(image: Image.Image, width: int, height: int) -> Image.Image:
    scale = max(width / image.width, height / image.height)
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    left = (image.width - width) // 2
    top = (image.height - height) // 2
    return image.crop((left, top, left + width, top + height))


def frame_mask() -> Image.Image:
    mask = Image.new("L", (W, H), 255)
    ImageDraw.Draw(mask).rounded_rectangle(INNER, radius=18, fill=0)
    return mask


def draw_suit(image: Image.Image, suit: str, cx: float, cy: float, size: float, fill: tuple[int, int, int, int], stroke: int = 0) -> None:
    if suit == "diamonds":
        paste_diamond(image, cx, cy, size, fill, stroke)
        return
    if suit == "clubs":
        paste_club(image, cx, cy, size, fill, stroke)
        return
    ImageDraw.Draw(image).text(
        (cx, cy),
        SUIT_GLYPH[suit],
        font=font(SUIT_FONT, max(12, int(round(size * 1.12)))),
        fill=fill,
        anchor="mm",
        stroke_width=stroke,
        stroke_fill=(0, 0, 0, 220) if stroke else None,
    )


def paste_diamond(image: Image.Image, cx: float, cy: float, size: float, fill: tuple[int, int, int, int], stroke: int = 0) -> None:
    """Высокий гранёный ромб, как на классической карте: шрифтовой ♦ слишком плоский."""
    scale = 6
    height, width = size * 1.12, size * 0.74
    pad = (stroke + 4) * scale
    tile_w = int(width * scale + pad * 2)
    tile_h = int(height * scale + pad * 2)
    tile = Image.new("RGBA", (tile_w, tile_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    ox, oy = tile_w / 2, tile_h / 2

    def points(w: float, h: float) -> list[tuple[float, float]]:
        return [(ox, oy - h / 2), (ox + w / 2, oy), (ox, oy + h / 2), (ox - w / 2, oy)]

    if stroke:
        grow = stroke * scale * 1.15
        draw.polygon(points(width * scale + grow * 2, height * scale + grow * 2), fill=(0, 0, 0, 230))
    top, right, bottom, left = points(width * scale, height * scale)
    highlight = (255, 236, 160, fill[3])
    shade = (214, 158, 42, fill[3])
    deep = (176, 122, 28, fill[3])
    draw.polygon([top, left, (ox, oy)], fill=highlight)
    draw.polygon([top, right, (ox, oy)], fill=fill)
    draw.polygon([bottom, left, (ox, oy)], fill=deep)
    draw.polygon([bottom, right, (ox, oy)], fill=shade)
    ridge = max(1, scale // 2)
    draw.line([top, (ox, oy), bottom], fill=(255, 244, 190, 180), width=ridge)
    draw.line([left, (ox, oy), right], fill=(120, 80, 16, 140), width=ridge)
    tile = tile.resize((max(1, tile_w // scale), max(1, tile_h // scale)), Image.Resampling.LANCZOS)
    image.alpha_composite(tile, (int(round(cx - tile.width / 2)), int(round(cy - tile.height / 2))))


def paste_club(image: Image.Image, cx: float, cy: float, size: float, fill: tuple[int, int, int, int], stroke: int = 0) -> None:
    """Классическая трефа: три круглые доли и ножка с талией, как у карточного ♣."""
    scale = 6
    glyph = max(12, int(round(size * 1.28)))
    face = font(SUIT_FONT, glyph * scale)
    stroke_hi = stroke * scale
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    box = probe.textbbox((0, 0), "♣", font=face, stroke_width=stroke_hi)
    pad = 4 * scale
    tile_w = box[2] - box[0] + pad * 2
    tile_h = box[3] - box[1] + pad * 2
    tile = Image.new("RGBA", (tile_w, tile_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    origin = (pad - box[0], pad - box[1])
    draw.text(
        origin,
        "♣",
        font=face,
        fill=fill,
        stroke_width=stroke_hi,
        stroke_fill=(0, 0, 0, 230) if stroke else None,
    )
    tile = tile.resize((max(1, tile_w // scale), max(1, tile_h // scale)), Image.Resampling.LANCZOS)
    image.alpha_composite(tile, (int(round(cx - tile.width / 2)), int(round(cy - tile.height / 2))))


def draw_index(base: Image.Image, suit: str, rank: int, corner: str) -> None:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    mark = RANK_MARK.get(rank, str(rank))
    color = COLOR[suit]
    face = font(FONT, 78 if mark != "10" else 60)
    box = draw.textbbox((0, 0), mark, font=face)
    tw, th = box[2] - box[0], box[3] - box[1]
    box_w = 148 if mark != "10" else 168
    box_h = 220 if suit == "diamonds" else 196
    suit_size = 92
    suit_gap = 84 if suit == "diamonds" else 54
    if corner == "tl":
        x, y = 32, 24
        draw.rounded_rectangle((14, 14, 14 + box_w, 14 + box_h), radius=18, fill=(0, 0, 0, 200))
        draw.text((x, y), mark, font=face, fill=color, stroke_width=3, stroke_fill=(0, 0, 0, 230))
        draw_suit(overlay, suit, x + max(tw, 50) / 2, y + th + suit_gap, suit_size, color, stroke=3)
    else:
        x, y = W - 32, H - 24
        draw.rounded_rectangle((W - 14 - box_w, H - 14 - box_h, W - 14, H - 14), radius=18, fill=(0, 0, 0, 200))
        draw.text((x, y), mark, font=face, fill=color, anchor="rd", stroke_width=3, stroke_fill=(0, 0, 0, 230))
        draw_suit(overlay, suit, x - max(tw, 50) / 2, y - th - suit_gap, suit_size, color, stroke=3)
    base.alpha_composite(overlay)


def assemble(art: Image.Image, suit: str, rank: int) -> Image.Image:
    card = template()
    window = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    inner_w, inner_h = INNER[2] - INNER[0], INNER[3] - INNER[1]
    fitted = cover_image(art.convert("RGB"), inner_w, inner_h).convert("RGBA")
    window.paste(fitted, (INNER[0], INNER[1]))
    card.paste(window, (0, 0), window)
    card.paste(template(), (0, 0), frame_mask())
    draw_index(card, suit, rank, "tl")
    draw_index(card, suit, rank, "br")
    return card


def make_face(suit: str, rank: int) -> Image.Image:
    return assemble(Image.open(ASSETS / f"robot-{FACE[rank]}-{suit}.jpg"), suit, rank)


def make_ace(suit: str) -> Image.Image:
    art = cover(ASSETS / f"robot-bg-{suit}.jpg", INNER[2] - INNER[0], INNER[3] - INNER[1]).convert("RGBA")
    glow = Image.new("RGBA", art.size, (0, 0, 0, 0))
    draw_suit(glow, suit, art.width / 2, art.height / 2, 210, COLOR[suit])
    art.alpha_composite(glow.filter(ImageFilter.GaussianBlur(8)))
    draw_suit(art, suit, art.width / 2, art.height / 2, 196, COLOR[suit], stroke=5)
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(art.convert("RGB"), (INNER[0], INNER[1]))
    return assemble(canvas, suit, 14)


def make_pips(suit: str, rank: int) -> Image.Image:
    art = cover(ASSETS / f"robot-bg-{suit}.jpg", INNER[2] - INNER[0], INNER[3] - INNER[1]).convert("RGBA")
    art.alpha_composite(Image.new("RGBA", art.size, (0, 0, 0, 70)))
    for x, y in PIPS[rank]:
        draw_suit(art, suit, x * W - INNER[0], y * H - INNER[1], 64, COLOR[suit], stroke=3)
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(art.convert("RGB"), (INNER[0], INNER[1]))
    return assemble(canvas, suit, rank)


def make_back() -> Image.Image:
    return cover(ASSETS / "robot-back.jpg", W, H).convert("RGBA")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    make_back().save(OUT / "back.webp", "WEBP", quality=88)
    index = 0
    for suit in SUITS:
        for rank in RANKS:
            if rank <= 10:
                card = make_pips(suit, rank)
            elif rank == 14:
                card = make_ace(suit)
            else:
                card = make_face(suit, rank)
            card.save(OUT / f"{index}.webp", "WEBP", quality=88)
            index += 1
    print(f"wrote {index} cards to {OUT}")


if __name__ == "__main__":
    main()
