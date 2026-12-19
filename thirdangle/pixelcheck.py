"""A check that reads only the finished picture: stray ink.

`stray_ink` counts dark pixels that are not part of any declared bolt-circle part (outer circle, hub
circle, pitch-circle holes, gear outline, caption). A stray blot, or a mark nobody declared, shows up here.
It does not recount the holes: the hole recount still comes from the generator's own ring walk.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

S = 960
C = S / 2
DARK = 100        # pixel value below this is ink (matches the generator's own threshold)
R_OUTER = 450     # outer circle of every bolt-circle drawing
GEAR_R_OUT = 450
GEAR_ROOT = 436

# (radius, hole radius) of every ring of holes, and the hub circle radius, by level.
# Level 3 is a gear: tooth band between GEAR_ROOT and GEAR_R_OUT.
HOLE_RINGS = {1: [(360, 9)], 2: [(395, 8), (365, 8), (335, 7)], 4: [(380, 6)]}
HUB = {1: 110, 2: 90, 3: 100, 4: 110}


def _ink(path: Path) -> np.ndarray:
    a = np.asarray(Image.open(path).convert("L"))
    if a.shape != (S, S):
        raise ValueError(f"bolt-circle picture must be {S}x{S}, got {a.shape[1]}x{a.shape[0]}")
    return a < DARK


def stray_ink(level: int, path: Path) -> int:
    """Number of ink pixels outside every declared part of a bolt-circle picture."""
    ink = _ink(path)
    yy, xx = np.mgrid[0:S, 0:S]
    rr = np.hypot(xx - C, yy - C)
    ok = np.zeros_like(ink)
    ok |= np.abs(rr - HUB[level]) <= 3
    if level == 3:
        ok |= (rr >= GEAR_ROOT - 4) & (rr <= GEAR_R_OUT + 4)
    else:
        ok |= np.abs(rr - R_OUTER) <= 3
        for r, rh in HOLE_RINGS[level]:
            ok |= np.abs(rr - r) <= rh + 3
    ok[S - 30:, :420] = True  # caption, bottom left
    return int((ink & ~ok).sum())
