"""F4 Section: which hatched shape (A-D) is the cross-section A-A marked on the drawing?

Tests reading a cutting-plane line and slicing a 3D part mentally. Certificate: CP-SAT
proves every part that matches the drawing (silhouettes, no overhangs) has the same
section, so the drawing decides it; distractors are different shapes (other cuts,
mirror image, one cell changed).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .. import certify, render, voxel
from ..items import Item, sha256_file
from .common import stack_images

LEVELS = {1: (7, 9, 4, "z"), 2: (10, 14, 4, "z"), 3: (10, 14, 4, "x"), 4: (14, 18, 5, "x")}
LETTERS = "ABCD"
ORIENT = {"z": "TOP view (seen from above)", "x": "RIGHT SIDE view (seen from the right)"}


def _norm2(s):
    s = list(s)
    mu, mv = min(a for a, _ in s), min(b for _, b in s)
    return frozenset((a - mu, b - mv) for a, b in s)


def _distractors(part, cut, truth, rng):
    axis, k = cut
    n = voxel.dims(part)[2 if axis == "z" else 0]
    cands = [certify.section_cells(part, (axis, j)) for j in range(n) if j != k]
    w = max(u for u, _ in truth)
    cands.append(frozenset((w - u, v) for u, v in truth))  # mirror image
    cells = list(truth)
    for _ in range(6):  # one cell added or removed
        t = set(truth)
        if rng.random() < 0.5 and len(t) > 2:
            t.discard(cells[int(rng.integers(len(cells)))])
        else:
            u, v = cells[int(rng.integers(len(cells)))]
            du, dv = [(1, 0), (-1, 0), (0, 1), (0, -1)][int(rng.integers(4))]
            t.add((u + du, v + dv))
        cands.append(frozenset(t))
    out, seen = [], {_norm2(truth)}
    for c in cands:
        if c and _norm2(c) not in seen:
            seen.add(_norm2(c))
            out.append(_norm2(c))
    rng.shuffle(out)
    return out[:3]


def make(seed: int, level: int, out_dir: Path, idx: int, scene_out: dict | None = None) -> Item:
    rng = np.random.default_rng(seed)
    lo_n, hi_n, grid, axis = LEVELS[level]
    for _attempt in range(300):
        part = voxel.gen_block_part(rng, int(rng.integers(lo_n, hi_n + 1)), grid)
        n = voxel.dims(part)[2 if axis == "z" else 0]
        if n < 2:
            continue
        k = int(rng.integers(n))
        cut = (axis, k)
        truth = certify.section_cells(part, cut)
        if len(truth) < 2 or not certify.section_forced(part, cut):
            continue
        dis = _distractors(part, cut, truth, rng)
        if len(dis) == 3:
            break
    else:
        raise RuntimeError(f"no section item for seed {seed}")

    item_id = f"section-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    pos = int(rng.integers(4))
    options = list(dis)
    options.insert(pos, _norm2(truth))
    sheet_p = img_dir / f"_{item_id}_s.png"
    render.three_view_sheet(part, unit=30, cut=cut).png(str(sheet_p))
    unit = 26
    W = int(max(max(u for u, _ in o) + 1 for o in options) * unit + 40)
    H = int(max(max(v for _, v in o) + 1 for o in options) * unit + 70)
    opt_imgs = []
    for o, L in zip(options, LETTERS):
        cv = render.Canvas(W, H)
        render.section_shape(cv, o, 20, H - 50, unit, L)
        p = img_dir / f"_{item_id}_{L}.png"
        cv.png(str(p))
        opt_imgs.append(Image.open(p).convert("RGB"))
        p.unlink()
    img = stack_images([[Image.open(sheet_p).convert("RGB")], opt_imgs], gap=24)
    sheet_p.unlink()
    path = img_dir / f"{item_id}.png"
    img.save(path)
    q = ("The top of the image is a third-angle orthographic drawing (front, top and right-side views; dashed lines "
         "are hidden edges) of a part built from identical cubes, with no overhangs. The chain line marked A-A is a "
         "cutting plane; the arrows show the viewing direction. Which hatched shape (A, B, C or D) is the "
         f"cross-section A-A, drawn in the same orientation as the {ORIENT[axis]}? Answer with a single letter.")
    if scene_out is not None:
        cells = sorted(tuple(int(v) for v in c) for c in part)
        scene_out["objects"] = [{"label": "part", "cells": cells}]
        scene_out["sheet"] = {"cells": cells, "convention": "third", "cut": cut}
    return Item(
        id=item_id, family="section", level=level, seed=seed, question=q, answer=LETTERS[pos], answer_type="choice",
        options=list(LETTERS), image=f"images/{item_id}.png",
        dials={"cut_axis": axis, "cut_index": k, "cubes": len(part), "grid": grid},
        certificate={"section_forced_cpsat": True, "distractors_distinct": True},
        image_sha256=sha256_file(path),
    )
