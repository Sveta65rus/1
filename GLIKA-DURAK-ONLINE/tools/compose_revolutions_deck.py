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
    6: [(0.38, 0.34), (0.62, 0.34), (0.38, 0.50), (0.62, 0.50), (0.38, 0.66), (0.62, 0.66)],
    7: [(0.38, 0.34), (0.62, 0.34), (0.50, 0.43), (0.38, 0.52), (0.62, 0.52), (0.38, 0.66), (0.62, 0.66)],
    8: [(0.38, 0.34), (0.62, 0.34), (0.50, 0.42), (0.38, 0.50), (0.62, 0.50), (0.50, 0.58), (0.38, 0.66), (0.62, 0.66)],
    9: [(0.38, 0.34), (0.62, 0.34), (0.38, 0.45), (0.62, 0.45), (0.50, 0.50), (0.38, 0.55), (0.62, 0.55), (0.38, 0.66), (0.62, 0.66)],
    10: [(0.38, 0.34), (0.62, 0.34), (0.50, 0.40), (0.38, 0.47), (0.62, 0.47), (0.38, 0.55), (0.62, 0.55), (0.50, 0.61), (0.38, 0.66), (0.62, 0.66)],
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


def draw_suit(draw: ImageDraw.ImageDraw, suit: str, cx: float, cy: float, size: float, fill: tuple[int, int, int, int], stroke: int = 0) -> None:
    draw.text(
        (cx, cy),
        SUIT_GLYPH[suit],
        font=font(SUIT_FONT, max(12, int(round(size * 1.12)))),
        fill=fill,
        anchor="mm",
        stroke_width=stroke,
        stroke_fill=(0, 0, 0, 220) if stroke else None,
    )


def draw_index(base: Image.Image, suit: str, rank: int, corner: str) -> None:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    mark = RANK_MARK.get(rank, str(rank))
    color = COLOR[suit]
    face = font(FONT, 72 if mark != "10" else 56)
    box = draw.textbbox((0, 0), mark, font=face)
    tw, th = box[2] - box[0], box[3] - box[1]
    if corner == "tl":
        x, y = 34, 28
        draw.rounded_rectangle((18, 18, 128 if mark != "10" else 142, 168), radius=16, fill=(0, 0, 0, 188))
        draw.text((x, y), mark, font=face, fill=color, stroke_width=2, stroke_fill=(0, 0, 0, 220))
        draw_suit(draw, suit, x + tw / 2, y + th + 40, 46, color, stroke=2)
    else:
        x, y = W - 34, H - 28
        draw.rounded_rectangle((W - (128 if mark != "10" else 142), H - 168, W - 18, H - 18), radius=16, fill=(0, 0, 0, 188))
        draw.text((x, y), mark, font=face, fill=color, anchor="rd", stroke_width=2, stroke_fill=(0, 0, 0, 220))
        draw_suit(draw, suit, x - tw / 2, y - th - 40, 46, color, stroke=2)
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
    draw_suit(ImageDraw.Draw(glow), suit, art.width / 2, art.height / 2, 168, COLOR[suit])
    art.alpha_composite(glow.filter(ImageFilter.GaussianBlur(8)))
    draw_suit(ImageDraw.Draw(art), suit, art.width / 2, art.height / 2, 150, COLOR[suit], stroke=4)
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(art.convert("RGB"), (INNER[0], INNER[1]))
    return assemble(canvas, suit, 14)


def make_pips(suit: str, rank: int) -> Image.Image:
    art = cover(ASSETS / f"robot-bg-{suit}.jpg", INNER[2] - INNER[0], INNER[3] - INNER[1]).convert("RGBA")
    art.alpha_composite(Image.new("RGBA", art.size, (0, 0, 0, 70)))
    draw = ImageDraw.Draw(art)
    for x, y in PIPS[rank]:
        draw_suit(draw, suit, x * W - INNER[0], y * H - INNER[1], 50, COLOR[suit], stroke=3)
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
