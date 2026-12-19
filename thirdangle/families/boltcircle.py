"""F6 Bolt circle: how many holes (or teeth) does this part have?

Targets counterfactual counting: models answer with the count they expect for a familiar
part (flanges have 4, 6 or 8 holes; patterns are complete) instead of the count drawn.
Levels: 61-89 holes (L1), the middle one of three close rings of 64-95 holes (L2), spur gears
with 81-140 teeth (L3), a 72-120 hole bolt circle with 3-8 holes left out (L4). Certificate: the generator's count, re-counted
independently from the rendered pixels along the pitch circle (or the tooth ring).
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

from .. import render
from ..items import Item, sha256_file

S = 960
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


def quadrant_counts(phase: float, n_pos: int, skip: tuple = ()) -> list[int]:
    """How many of the n_pos evenly-spaced positions (minus any skipped) fall in each 90-degree
    arc, read clockwise from 3 o'clock -- the generator's own answer to "count it one quarter at a
    time", used as the certificate for a quadrant-decomposition diagnosis (see
    thirdangle.eval.diagnose)."""
    counts = [0, 0, 0, 0]
    for i in range(n_pos):
        if i in skip:
            continue
        a = (phase + 2 * math.pi * i / n_pos) % (2 * math.pi)
        counts[int(a // (math.pi / 2))] += 1
    return counts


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
    for _attempt in range(30):
        cv = render.Canvas(S, S)
        phase = float(rng.uniform(0, 2 * math.pi))
        R = 450
        if level == 1:
            n = int(rng.integers(61, 90))
            _circle(cv, C, C, R)
            _circle(cv, C, C, 110)
            answer = _holes(cv, n, 360, 9, phase)
            q_what, r_check, subject = "bolt holes on the bolt circle", [360], "flange"
            dials = {"positions": n, "rings": 1}
            counted_phase, counted_n, counted_skip = phase, n, ()
        elif level == 2:
            n = int(rng.integers(64, 96))
            m = n + int(rng.choice([-3, -2, -1, 1, 2, 3]))
            k = n + int(rng.choice([-2, -1, 1, 2]))
            _circle(cv, C, C, R)
            _circle(cv, C, C, 90)
            _holes(cv, k, 395, 8, phase + 0.02)
            answer = _holes(cv, n, 365, 8, phase)
            _holes(cv, m, 335, 7, phase + 0.04)
            q_what, r_check, subject = "holes on the MIDDLE ring of the three bolt circles", [365], "flange"
            dials = {"positions": n, "outer_ring": k, "inner_ring": m, "rings": 3}
            counted_phase, counted_n, counted_skip = phase, n, ()
        elif level == 3:
            n = int(rng.integers(81, 141))
            _gear(cv, n, R, R - 14, phase)
            _circle(cv, C, C, 100)
            _centre_lines(cv, R + 8)
            answer = n
            q_what, r_check, subject = "teeth on this spur gear", [R - 7], "gear"
            dials = {"teeth": n}
            counted_phase, counted_n, counted_skip = phase, n, ()
        else:
            n = int(rng.choice([72, 90, 96, 120]))
            k = int(rng.integers(3, 9))
            skip = tuple(int(x) for x in rng.choice(n, size=k, replace=False))
            _circle(cv, C, C, R)
            _circle(cv, C, C, 110)
            answer = _holes(cv, n, 380, 6, phase, skip)
            q_what, r_check, subject = "bolt holes actually drawn on the bolt circle", [380], "flange"
            dials = {"positions": n, "omitted": k}
            counted_phase, counted_n, counted_skip = phase, n, skip
        cv.text(18, S - 14, f"{subject.upper()} - FRONT VIEW", size=12, anchor="start", fill="#333333")

        item_id = f"boltcircle-L{level}-{idx:04d}"
        img_dir = out_dir / "images"
        img_dir.mkdir(parents=True, exist_ok=True)
        path = img_dir / f"{item_id}.png"
        cv.png(str(path))
        img = Image.open(path)
        runs = [ring_runs(img, r) for r in r_check]
        recount = runs[0] // 2  # each hole outline / tooth is crossed twice
        if recount == answer:
            break
    else:
        raise RuntimeError(f"no bolt circle item for seed {seed}")
    q = (f"The image is an engineering drawing (front view) of a {subject}. Thin chain lines are centre lines "
         f"and the pitch circle. Count the {q_what} exactly as drawn. Answer with a single integer.")
    quad = quadrant_counts(counted_phase, counted_n, counted_skip)
    text_only = (
        f"A {subject} has positions evenly spaced around a circle (some may be omitted). Counting clockwise "
        f"from the 3 o'clock position, the quadrant counts of the {q_what} actually drawn are:\n"
        f"QUADRANT 1 (3 o'clock to 6 o'clock): {quad[0]}\n"
        f"QUADRANT 2 (6 o'clock to 9 o'clock): {quad[1]}\n"
        f"QUADRANT 3 (9 o'clock to 12 o'clock): {quad[2]}\n"
        f"QUADRANT 4 (12 o'clock to 3 o'clock): {quad[3]}\n"
        f"How many {q_what} in total? Answer with a single integer."
    )
    return Item(
        id=item_id, family="boltcircle", level=level, seed=seed, question=q, answer=str(answer),
        answer_type="int", image=f"images/{item_id}.png", dials=dials,
        certificate={"generator_count": answer, "pixel_recount": recount, "quadrant_counts": quad},
        text_only=text_only, image_sha256=sha256_file(path),
    )
