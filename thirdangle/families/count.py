"""F1 Count: how many cubes make the part shown in a three-view drawing?

Tests combining orthographic views into 3D. Certificate: CP-SAT proves that every
part matching the three silhouettes (with no overhangs, as the question states)
has exactly the same number of cubes, and that number equals the generator's count.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import certify, render, voxel
from ..items import Item, sha256_file
from .common import grid_text

LEVELS = {1: (4, 6, 3), 2: (7, 9, 4), 3: (10, 13, 4), 4: (14, 18, 5)}  # min cubes, max cubes, grid

QUESTION = (
    "This is a third-angle orthographic drawing (front, top and right-side views; dashed lines are hidden edges) "
    "of a part built from identical unit cubes. Every cube rests on the ground or on another cube (no overhangs). "
    "How many cubes does the part contain? Answer with a single integer."
)


def make(seed: int, level: int, out_dir: Path, idx: int, convention: str = "third",
         scene_out: dict | None = None) -> Item:
    rng = np.random.default_rng(seed)
    lo_n, hi_n, grid = LEVELS[level]
    for _attempt in range(300):
        n = int(rng.integers(lo_n, hi_n + 1))
        try:
            part = voxel.gen_block_part(rng, n, grid)
        except RuntimeError:
            continue
        lo, hi = certify.count_bounds(part, no_overhang=True)
        if lo == hi == len(part):
            break
    else:
        raise RuntimeError(f"no forced-count part for seed {seed}")

    item_id = f"count-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    render.three_view_sheet(part, unit=34, convention=convention).png(str(path))

    X, Y, Z = voxel.dims(part)
    sil = {v: voxel.silhouette(part, v) for v in ("front", "top", "right")}
    text_only = (
        "A part is built from identical unit cubes; every cube rests on the ground or on another cube (no overhangs). "
        "Its three orthographic silhouettes are given as grids ('#' = covered, rows listed top to bottom).\n"
        f"FRONT view (columns = x left to right, rows = height):\n{grid_text(sil['front'], X, Z)}\n"
        f"TOP view (columns = x left to right, rows = depth, back row first):\n{grid_text(sil['top'], X, Y)}\n"
        f"RIGHT view (columns = depth front to back, rows = height):\n{grid_text(sil['right'], Y, Z)}\n"
        "How many cubes does the part contain? Answer with a single integer."
    )
    if scene_out is not None:
        cells = sorted(tuple(int(v) for v in c) for c in part)
        scene_out["objects"] = [{"label": "part", "cells": cells}]
        scene_out["sheet"] = {"cells": cells, "convention": convention, "cut": None}
    return Item(
        id=item_id, family="count", level=level, seed=seed, question=QUESTION.replace(
            "third-angle", f"{convention}-angle"), answer=str(len(part)), answer_type="int",
        image=f"images/{item_id}.png",
        dials={"cubes": len(part), "grid": grid, "convention": convention, "hidden_lines": True,
               "dims": [X, Y, Z]},
        certificate={"cpsat_min": lo, "cpsat_max": hi, "generator_count": len(part), "forced": True},
        text_only=text_only, image_sha256=sha256_file(path),
    )
