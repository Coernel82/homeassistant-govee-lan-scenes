"""Generate the brand icon of the integration.

Usage:
    py -3.12 tools/make_icon.py [--preview]

Draws a right-pointing "play" triangle made of five left-aligned pill bars
(short, medium, long, medium, short), one flat colour per bar. The bars read as
LED light segments and as "play a scene". The bounding box of the drawing is
square and fills the canvas (small padding only).

Writes custom_components/govee_lan_scenes/brand/icon.png (256x256) and
icon@2x.png (512x512): transparent RGBA, losslessly optimized.

With --preview a sheet is written to temp/icon/preview.png (untracked): the icon
at 256, 48 and 24 px on a white tile and on a dark tile.

Only Pillow is needed. No Govee or Home Assistant artwork is used.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
BRAND_DIR = ROOT / "custom_components" / "govee_lan_scenes" / "brand"
PREVIEW_PATH = ROOT / "temp" / "icon" / "preview.png"

CANVAS = 2048  # drawing size; downscaled afterwards for smooth edges
PADDING = 16  # empty space at every edge, in canvas pixels (< 1 %)
GAP_RATIO = 0.36  # gap between bars as a fraction of the bar height

# Bar colours, top to bottom.
COLORS = ["#FF4D6D", "#FF9F1C", "#2EC4B6", "#3A86FF", "#8A2BE2"]
# Bar lengths as a fraction of the full width: short, medium, long, medium, short.
LENGTH_RATIOS = [0.27, 0.62, 1.00, 0.62, 0.27]


def draw_icon(size: int = CANVAS) -> Image.Image:
    """Return the icon drawn at ``size`` x ``size`` as transparent RGBA."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    span = size - 2 * PADDING  # side of the square bounding box
    bars = len(COLORS)
    # span = bars * h + (bars - 1) * gap, with gap = GAP_RATIO * h
    bar_h = span / (bars + (bars - 1) * GAP_RATIO)
    gap = GAP_RATIO * bar_h

    for i, (color, ratio) in enumerate(zip(COLORS, LENGTH_RATIOS)):
        top = PADDING + i * (bar_h + gap)
        length = max(span * ratio, bar_h)  # never shorter than a circle
        draw.rounded_rectangle(
            (PADDING, round(top), round(PADDING + length) - 1, round(top + bar_h) - 1),
            radius=bar_h / 2,
            fill=color,
        )
    return img


def write_icons() -> Image.Image:
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    big = draw_icon()
    for name, px in (("icon@2x.png", 512), ("icon.png", 256)):
        big.resize((px, px), Image.LANCZOS).save(BRAND_DIR / name, optimize=True)
        print(f"wrote {BRAND_DIR / name}")
    return big


def write_preview(big: Image.Image) -> None:
    sizes = (256, 48, 24)
    pad = 24
    tile_w = sum(sizes) + pad * (len(sizes) + 1)
    tile_h = 256 + 2 * pad
    sheet = Image.new("RGBA", (tile_w, tile_h * 2), "white")
    sheet.paste(Image.new("RGBA", (tile_w, tile_h), "#111111"), (0, tile_h))
    for row in range(2):
        x = pad
        for px in sizes:
            icon = big.resize((px, px), Image.LANCZOS)
            y = row * tile_h + pad + (256 - px) // 2
            sheet.alpha_composite(icon, (x, y))
            x += px + pad
    PREVIEW_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW_PATH)
    print(f"wrote {PREVIEW_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--preview", action="store_true", help="also write temp/icon/preview.png")
    args = parser.parse_args()
    big = write_icons()
    if args.preview:
        write_preview(big)


if __name__ == "__main__":
    main()
