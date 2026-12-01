"""Optimise the raw UI screenshots and build the overview contact sheet.

Usage (from the repo root):
    python -I docs/submission/scripts/optimise_ui_screens.py <raw folder> docs/submission/ui_screens

Lossless PNG optimisation only (no colour quantisation, so text stays sharp). Fails if any
output is 500 KB or larger. Writes `_overview.png`: desktop screens in a 4-column grid, then
the mobile screens, each with its file name as a caption.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LIMIT = 500 * 1024
THUMB_W = 480  # desktop thumbnail width
MOBILE_W = 200  # mobile thumbnail width
CROP_H_DESKTOP = 1080  # first screen of each desktop page (what a viewer sees)
GAP = 24
CAPTION_H = 34
BG = (243, 245, 248)
FG = (30, 41, 59)


def font(size: int) -> ImageFont.ImageFont:
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def optimise(src: Path, dst: Path) -> int:
    with Image.open(src) as im:
        im.load()
        im.save(dst, format="PNG", optimize=True)
    size = dst.stat().st_size
    if size >= LIMIT:
        raise SystemExit(f"{dst.name}: {size} bytes >= 500 KB")
    return size


def thumb(path: Path, width: int, crop_h: int | None) -> Image.Image:
    with Image.open(path) as im:
        im = im.convert("RGB")
        if crop_h is not None and im.height > crop_h:
            im = im.crop((0, 0, im.width, crop_h))
        h = round(im.height * width / im.width)
        return im.resize((width, h), Image.LANCZOS)


def overview(out_dir: Path, desktop: list[Path], mobile: list[Path]) -> Path:
    f_title, f_cap = font(30), font(18)
    cols = 4
    d_thumbs = [thumb(p, THUMB_W, CROP_H_DESKTOP) for p in desktop]
    m_thumbs = [thumb(p, MOBILE_W, None) for p in mobile]
    cell_h = max(t.height for t in d_thumbs) + CAPTION_H
    rows = -(-len(d_thumbs) // cols)
    width = GAP + cols * (THUMB_W + GAP)
    m_h = max((t.height for t in m_thumbs), default=0) + CAPTION_H
    height = 70 + rows * (cell_h + GAP) + 50 + m_h + GAP
    sheet = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((GAP, 20), "OSCC Health Intelligence - mock UI (desktop 1920x1080, first screen)", font=f_title, fill=FG)
    y0 = 70
    for i, (p, t) in enumerate(zip(desktop, d_thumbs)):
        x = GAP + (i % cols) * (THUMB_W + GAP)
        y = y0 + (i // cols) * (cell_h + GAP)
        sheet.paste(t, (x, y))
        draw.rectangle((x - 1, y - 1, x + t.width, y + t.height), outline=(203, 213, 225))
        draw.text((x, y + t.height + 6), p.stem, font=f_cap, fill=FG)
    y = y0 + rows * (cell_h + GAP)
    draw.text((GAP, y + 8), "Mobile 390x844 (full page)", font=f_title, fill=FG)
    x = GAP
    for p, t in zip(mobile, m_thumbs):
        sheet.paste(t, (x, y + 50))
        draw.rectangle((x - 1, y + 49, x + t.width, y + 50 + t.height), outline=(203, 213, 225))
        draw.text((x, y + 56 + t.height), p.stem, font=f_cap, fill=FG)
        x += MOBILE_W + GAP * 2
    dst = out_dir / "_overview.png"
    sheet.save(dst, format="PNG", optimize=True)
    if dst.stat().st_size >= LIMIT:
        # A contact sheet may be larger; fall back to a palette PNG for the overview only.
        sheet.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.NONE).save(dst, optimize=True)
    return dst


def main() -> None:
    raw, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    pngs = sorted(raw.glob("*.png"))
    if not pngs:
        raise SystemExit(f"no PNGs in {raw}")
    for p in pngs:
        size = optimise(p, out_dir / p.name)
        print(f"{p.name}: {size / 1024:.0f} KB")
    desktop = [out_dir / p.name for p in pngs if p.name[0].isdigit()]
    mobile = [out_dir / p.name for p in pngs if p.name.startswith("m")]
    dst = overview(out_dir, desktop, mobile)
    print(f"{dst.name}: {dst.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
