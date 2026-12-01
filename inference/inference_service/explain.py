"""Stitch per-patch heat maps back onto the whole image and save the overlay as PNG.

Each patch map is placed at its tiling coordinates (``oscc_ml.preprocess.tile_image``); a
resized image (``mode == "resize"``) gets its single map stretched over the whole frame. Areas
that were not scored (background, dropped edge tiles) stay uncoloured. Values are min-max scaled
over the scored area of the whole image, so colours compare across patches of one image (not
across images); min-max rather than max alone removes the near-uniform baseline of attention
rollout.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from PIL import Image

MAX_SIDE = 1024
ALPHA = 0.6


def stitch(
    maps: list[NDArray[np.float32]],
    coords: list[tuple[int, int]],
    mode: str,
    shape: tuple[int, int],
    robust: bool = False,
) -> NDArray[np.float32]:
    """H x W map in [0, 1] from patch maps at (top, left) ``coords``.

    ``robust`` (attention rollout) scales between the 50th and 99.5th percentile of the scored
    area instead of min-max, so one outlier patch does not wash out the rest of the map.
    """
    height, width = shape
    if not maps:
        return np.zeros(shape, dtype=np.float32)
    if mode == "resize":
        single = Image.fromarray(maps[0].astype(np.float32), mode="F")
        canvas = np.asarray(single.resize((width, height), Image.Resampling.BILINEAR), np.float32)
        scored = np.ones(shape, dtype=bool)
    else:
        canvas = np.zeros(shape, dtype=np.float32)
        scored = np.zeros(shape, dtype=bool)
        for heat, (top, left) in zip(maps, coords, strict=True):
            size_h, size_w = heat.shape
            canvas[top : top + size_h, left : left + size_w] = heat
            scored[top : top + size_h, left : left + size_w] = True
    values = canvas[scored]
    if robust:
        low, high = float(np.percentile(values, 50)), float(np.percentile(values, 99.5))
    else:
        low, high = float(values.min()), float(values.max())
    out = np.zeros(shape, dtype=np.float32)
    if high > low:
        out[scored] = np.clip((values - low) / (high - low), 0.0, 1.0)
    return out


def colormap(heat: NDArray[np.float32]) -> NDArray[np.uint8]:
    """Blue -> cyan -> yellow -> red ("jet"-like) for values in [0, 1]."""
    four = 4.0 * heat
    red = np.clip(np.minimum(four - 1.5, -four + 4.5), 0, 1)
    green = np.clip(np.minimum(four - 0.5, -four + 3.5), 0, 1)
    blue = np.clip(np.minimum(four + 0.5, -four + 2.5), 0, 1)
    return np.asarray(np.stack([red, green, blue], axis=-1) * 255, dtype=np.uint8)


def overlay(rgb: NDArray[np.uint8], heat: NDArray[np.float32]) -> NDArray[np.uint8]:
    """Blend the colour map over the image with opacity proportional to the heat."""
    alpha = (ALPHA * heat)[..., None]
    blended = rgb.astype(np.float32) * (1 - alpha) + colormap(heat).astype(np.float32) * alpha
    return np.asarray(np.clip(blended, 0, 255), dtype=np.uint8)


def save_overlay(rgb: NDArray[np.uint8], heat: NDArray[np.float32], path: Path) -> Path:
    image = Image.fromarray(overlay(rgb, heat))
    scale = MAX_SIDE / max(image.size)
    if scale < 1:
        size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
        image = image.resize(size, Image.Resampling.BILINEAR)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG")
    return path
