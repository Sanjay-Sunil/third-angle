"""F6 Bolt circle: how many holes (or teeth) does this part have?

Targets counterfactual counting: models answer with the count they expect for a familiar
part (flanges have 4, 6 or 8 holes; patterns are complete) instead of the count drawn.
Levels: 23-37 holes (L1), two close rings of 30-45 holes (L2), spur gears with 41-79 teeth
(L3), a 36-60 hole bolt circle with 2-5 holes left out (L4). Certificate: the generator's count, re-counted
independently from the rendered pixels along the pitch circle (or the tooth ring).
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

from .. import render
from ..items import Item, sha256_file

S = 760
C = S / 2
LIGHT = "#9a9a9a"


def ring_runs(img: Image.Image, r: float, thresh: int = 100, samples: int = 7200) -> int:
    """Dark runs met walking once around the circle of radius r about the centre."""
    a = np.asarray(img.convert("L"))
    t = np.linspace(0, 2 * math.pi, samples, endpoint=False)
    xs = np.clip(np.round(C + r * np.cos(t)).astype(int), 0, S - 1)
    ys = np.clip(np.round(C + r * np.sin(t)).astype(int), 0, S - 1)
    dark = a[ys, xs] < thresh
    if dark.all() or not dark.any():
        return 0
    k = int(np.argmin(dark))  # start on a light sample
    dark = np.roll(dark, -k)
    return int(((~dark[:-1]) & dark[1:]).sum())


def _centre_lines(cv, r):
    cv.add(f'<line x1="{C - r:.1f}" y1="{C}" x2="{C + r:.1f}" y2="{C}" stroke="{LIGHT}" stroke-width="1" '
           f'stroke-dasharray="18,4,3,4"/>')
    cv.add(f'<line x1="{C}" y1="{C - r:.1f}" x2="{C}" y2="{C + r:.1f}" stroke="{LIGHT}" stroke-width="1" '
           f'stroke-dasharray="18,4,3,4"/>')


def _circle(cv, x, y, r, w=2.4, stroke=render.INK, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    cv.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="none" stroke="{stroke}" stroke-width="{w}"{d}/>')


def _holes(cv, n_pos, r_pitch, r_hole, phase, skip=()):
    _circle(cv, C, C, r_pitch, 1, LIGHT, "18,4,3,4")
    drawn = 0
    for i in range(n_pos):
        if i in skip:
            continue
        a = phase + 2 * math.pi * i / n_pos
        _circle(cv, C + r_pitch * math.cos(a), C + r_pitch * math.sin(a), r_hole)
        drawn += 1
    return drawn


def _gear(cv, teeth, r_out, r_root, phase):
    pts = []
    for i in range(teeth):
        a0 = phase + 2 * math.pi * i / teeth
        step = 2 * math.pi / teeth
        for frac, r in ((0.0, r_root), (0.18, r_out), (0.5, r_out), (0.68, r_root)):
            a = a0 + frac * step
            pts.append(f"{C + r * math.cos(a):.2f},{C + r * math.sin(a):.2f}")
    cv.add(f'<polygon points="{" ".join(pts)}" fill="none" stroke="{render.INK}" stroke-width="2.4" '
           f'stroke-linejoin="round"/>')


def make(seed: int, level: int, out_dir: Path, idx: int) -> Item:
    rng = np.random.default_rng(seed)
    cv = render.Canvas(S, S)
    phase = float(rng.uniform(0, 2 * math.pi))
    R = 350
    if level == 1:
        n = int(rng.integers(23, 38))
        _circle(cv, C, C, R)
        _circle(cv, C, C, 90)
        answer = _holes(cv, n, 260, 15, phase)
        q_what, r_check, subject = "bolt holes on the bolt circle", [260], "flange"
        dials = {"positions": n, "rings": 1}
    elif level == 2:
        n = int(rng.integers(31, 46))
        m = n + int(rng.choice([-3, -2, -1, 1, 2]))
        _circle(cv, C, C, R)
        _circle(cv, C, C, 60)
        answer = _holes(cv, n, 290, 12, phase)
        _holes(cv, m, 255, 11, phase + 0.04)
        q_what, r_check, subject = "holes on the OUTER bolt circle only (ignore the inner ring)", [290], "flange"
        dials = {"positions": n, "inner_ring": m, "rings": 2}
    elif level == 3:
        n = int(rng.integers(41, 80))
        _gear(cv, n, R, R - 18, phase)
        _circle(cv, C, C, 80)
        _centre_lines(cv, R + 8)
        answer = n
        q_what, r_check, subject = "teeth on this spur gear", [R - 9], "gear"
        dials = {"teeth": n}
    else:
        n = int(rng.choice([36, 40, 48, 60]))
        k = int(rng.integers(2, 6))
        skip = tuple(int(x) for x in rng.choice(n, size=k, replace=False))
        _circle(cv, C, C, R)
        _circle(cv, C, C, 90)
        answer = _holes(cv, n, 270, 10, phase, skip)
        q_what, r_check, subject = "bolt holes actually drawn on the bolt circle", [270], "flange"
        dials = {"positions": n, "omitted": k}
    cv.text(18, S - 14, f"{subject.upper()} - FRONT VIEW", size=12, anchor="start", fill="#333333")

    item_id = f"boltcircle-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    cv.png(str(path))
    img = Image.open(path)
    runs = [ring_runs(img, r) for r in r_check]
    recount = runs[0] // 2  # each hole outline / tooth is crossed twice
    q = (f"The image is an engineering drawing (front view) of a {subject}. Thin chain lines are centre lines "
         f"and the pitch circle. Count the {q_what} exactly as drawn. Answer with a single integer.")
    return Item(
        id=item_id, family="boltcircle", level=level, seed=seed, question=q, answer=str(answer),
        answer_type="int", image=f"images/{item_id}.png", dials=dials,
        certificate={"generator_count": answer, "pixel_recount": recount},
        image_sha256=sha256_file(path),
    )
