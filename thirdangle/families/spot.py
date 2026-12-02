"""F8 Spot the drawing error: which view is wrong?

Targets fine-grained discrimination. L1: Drawing 2 is a copy of a large part's Drawing 1
(22-27 cubes) with one short hidden-line dash left out. L2-L4: one view of a three-view
drawing shows a part with one cube added or removed, preferring changes that show only in
hidden lines; the reader must find it against a picture taken from another side of the part
(front-left shaded at L2, rear-left line-only at L3, rear-right line-only at L4), so the
picture must be mentally rotated. Certificate: exact
line-set comparison per view (the wrong view differs, the other two are identical), and
at L3-L4 every cube is visible in the picture, so the picture fixes the part.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .. import render, voxel
from ..items import Item, sha256_file
from .common import iso_png, stack_images

VIEWS = ("front", "top", "right")
PIC_SIDE = {(1.0, -1.0, 1.0): "front-right", (-1.0, -1.0, 1.0): "front-left", (-1.0, 1.0, 1.0): "back-left",
            (1.0, 1.0, 1.0): "back-right"}
NAMES = {"front": "FRONT", "top": "TOP", "right": "RIGHT SIDE"}
LEVELS = {1: (22, 28, 6), 2: (11, 14, 4), 3: (12, 15, 4), 4: (13, 16, 5)}  # cubes, grid


def _lines(cells):
    return {v: render.view_lines(cells, v) for v in VIEWS}


def _sheet(lines, dims, unit=28, title=None):
    """Third-angle three-view layout drawn from explicit (visible, hidden) line sets."""
    X, Y, Z = dims
    gap, margin, top_h = 1.6 * unit, 1.2 * unit, 34 if title else 0
    W = margin * 2 + X * unit + gap + Y * unit
    H = margin * 2 + Z * unit + gap + Y * unit + top_h + 30
    cv = render.Canvas(W, H)
    if title:
        cv.text(margin, 24, title, size=15, anchor="start", weight="bold")
    fx, rx = margin, margin + X * unit + gap
    tb = margin + top_h + Y * unit
    fb = tb + gap + Z * unit
    origin = {"top": (fx, tb), "front": (fx, fb), "right": (rx, fb)}
    for v in VIEWS:
        ox, oy = origin[v]
        vis, hid = lines[v]
        for kind, keys in (("h", hid), ("v", vis)):
            for kk, a, b in sorted(keys):
                x1, y1 = ox + a * unit, oy - b * unit
                x2, y2 = (x1, y1 - unit) if kk == "v" else (x1 + unit, y1)
                if kind == "h":
                    cv.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{render.HIDDEN}" '
                           f'stroke-width="1.54" stroke-dasharray="{unit * 0.18:.1f},{unit * 0.12:.1f}"/>')
                else:
                    cv.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{render.INK}" '
                           f'stroke-width="2.2" stroke-linecap="square"/>')
    lab = {"top": (fx + X * unit / 2, tb - Y * unit - 8), "front": (fx + X * unit / 2, fb + 20),
           "right": (rx + Y * unit / 2, fb + 20)}
    for v, (x, y) in lab.items():
        cv.text(x, y, NAMES[v], size=12, fill="#333333")
    return cv


def _run(seg, keys):
    """The whole straight run of unit segments containing seg."""
    kind, a, b = seg
    run = {seg}
    for step in (1, -1):
        k = 1
        while True:
            nxt = (kind, a, b + step * k) if kind == "v" else (kind, a + step * k, b)
            if nxt not in keys:
                break
            run.add(nxt)
            k += 1
    return run


def _neighbours(part):
    out = set()
    for x, y, z in part:
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)):
            c = (x + d[0], y + d[1], z + d[2])
            if c not in part and min(c) >= 0 and (c[2] == 0 or (c[0], c[1], c[2] - 1) in part):
                out.add(c)
    return sorted(out)


def make(seed: int, level: int, out_dir: Path, idx: int) -> Item:
    rng = np.random.default_rng(seed)
    lo, hi, grid = LEVELS[level]
    pic_dir = {2: (-1.0, -1.0, 1.0), 3: (-1.0, 1.0, 1.0), 4: (1.0, 1.0, 1.0)}.get(level, render.ISO_DIR)
    item_id = f"spot-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    wrong = VIEWS[int(rng.integers(3))]
    for _attempt in range(3000):
        part = voxel.normalize(voxel.gen_block_part(rng, int(rng.integers(lo, hi + 1)), grid))
        true = _lines(part)
        dims = voxel.dims(part)
        if level == 1:  # the error goes in a view that has hidden lines
            hv = [v for v in VIEWS if true[v][1]]
            if not hv:
                continue
            wrong = hv[int(rng.integers(len(hv)))]
        if level == 1:
            vis, hid = true[wrong]
            cut = {sorted(hid)[int(rng.integers(len(hid)))]}
            shown = dict(true)
            shown[wrong] = (vis, hid - cut)
            change = {"removed_segments": 1, "kind": "hidden"}
            break
        # L2-L4: one view drawn from a part with one cube added or removed
        if voxel.visible_cubes(part, pic_dir) != set(part):
            continue
        cands = [("add", c) for c in _neighbours(part)]
        cands += [("remove", c) for c in part if (c[0], c[1], c[2] + 1) not in part
                  and len(part) > 2 and voxel.is_connected(set(part) - {c})]
        order = rng.permutation(len(cands))
        pick = None
        for i in order:
            op, c = cands[i]
            alt = (set(part) | {c}) if op == "add" else (set(part) - {c})
            v, h = render.view_lines(alt, wrong) if voxel.dims(alt) == dims else (None, None)
            if v is None or (v, h) == true[wrong]:
                continue
            if v != true[wrong][0]:
                if pick is None:
                    pick = (op, c, (v, h), False)
                continue
            pick = (op, c, (v, h), True)
            break
        if pick is None:
            continue
        op, c, bad, hidden_only = pick
        shown = dict(true)
        shown[wrong] = bad
        change = {"op": op, "hidden_only": hidden_only}
        break
    else:
        raise RuntimeError(f"no spot item for seed {seed}")

    diffs = [v for v in VIEWS if shown[v] != true[v]]
    path = img_dir / f"{item_id}.png"
    if level == 1:
        a = img_dir / f"_{item_id}_a.png"
        b = img_dir / f"_{item_id}_b.png"
        _sheet(true, dims, title="DRAWING 1 (checked)").png(str(a))
        _sheet(shown, dims, title="DRAWING 2 (copy)").png(str(b))
        img = stack_images([[Image.open(a).convert("RGB"), Image.open(b).convert("RGB")]], gap=40)
        a.unlink()
        b.unlink()
        q = ("The image shows two third-angle three-view drawings (front, top, right side; dashed lines are hidden "
             "edges). Drawing 2 was copied from Drawing 1 and contains exactly one copying error. In which view of "
             "Drawing 2 is the error? Answer with one of: front, top, right.")
    else:
        s = img_dir / f"_{item_id}_s.png"
        p = img_dir / f"_{item_id}_p.png"
        _sheet(shown, dims).png(str(s))
        pic = iso_png(part, p, unit=30, shaded=level == 2, view_dir=pic_dir)
        img = stack_images([[pic, Image.open(s).convert("RGB")]], gap=40)
        s.unlink()
        p.unlink()
        side = PIC_SIDE[tuple(pic_dir)]
        q = ("On the left is a picture of a part built from identical cubes (every cube is visible; nothing is hidden "
             f"behind), seen from above at its {side} corner (the FRONT view looks at the part's front face). On the right is a third-angle three-view drawing of it (front, top, right side; dashed lines "
             "are hidden edges). Exactly one of the three views is drawn wrongly and does not match the part in the "
             "picture. Which view is wrong? Answer with one of: front, top, right.")
    img.save(path)
    return Item(
        id=item_id, family="spot", level=level, seed=seed, question=q, answer=wrong, answer_type="view",
        options=list(VIEWS), image=f"images/{item_id}.png",
        dials={"cubes": len(part), **change},
        certificate={"differing_views": diffs, "all_cubes_visible": level >= 2},
        image_sha256=sha256_file(path),
    )
