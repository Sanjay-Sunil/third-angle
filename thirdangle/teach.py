"""Few-shot "coaching" examples: does showing a model a counting *method* (not an answer)
before the real question close the gap on bolt circle, our worst family (v4: Gemini 1/24,
GPT-6 Luna 2/24, both near or below chance)?

Four worked examples, one per level, drawn with centre lines added for every level (the real
certified items only draw them at level 3) and a fixed phase of 0 so the quarter counts
narrated in the solution text line up exactly with the picture. Seeds come from TEACH_SEED_BASE,
far outside anything generate.item_seed() produces, so a coached test item was never one of the
worked examples and the examples never collide with a certified item's image.

This is a demonstration, not a new certified family: the worked solutions are not independently
re-verified the way certified items are (their only job is to be a correct, clearly-explained
example), and the test items a coached model is scored on are the unmodified, already-certified
v4 bolt circle items.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import render
from .families import boltcircle

TEACH_SEED_BASE = 900_000_000

METHOD = ("Method: count in quarters, using the centre lines as the split, then recount once more "
          "starting from a different point going the same way around. If the two passes agree, "
          "that is the count. Never round to a number you would expect for a familiar part "
          "(4, 6, 8, or a multiple of those) -- count only what is actually drawn.")

LEVEL_NOTE = {
    1: "",
    2: "This example has three concentric rings. Apply the method to the one ring you are asked "
       "about -- find it by which pitch circle it sits on -- and ignore the other two rings.",
    3: "Count teeth the same way as holes: one notch tip per tooth, split into quarters by the "
       "centre lines.",
    4: "Some positions on the pattern are left empty. Count only the holes actually drawn in each "
       "quarter; a gap is not a hole.",
}


@dataclass
class TeachExample:
    id: str
    level: int
    image: Path
    question: str
    solution: str
    answer: int


def _quadrant_counts(n: int, phase: float = 0.0, skip: tuple[int, ...] = ()) -> list[int]:
    """How many of n evenly-spaced positions (minus any skipped) fall in each 90-degree quarter."""
    counts = [0, 0, 0, 0]
    for i in range(n):
        if i in skip:
            continue
        a = (phase + 2 * math.pi * i / n) % (2 * math.pi)
        counts[int(a // (math.pi / 2)) % 4] += 1
    return counts


def make_example(level: int, idx: int, out_dir: Path) -> TeachExample:
    rng = np.random.default_rng(TEACH_SEED_BASE + level * 1013 + idx)
    cv = render.Canvas(boltcircle.S, boltcircle.S)
    R = 450
    phase = 0.0
    skip: tuple[int, ...] = ()

    if level == 1:
        n = int(rng.integers(61, 90))
        boltcircle._circle(cv, boltcircle.C, boltcircle.C, R)
        boltcircle._circle(cv, boltcircle.C, boltcircle.C, 110)
        boltcircle._holes(cv, n, 360, 9, phase)
        subject, q_what, total = "flange", "bolt holes on the bolt circle", n
    elif level == 2:
        n = int(rng.integers(64, 96))
        m = n + int(rng.choice([-3, -2, -1, 1, 2, 3]))
        k = n + int(rng.choice([-2, -1, 1, 2]))
        boltcircle._circle(cv, boltcircle.C, boltcircle.C, R)
        boltcircle._circle(cv, boltcircle.C, boltcircle.C, 90)
        boltcircle._holes(cv, k, 395, 8, phase + 0.02)
        boltcircle._holes(cv, n, 365, 8, phase)
        boltcircle._holes(cv, m, 335, 7, phase + 0.04)
        subject, q_what, total = "flange", "holes on the MIDDLE ring of the three bolt circles", n
    elif level == 3:
        n = int(rng.integers(81, 141))
        boltcircle._gear(cv, n, R, R - 14, phase)
        boltcircle._circle(cv, boltcircle.C, boltcircle.C, 100)
        subject, q_what, total = "gear", "teeth on this spur gear", n
    else:
        n = int(rng.choice([72, 90, 96, 120]))
        k = int(rng.integers(3, 9))
        skip = tuple(int(x) for x in rng.choice(n, size=k, replace=False))
        boltcircle._circle(cv, boltcircle.C, boltcircle.C, R)
        boltcircle._circle(cv, boltcircle.C, boltcircle.C, 110)
        boltcircle._holes(cv, n, 380, 6, phase, skip)
        subject, q_what, total = "flange", "bolt holes actually drawn on the bolt circle", n - k

    boltcircle._centre_lines(cv, R + 8)
    cv.text(18, boltcircle.S - 14, f"{subject.upper()} - FRONT VIEW (worked example)", size=12,
            anchor="start", fill="#333333")

    item_id = f"teach-boltcircle-L{level}-{idx:02d}"
    img_dir = Path(out_dir) / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    cv.png(str(path))

    counts = _quadrant_counts(n, phase, skip)
    q = (f"The image is an engineering drawing (front view) of a {subject}. Thin chain lines are centre lines "
         f"and the pitch circle. Count the {q_what} exactly as drawn. Answer with a single integer.")
    note = f" {LEVEL_NOTE[level]}" if LEVEL_NOTE[level] else ""
    solution = (f"{METHOD}{note}\n"
                f"Quarter counts here, going around from the top: "
                f"{counts[0]} + {counts[1]} + {counts[2]} + {counts[3]} = {total}.\n"
                f"ANSWER: {total} | CONFIDENCE: 100")
    return TeachExample(id=item_id, level=level, image=path, question=q, solution=solution, answer=total)


def build_set(out_dir: Path, levels: tuple[int, ...] = (1, 2, 3, 4)) -> list[TeachExample]:
    return [make_example(lvl, 0, out_dir) for lvl in levels]
