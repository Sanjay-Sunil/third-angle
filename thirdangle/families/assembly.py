"""F5 Assembly: which piece (A-D) completes the given piece into a solid block?

Tests 3D fit reasoning with rotation. Certificate: exhaustive search over all 24
rotations and positions proves the correct piece tiles the block with the given one,
and that no distractor can; every cube of every piece is visible.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import certify, render, voxel
from ..items import Item, sha256_file
from .common import NON_IDENTITY, iso_png, stack_images

LEVELS = {1: ((2, 2, 3), False), 2: ((3, 2, 2), True), 3: ((3, 3, 2), True), 4: ((4, 2, 2), True)}
LETTERS = "ABCD"


def _split(box, rng):
    bx, by, bz = box
    full = {(x, y, z) for x in range(bx) for y in range(by) for z in range(bz)}
    for _ in range(200):
        target = int(rng.integers(len(full) // 3, 2 * len(full) // 3 + 1))
        start = list(full)[int(rng.integers(len(full)))]
        piece = {start}
        while len(piece) < target:
            x, y, z = list(piece)[int(rng.integers(len(piece)))]
            dx, dy, dz = voxel.NEIGHBOURS[int(rng.integers(6))]
            n = (x + dx, y + dy, z + dz)
            if n in full:
                piece.add(n)
        rest = full - piece
        if voxel.is_connected(rest) and voxel.is_connected(piece):
            return voxel.normalize(piece), voxel.normalize(rest)
    raise RuntimeError("no split")


def _near_misses(q, rng, k=20):
    cells = set(q)
    out = []
    for _ in range(k * 3):
        rem = list(cells)[int(rng.integers(len(cells)))]
        rest = cells - {rem}
        x, y, z = list(rest)[int(rng.integers(len(rest)))]
        dx, dy, dz = voxel.NEIGHBOURS[int(rng.integers(6))]
        new = rest | {(x + dx, y + dy, z + dz)}
        if len(new) == len(cells) and voxel.is_connected(new):
            out.append(voxel.normalize(new))
    return out


def make(seed: int, level: int, out_dir: Path, idx: int, scene_out: dict | None = None) -> Item:
    rng = np.random.default_rng(seed)
    box, rotate_opts = LEVELS[level]
    for _attempt in range(400):
        p, q = _split(box, rng)
        if voxel.visible_cubes(p) != set(p):
            continue  # cheap visibility check first
        if not certify.fits_into_box(p, q, box):
            raise AssertionError("split does not refit")
        cands = ([voxel.mirror(q)] if voxel.is_chiral(q) else []) + _near_misses(q, rng)
        dis = []
        for d in cands:
            if len(dis) == 3:
                break
            if any(voxel.same_up_to_rotation(d, e) for e in dis + [q]):
                continue
            if certify.fits_into_box(p, d, box):
                continue  # would also be a valid answer
            dis.append(d)
        if len(dis) < 3:
            continue
        opts = dis[:]
        pos = int(rng.integers(4))
        opts.insert(pos, q)
        if rotate_opts:  # turn each option to an orientation where every cube shows
            turned = []
            for o in opts:
                order = rng.permutation(len(NON_IDENTITY))
                pick = next((voxel.rotate(o, NON_IDENTITY[int(j)]) for j in order
                             if voxel.visible_cubes(voxel.rotate(o, NON_IDENTITY[int(j)])) ==
                             set(voxel.rotate(o, NON_IDENTITY[int(j)]))), None)
                turned.append(pick)
            if any(t is None for t in turned):
                continue
            opts = turned
        if all(voxel.visible_cubes(o) == set(o) for o in opts):
            break
    else:
        raise RuntimeError(f"no assembly item for seed {seed}")

    item_id = f"assembly-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    unit = 28
    ext = [render.iso_extent(o, unit) for o in opts + [p]]
    size = (int(max(w for w, _ in ext) + 50), int(max(h for _, h in ext) + 90))
    top = iso_png(p, img_dir / f"_{item_id}_P.png", unit, "GIVEN PIECE", size=(size[0] + 80, size[1]))
    imgs = [iso_png(o, img_dir / f"_{item_id}_{L}.png", unit, L, size=size) for o, L in zip(opts, LETTERS)]
    img = stack_images([[top], imgs], gap=24)
    path = img_dir / f"{item_id}.png"
    img.save(path)
    for L in "P" + LETTERS:
        (img_dir / f"_{item_id}_{L}.png").unlink()
    bx, by, bz = box
    q_text = (f"The GIVEN PIECE and exactly one of the pieces A, B, C or D fit together to form a solid "
              f"{bx} x {by} x {bz} block of identical cubes, with no gaps or overlaps. Pieces may be turned "
              f"{'(the options are shown turned)' if rotate_opts else '(the options are shown in their fitting orientation)'}, "
              "but not mirrored. Which piece completes the block? Answer with a single letter.")
    if scene_out is not None:
        srt = lambda c: sorted(tuple(int(v) for v in x) for x in c)  # noqa: E731
        scene_out["objects"] = [{"label": "given piece", "cells": srt(p)}] + [
            {"label": L, "cells": srt(o)} for L, o in zip(LETTERS, opts)]
        scene_out["sheet"] = None
    return Item(
        id=item_id, family="assembly", level=level, seed=seed, question=q_text, answer=LETTERS[pos],
        answer_type="choice", options=list(LETTERS), image=f"images/{item_id}.png",
        dials={"box": list(box), "rotated_options": rotate_opts, "given_cubes": len(p)},
        certificate={"answer_fits_exhaustive": True, "distractors_cannot_fit": True, "all_cubes_visible": True},
        image_sha256=sha256_file(path),
    )
