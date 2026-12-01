"""Shared helpers for task families."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .. import render, voxel


def rotations_about(axis: int) -> list[np.ndarray]:
    """Non-identity rotations that keep the given axis fixed."""
    out = []
    for R in voxel.ROTATIONS:
        e = np.zeros(3, dtype=int)
        e[axis] = 1
        if (R @ e == e).all() and not (R == voxel.IDENTITY).all():
            out.append(R)
    return out


NON_IDENTITY = [R for R in voxel.ROTATIONS if not (R == voxel.IDENTITY).all()]


def grid_text(cells: set, w: int, h: int) -> str:
    """Rows top to bottom, '#' filled, '.' empty."""
    rows = []
    for b in range(h - 1, -1, -1):
        rows.append("".join("#" if (a, b) in cells else "." for a in range(w)))
    return "\n".join(rows)


def iso_png(cells, path: Path, unit: float = 30, label: str | None = None, pad: int = 30, size=None,
            shaded: bool = True, view_dir=render.ISO_DIR) -> Image.Image:
    w, h = render.iso_extent(cells, unit, view_dir)
    W, H = size if size else (w + 2 * pad, h + 2 * pad + (40 if label else 0))
    cv = render.Canvas(W, H)
    render.iso_picture(cv, cells, W / 2, (H - (40 if label else 0)) / 2, unit, view_dir=view_dir, shaded=shaded)
    if label:
        cv.text(W / 2, H - 14, label, size=20, weight="bold")
    cv.png(str(path))
    return Image.open(path).convert("RGB")


def stack_images(rows: list[list[Image.Image]], gap: int = 16, bg="white") -> Image.Image:
    row_imgs = []
    for row in rows:
        W = sum(i.width for i in row) + gap * (len(row) - 1)
        H = max(i.height for i in row)
        r = Image.new("RGB", (W, H), bg)
        x = 0
        for i in row:
            r.paste(i, (x, (H - i.height) // 2))
            x += i.width + gap
        row_imgs.append(r)
    W = max(r.width for r in row_imgs)
    H = sum(r.height for r in row_imgs) + gap * (len(row_imgs) - 1)
    out = Image.new("RGB", (W, H), bg)
    y = 0
    for r in row_imgs:
        out.paste(r, ((W - r.width) // 2, y))
        y += r.height + gap
    return out


def raster_diff(a: Image.Image, b: Image.Image) -> int:
    """Number of differing pixels after padding to a common size (visual distinctness test)."""
    W, H = max(a.width, b.width), max(a.height, b.height)
    pa = Image.new("L", (W, H), 255)
    pb = Image.new("L", (W, H), 255)
    pa.paste(a.convert("L"), ((W - a.width) // 2, (H - a.height) // 2))
    pb.paste(b.convert("L"), ((W - b.width) // 2, (H - b.height) // 2))
    return int((np.abs(np.asarray(pa, int) - np.asarray(pb, int)) > 40).sum())
