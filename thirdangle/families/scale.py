"""F9 Scale reading: the drawing is to scale and one dimension is given; how long is "?"

Targets metric geometric accuracy. A stepped shaft is drawn exactly to scale with arbitrary
millimetre lengths (no unit grid to count). One step length is dimensioned; another length
or diameter is marked "?". Four options sit a fixed relative gap apart (8%, 5%, 3%, 2% at
L1-L4), so careful measurement decides the answer. L1: "?" is another step length. L2: a
diameter. L3: the overall length. L4: a diameter, with the given dimension a short step at the
far end. Certificate: the answer recomputed from the generator's drawn coordinates (not read back from the picture), and every distractor
at least the level's gap away from it.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import render
from ..items import Item, sha256_file

GAP = {1: 0.08, 2: 0.05, 3: 0.03, 4: 0.02}
LETTERS = "ABCD"
PX = 2.4  # px per mm


def _arrow(cv, x, y, dx, dy):
    s = 9
    px, py = -dy, dx
    cv.add(f'<polygon points="{x:.1f},{y:.1f} {x - dx * s + px * s * 0.35:.1f},{y - dy * s + py * s * 0.35:.1f} '
           f'{x - dx * s - px * s * 0.35:.1f},{y - dy * s - py * s * 0.35:.1f}" fill="{render.INK}"/>')


def dim_h(cv, x1, x2, y_from, y_dim, text):
    for x in (x1, x2):
        y_a, y_b = (y_from + 4, y_dim + 6) if y_dim > y_from else (y_from - 4, y_dim - 6)
        cv.add(f'<line x1="{x:.1f}" y1="{y_a:.1f}" x2="{x:.1f}" y2="{y_b:.1f}" stroke="{render.INK}" stroke-width="0.9"/>')
    cv.add(f'<line x1="{x1:.1f}" y1="{y_dim:.1f}" x2="{x2:.1f}" y2="{y_dim:.1f}" stroke="{render.INK}" stroke-width="0.9"/>')
    _arrow(cv, x1, y_dim, -1, 0)
    _arrow(cv, x2, y_dim, 1, 0)
    cv.text((x1 + x2) / 2, y_dim - 5, text, size=14, weight="bold")


def _options(true, gap, rng):
    """True value plus three distractors on a geometric ladder of the given relative gap."""
    k = int(rng.integers(4))  # position of the truth on the ladder
    return [round(true * (1 + gap) ** (i - k)) for i in range(4)], k


def make(seed: int, level: int, out_dir: Path, idx: int) -> Item:
    rng = np.random.default_rng(seed)
    gap = GAP[level]
    for _attempt in range(200):
        n = int(rng.integers(4, 7))
        lengths = [int(x) for x in rng.integers(20, 75, size=n)]
        dias = [int(x) for x in rng.integers(50, 120, size=n)]
        if len(set(dias)) < n or len(set(lengths)) < n:
            continue
        if level == 1:
            gi, ai = (int(v) for v in rng.choice(n, size=2, replace=False))
            given, asked, kind = lengths[gi], lengths[ai], "step_length"
        elif level == 2:
            gi, ai = int(rng.integers(n)), int(rng.integers(n))
            given, asked, kind = lengths[gi], dias[ai], "diameter"
        elif level == 3:
            gi, ai = int(rng.integers(n)), None
            given, asked, kind = lengths[gi], sum(lengths), "overall_length"
        else:
            gi, ai = n - 1, int(rng.integers(n - 2))
            lengths[gi] = int(rng.integers(12, 20))
            given, asked, kind = lengths[gi], dias[ai], "diameter_far"
        ladder, k = _options(asked, gap, rng)
        near = min(abs(v - asked) / asked for i, v in enumerate(ladder) if i != k)
        if len(set(ladder)) == 4 and given != asked and near >= gap * 0.85:
            break
    else:
        raise RuntimeError(f"no scale item for seed {seed}")

    total = sum(lengths)
    left = 90
    axis_y = 70 + max(dias) * PX / 2 + 40
    W = int(left * 2 + total * PX + 60)
    H = int(axis_y + max(dias) * PX / 2 + 140)
    cv = render.Canvas(W, H)
    xs = [left]
    for L in lengths:
        xs.append(xs[-1] + L * PX)
    pts = []
    for i in range(n):  # upper outline left to right, then the mirrored lower outline back
        pts += [(xs[i], axis_y - dias[i] * PX / 2), (xs[i + 1], axis_y - dias[i] * PX / 2)]
    low = [(x, 2 * axis_y - y) for x, y in reversed(pts)]
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts + low)
    cv.add(f'<polygon points="{poly}" fill="none" stroke="{render.INK}" stroke-width="2.2"/>')
    for i in range(1, n):  # shoulder lines
        h = max(dias[i - 1], dias[i]) * PX / 2
        cv.add(f'<line x1="{xs[i]:.1f}" y1="{axis_y - h:.1f}" x2="{xs[i]:.1f}" y2="{axis_y + h:.1f}" '
               f'stroke="{render.INK}" stroke-width="2.2"/>')
    cv.add(f'<line x1="{left - 20}" y1="{axis_y:.1f}" x2="{xs[-1] + 20:.1f}" y2="{axis_y:.1f}" stroke="#9a9a9a" '
           f'stroke-width="1" stroke-dasharray="18,4,3,4"/>')
    bottom = axis_y + max(dias) * PX / 2
    top = axis_y - max(dias) * PX / 2
    dim_h(cv, xs[gi], xs[gi + 1], bottom, bottom + 40, str(given))
    if kind == "step_length":
        dim_h(cv, xs[ai], xs[ai + 1], top, top - 30, "?")
        drawn = (xs[ai + 1] - xs[ai]) / PX
    elif kind == "overall_length":
        dim_h(cv, xs[0], xs[-1], bottom, bottom + 85, "?")
        drawn = (xs[-1] - xs[0]) / PX
    else:
        y1, y2 = axis_y - dias[ai] * PX / 2, axis_y + dias[ai] * PX / 2
        xd = xs[ai] + lengths[ai] * PX / 2
        cv.add(f'<line x1="{xd:.1f}" y1="{y1:.1f}" x2="{xd:.1f}" y2="{y2:.1f}" stroke="{render.INK}" stroke-width="0.9"/>')
        _arrow(cv, xd, y1, 0, -1)
        _arrow(cv, xd, y2, 0, 1)
        cv.text(xd + 6, axis_y - 6, "Ø?", size=14, anchor="start", weight="bold")
        drawn = (y2 - y1) / PX
    remeasured = round(drawn / ((xs[gi + 1] - xs[gi]) / PX) * given)
    cv.text(18, H - 14, "STEPPED SHAFT - DRAWN TO SCALE - DIMENSIONS IN mm", size=11, anchor="start", fill="#333333")

    item_id = f"scale-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    cv.png(str(path))
    what = "diameter marked 'Ø?'" if kind.startswith("diameter") else "length marked '?'"
    opts = "  ".join(f"{L}) {v} mm" for L, v in zip(LETTERS, ladder))
    q = (f"The image is an engineering drawing of a stepped shaft, drawn exactly to scale. One dimension is given in "
         f"mm ({given}). Find the {what}. Options: {opts}. Answer with a single letter.")
    nearest = min(abs(v - asked) / asked for i, v in enumerate(ladder) if i != k)
    # A one-step chain (see thirdangle.eval.diagnose): the only thing a model can get wrong here is
    # the measured ratio between the given span and the asked span -- there is no further step to
    # decompose into, unlike count/boltcircle's parallel views/quadrants. Handing back this one
    # true ratio as text is therefore both the "certificate" and the causal-fix control.
    ratio = round(drawn / ((xs[gi + 1] - xs[gi]) / PX), 4)
    text_only = (
        f"On a stepped shaft drawn exactly to scale, one span is given as {given} mm. A second span, measured "
        f"against the same scale, is {ratio:.4f} times as long as the given span. "
        f"Find its length in mm. Options: {opts}. Answer with a single letter."
    )
    return Item(
        id=item_id, family="scale", level=level, seed=seed, question=q, answer=LETTERS[k], answer_type="choice",
        options=list(LETTERS), image=f"images/{item_id}.png",
        dials={"gap": gap, "asked": kind, "steps": n, "given_mm": given, "asked_mm": asked},
        certificate={"generator_mm": asked, "remeasured_mm": remeasured, "option_mm": ladder[k],
                     "min_distractor_gap": round(nearest, 4), "measured_ratio": ratio},
        text_only=text_only, image_sha256=sha256_file(path),
    )
