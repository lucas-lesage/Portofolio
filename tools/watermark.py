"""Add a repeated diagonal text watermark to PNG figures."""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DEFAULT_TEXT = "© 2026 L. Lesage · Lincoln University · Unpublished data"
INK = (31, 41, 51)  # #1F2933


def watermark_image(
    src: Path,
    dest: Path,
    text: str = DEFAULT_TEXT,
    opacity: float = 0.15,
    angle: float = 30.0,
) -> None:
    """Write a copy of `src` to `dest` with `text` repeated diagonally across it."""
    if not 0 < opacity <= 1:
        raise ValueError(f"opacity must be in ]0, 1], got {opacity}")
    with Image.open(src) as opened:
        base = opened.convert("RGBA")
    width, height = base.size
    font = ImageFont.load_default(size=max(10, round(width / 28)))

    left, top, right, bottom = font.getbbox(text)
    tile_w, tile_h = right - left, bottom - top
    step_x, step_y = tile_w + tile_h * 2, tile_h * 5

    # Draw on a canvas large enough to cover the image once rotated.
    diag = math.ceil(math.hypot(width, height))
    layer = Image.new("RGBA", (diag, diag), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    ink = (*INK, round(255 * opacity))
    for row, y in enumerate(range(0, diag, step_y)):
        offset = (row % 2) * (step_x // 2)
        for x in range(-step_x, diag, step_x):
            draw.text((x + offset - left, y - top), text, font=font, fill=ink)
    layer = layer.rotate(angle, resample=Image.BICUBIC)
    crop_left, crop_top = (diag - width) // 2, (diag - height) // 2
    layer = layer.crop((crop_left, crop_top, crop_left + width, crop_top + height))

    dest.parent.mkdir(parents=True, exist_ok=True)
    Image.alpha_composite(base, layer).convert("RGB").save(dest)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python tools/watermark.py SRC_DIR DEST_DIR", file=sys.stderr)
        return 2
    src_dir, dest_dir = Path(argv[0]), Path(argv[1])
    for png in sorted(src_dir.glob("*.png")):
        watermark_image(png, dest_dir / png.name)
        print(f"watermarked {png.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
