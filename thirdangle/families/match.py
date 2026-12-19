"""F2 Match: which isometric picture (A-D) shows the part in the three-view drawing?

Tests correspondence between orthographic views and a 3D shape. Distractors are the
mirror image and near-miss parts with one cube moved. Certificate: each distractor
provably draws differently in at least one orthographic view (exact visible-edge
comparison), is not the same part in another orientation, and its picture is
visually distinct from every other option (raster difference).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import render, voxel
from ..items import Item, sha256_file
from .common import iso_png, raster_diff, stack_images

LEVELS = {1: (5, 7, 3), 2: (8, 10, 4), 3: (11, 13, 4), 4: (14, 17, 4)}
LETTERS = "ABCD"

QUESTION = (
    "The top part of the image is a third-angle orthographic drawing (front, top and right-side views; "
    "dashed lines are hidden edges) of a part built from identical cubes. Below it are four isometric "
    "pictures labelled A, B, C and D, all seen from the front-right-top. Exactly one shows the part in the "
    "drawing. Which one? Answer with a single letter: A, B, C or D."
)


def _moved_variants(part, rng, k=30):
    cells = set(part)
    tops = [c for c in cells if (c[0], c[1], c[2] + 1) not in cells]
    out = []
    for _ in range(k * 4):
        if len(out) >= k:
            break
        rem = tops[int(rng.integers(len(tops)))]
        rest = cells - {rem}
        # candidate spots: on top of a column, or a new ground cell next to the footprint
        cols = {(x, y) for x, y, _ in rest}
        spots = []
        for (x, y) in cols:
            h = max(z for (a, b, z) in rest if (a, b) == (x, y))
            spots.append((x, y, h + 1))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, y + dy) not in cols:
                    spots.append((x + dx, y + dy, 0))
        add = spots[int(rng.integers(len(spots)))]
        new = rest | {add}
        if add == rem or not voxel.is_connected(new):
            continue
        out.append(voxel.normalize(new))
    return out


def make(seed: int, level: int, out_dir: Path, idx: int, shift: int = 0, scene_out: dict | None = None) -> Item:
    rng = np.random.default_rng(seed)
    lo_n, hi_n, grid = LEVELS[level]
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    item_id = f"match-L{level}-{idx:04d}"
    tmp = img_dir / f"_{item_id}_tmp.png"
    unit = 26
    for _attempt in range(200):
        part = voxel.gen_block_part(rng, int(rng.integers(lo_n, hi_n + 1)), grid)
        sig = voxel.drawing_signature(part)
        cands = []
        if voxel.is_chiral(part):
            cands.append(("mirror", voxel.mirror(part)))
        cands += [("moved", v) for v in _moved_variants(part, rng)]
        chosen = []
        pics = {"answer": iso_png(part, tmp, unit)}
        for kind, d in cands:
            if len(chosen) == 3:
                break
            if voxel.drawing_signature(d) == sig:
                continue  # would draw the same: not provably wrong
            if voxel.same_up_to_rotation(d, part):
                continue  # same physical part
            if any(voxel.same_up_to_rotation(d, c) for _, c in chosen):
                continue
            pic = iso_png(d, tmp, unit)
            if min(raster_diff(pic, p) for p in pics.values()) < 150:
                continue  # looks identical to another option
            pics[f"d{len(chosen)}"] = pic
            chosen.append((kind, d))
        if len(chosen) == 3:
            break
    else:
        raise RuntimeError(f"no valid match item for seed {seed}")
    tmp.unlink(missing_ok=True)

    answer_pos = int(rng.integers(4))
    options = [d for _, d in chosen]
    kinds = [k for k, _ in chosen]
    options.insert(answer_pos, part)
    kinds.insert(answer_pos, "answer")
    if shift:  # circular evaluation: rotate option order, same drawing
        options = options[-shift:] + options[:-shift]
        kinds = kinds[-shift:] + kinds[:-shift]
        answer_pos = (answer_pos + shift) % 4
        item_id = f"{item_id}-c{shift}"

    sheet_path = img_dir / f"_{item_id}_sheet.png"
    render.three_view_sheet(part, unit=30, labels=True).png(str(sheet_path))
    from PIL import Image
    sheet = Image.open(sheet_path).convert("RGB")
    ws = [render.iso_extent(o, unit) for o in options]
    size = (int(max(w for w, _ in ws) + 40), int(max(h for _, h in ws) + 80))
    opt_imgs = [iso_png(o, img_dir / f"_{item_id}_{L}.png", unit, L, size=size) for o, L in zip(options, LETTERS)]
    img = stack_images([[sheet], opt_imgs], gap=24)
    path = img_dir / f"{item_id}.png"
    img.save(path)
    sheet_path.unlink()
    for L in LETTERS:
        (img_dir / f"_{item_id}_{L}.png").unlink()

    if scene_out is not None:
        srt = lambda c: sorted(tuple(int(v) for v in x) for x in c)  # noqa: E731
        scene_out["objects"] = [{"label": "answer part", "cells": srt(part)}] + [
            {"label": L, "cells": srt(o)} for L, o in zip(LETTERS, options)]
        scene_out["sheet"] = {"cells": srt(part), "convention": "third", "cut": None}
    return Item(
        id=item_id, family="match", level=level, seed=seed, question=QUESTION,
        answer=LETTERS[answer_pos], answer_type="choice", options=list(LETTERS), image=f"images/{item_id}.png",
        dials={"shift": shift, "cubes": len(part), "grid": grid, "distractors": kinds, "convention": "third"},
        certificate={"distractors_draw_differently": True, "distractors_not_rotations": True,
                     "options_visually_distinct": True, "min_raster_diff_px": 150},
        text_only="", image_sha256=sha256_file(path),
    )
