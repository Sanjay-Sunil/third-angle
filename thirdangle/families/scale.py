"""F9 Scale reading: the drawing is to scale and one dimension is given; how long is the other?

Targets metric geometric accuracy: the answer needs a length ratio read off a dense sheet
(18-29 cubes on a 6x6 grid, odd millimetre pitches). The given dimension is a short partial
width; the asked one is longer. L1: a width in the front view. L2: a height. L3: a depth in
the top view. L4: a height ending on a hidden (dashed) line. Certificate: the generator's lengths in
cube units, re-measured from the drawn extension lines.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import render, voxel
from ..items import Item, sha256_file

PITCH = {1: (13, 17, 19, 23), 2: (13, 17, 19, 23), 3: (11, 13, 17, 19), 4: (7, 11, 13, 17)}
U = 24  # px per cube


def _arrow(cv, x, y, dx, dy):
    s = 9
    px, py = -dy, dx
    cv.add(f'<polygon points="{x:.1f},{y:.1f} {x - dx * s + px * s * 0.35:.1f},{y - dy * s + py * s * 0.35:.1f} '
           f'{x - dx * s - px * s * 0.35:.1f},{y - dy * s - py * s * 0.35:.1f}" fill="{render.INK}"/>')


def dim_h(cv, x1, x2, y_feat, y_dim, text):
    for x in (x1, x2):
        cv.add(f'<line x1="{x:.1f}" y1="{y_feat + (4 if y_dim > y_feat else -4):.1f}" x2="{x:.1f}" '
               f'y2="{y_dim + (6 if y_dim > y_feat else -6):.1f}" stroke="{render.INK}" stroke-width="0.9"/>')
    cv.add(f'<line x1="{x1:.1f}" y1="{y_dim:.1f}" x2="{x2:.1f}" y2="{y_dim:.1f}" stroke="{render.INK}" stroke-width="0.9"/>')
    _arrow(cv, x1, y_dim, -1, 0)
    _arrow(cv, x2, y_dim, 1, 0)
    cv.text((x1 + x2) / 2, y_dim - 5, text, size=14, weight="bold")


def dim_v(cv, y1, y2, x_feat, x_dim, text):
    for y in (y1, y2):
        cv.add(f'<line x1="{x_feat - 4:.1f}" y1="{y:.1f}" x2="{x_dim - 6:.1f}" y2="{y:.1f}" '
               f'stroke="{render.INK}" stroke-width="0.9"/>')
    cv.add(f'<line x1="{x_dim:.1f}" y1="{y1:.1f}" x2="{x_dim:.1f}" y2="{y2:.1f}" stroke="{render.INK}" stroke-width="0.9"/>')
    _arrow(cv, x_dim, min(y1, y2), 0, -1)
    _arrow(cv, x_dim, max(y1, y2), 0, 1)
    cv.text(x_dim - 8, (y1 + y2) / 2 + 5, text, size=14, anchor="end", weight="bold")


def _positions(keys, kind):
    """Lattice coordinates where lines of the given kind sit ('v' -> u values, 'h' -> v values)."""
    return sorted({k[1] if kind == "v" else k[2] for k in keys if k[0] == kind})


def make(seed: int, level: int, out_dir: Path, idx: int) -> Item:
    rng = np.random.default_rng(seed)
    pitch = int(rng.choice(PITCH[level]))
    for _attempt in range(400):
        part = voxel.normalize(voxel.gen_block_part(rng, int(rng.integers(18, 30)), 6))
        X, Y, Z = voxel.dims(part)
        fv, fh = render.view_lines(part, "front")
        tv, th = render.view_lines(part, "top")
        us = _positions(fv, "v")
        sub = [(a, b) for a in us for b in us if 0 < b - a <= 2]
        if not sub:
            continue
        given = sub[int(rng.integers(len(sub)))]  # a short partial width in the front view
        gl = given[1] - given[0]
        if level == 1:
            us = _positions(fv, "v")
            pairs = [(a, b) for a in us for b in us if b - a > gl + 1]
            asked_kind = "front_width"
        elif level == 2:
            vs = _positions(fv, "h")
            pairs = [(a, b) for a in vs for b in vs if b - a > gl and b - a != gl]
            asked_kind = "front_height"
        elif level == 3:
            vs = _positions(tv, "h")
            pairs = [(a, b) for a in vs for b in vs if b - a > gl and b - a != gl]
            asked_kind = "top_depth"
        else:
            vis_h = _positions(fv, "h")
            hid_h = [v for v in _positions(fh, "h") if v not in vis_h]
            pairs = [(a, b) for a in vis_h + hid_h for b in vis_h + hid_h
                     if a < b and (a in hid_h or b in hid_h)]
            pairs = [p for p in pairs if p[1] - p[0] > gl]
            asked_kind = "front_height_hidden"
        if pairs and min(X, Y, Z) >= 2:
            asked = pairs[int(rng.integers(len(pairs)))]
            break
    else:
        raise RuntimeError(f"no scale item for seed {seed}")

    margin, gap = 110, 90
    W = max(520, margin * 2 + X * U)
    H = margin + Y * U + gap + Z * U + margin
    cv = render.Canvas(W, H)
    fx = margin
    tb = margin * 0.7 + Y * U
    fb = tb + gap + Z * U
    render.draw_view(cv, part, "top", fx, tb, U)
    render.draw_view(cv, part, "front", fx, fb, U)
    cv.text(fx + X * U / 2, tb - Y * U - 10, "TOP", size=12, fill="#333333")
    cv.text(fx + X * U + 40, fb - Z * U / 2, "FRONT", size=12, fill="#333333")
    cv.text(18, H - 14, "THIRD-ANGLE PROJECTION - DRAWN TO SCALE - DIMENSIONS IN mm", size=11, anchor="start",
            fill="#333333")
    gmm = (given[1] - given[0]) * pitch
    gx1, gx2 = fx + given[0] * U, fx + given[1] * U
    dim_h(cv, gx1, gx2, fb, fb + 45, str(gmm))
    a, b = asked
    if asked_kind == "front_width":
        ax1, ax2 = fx + a * U, fx + b * U
        dim_h(cv, ax1, ax2, fb - Z * U, fb - Z * U - 30, "?")
        measured = ax2 - ax1
    elif asked_kind in ("front_height", "front_height_hidden"):
        ay1, ay2 = fb - a * U, fb - b * U
        dim_v(cv, ay1, ay2, fx, fx - 40, "?")
        measured = ay1 - ay2
    else:
        ay1, ay2 = tb - a * U, tb - b * U
        dim_v(cv, ay1, ay2, fx, fx - 40, "?")
        measured = ay1 - ay2
    answer = (b - a) * pitch
    remeasured = round(measured / (gx2 - gx1) * gmm)

    item_id = f"scale-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    cv.png(str(path))
    q = ("The image is a third-angle engineering drawing (top view above the front view; dashed lines are hidden "
         f"edges) of a part made of identical cubes, drawn exactly to scale. One dimension is given in mm "
         "({}). What length in mm is the dimension marked '?'? Answer with a single integer.".format(gmm))
    return Item(
        id=item_id, family="scale", level=level, seed=seed, question=q, answer=str(answer), answer_type="int",
        image=f"images/{item_id}.png",
        dials={"pitch_mm": pitch, "given_units": given[1] - given[0], "asked_units": b - a, "asked": asked_kind},
        certificate={"generator_mm": answer, "remeasured_mm": remeasured},
        image_sha256=sha256_file(path),
    )
