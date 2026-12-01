"""Voxel parts: generation, rotation, mirroring, canonical forms and view geometry.

A part is a frozenset of integer (x, y, z) unit cubes, normalised so its minimum
corner is at the origin. x points right, y points away from the viewer of the
front view, z points up.
"""
from __future__ import annotations

import itertools
from collections import deque
from typing import Iterable

import numpy as np

Cell = tuple[int, int, int]
Part = frozenset

# ---------------------------------------------------------------- basics

def normalize(cells: Iterable[Cell]) -> frozenset:
    cells = list(cells)
    if not cells:
        return frozenset()
    mx = min(c[0] for c in cells)
    my = min(c[1] for c in cells)
    mz = min(c[2] for c in cells)
    return frozenset((x - mx, y - my, z - mz) for x, y, z in cells)


def _signed_perms() -> list[np.ndarray]:
    mats = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            m = np.zeros((3, 3), dtype=int)
            for row, (col, s) in enumerate(zip(perm, signs)):
                m[row, col] = s
            mats.append(m)
    return mats


_ALL = _signed_perms()
ROTATIONS: list[np.ndarray] = [m for m in _ALL if round(np.linalg.det(m)) == 1]
assert len(ROTATIONS) == 24
IDENTITY = np.eye(3, dtype=int)


def rotate(cells: Iterable[Cell], R: np.ndarray) -> frozenset:
    return normalize(tuple(int(v) for v in R @ np.array(c)) for c in cells)


def mirror(cells: Iterable[Cell]) -> frozenset:
    """Reflect through the y-z plane (x -> -x)."""
    return normalize((-x, y, z) for x, y, z in cells)


def canonical(cells: Iterable[Cell]) -> tuple:
    """Rotation-invariant key: lexicographically smallest sorted cell list over 24 rotations."""
    cells = list(cells)
    return min(tuple(sorted(rotate(cells, R))) for R in ROTATIONS)


def same_up_to_rotation(a: Iterable[Cell], b: Iterable[Cell]) -> bool:
    a, b = list(a), list(b)
    if len(a) != len(b):
        return False
    return canonical(a) == canonical(b)


def is_chiral(cells: Iterable[Cell]) -> bool:
    cells = list(cells)
    return not same_up_to_rotation(cells, mirror(cells))


NEIGHBOURS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def is_connected(cells: Iterable[Cell]) -> bool:
    cells = set(cells)
    if not cells:
        return False
    start = next(iter(cells))
    seen = {start}
    q = deque([start])
    while q:
        x, y, z = q.popleft()
        for dx, dy, dz in NEIGHBOURS:
            n = (x + dx, y + dy, z + dz)
            if n in cells and n not in seen:
                seen.add(n)
                q.append(n)
    return len(seen) == len(cells)


def dims(cells: Iterable[Cell]) -> tuple[int, int, int]:
    cells = list(cells)
    return tuple(max(c[i] for c in cells) + 1 for i in range(3))  # type: ignore[return-value]

# ---------------------------------------------------------------- generators

def gen_arm_figure(rng: np.random.Generator, n_arms: int = 4, arm_len=(2, 4)) -> frozenset:
    """Shepard-Metzler style figure: a chain of straight arms, each orthogonal to the last.

    Uses all three axes, never self-intersects, and is always chiral when n_arms >= 4
    with three distinct axes in a non-planar arrangement (checked by caller).
    """
    for _ in range(500):
        pos = np.zeros(3, dtype=int)
        cells = [tuple(pos)]
        prev_axis = None
        ok = True
        axes_used = set()
        for _arm in range(n_arms):
            axis = int(rng.choice([a for a in range(3) if a != prev_axis]))
            sign = int(rng.choice([-1, 1]))
            length = int(rng.integers(arm_len[0], arm_len[1] + 1))
            step = np.zeros(3, dtype=int)
            step[axis] = sign
            for _ in range(length):
                pos = pos + step
                c = tuple(int(v) for v in pos)
                if c in cells:
                    ok = False
                    break
                cells.append(c)
            if not ok:
                break
            prev_axis = axis
            axes_used.add(axis)
        if ok and len(axes_used) == 3:
            return normalize(cells)
    raise RuntimeError("could not generate arm figure")


def gen_block_part(rng: np.random.Generator, n_cubes: int, grid: int = 4) -> frozenset:
    """A machined-looking block part: grows on a base slab, then adds steps and pillars.

    Every cube rests on the ground or on another cube (no overhangs), like a part
    milled from stock. Connected by construction.
    """
    for _ in range(500):
        # base footprint: random connected set in the xy plane
        base_n = max(2, int(round(n_cubes * rng.uniform(0.4, 0.6))))
        foot = {(0, 0)}
        while len(foot) < base_n:
            x, y = list(foot)[int(rng.integers(len(foot)))]
            dx, dy = [(1, 0), (-1, 0), (0, 1), (0, -1)][int(rng.integers(4))]
            nx, ny = x + dx, y + dy
            if 0 <= nx < grid and 0 <= ny < grid:
                foot.add((nx, ny))
            elif x == 0 and y == 0 and len(foot) == 1:
                continue
        cells = {(x, y, 0) for x, y in foot}
        # stack upwards on existing columns
        tries = 0
        while len(cells) < n_cubes and tries < 1000:
            tries += 1
            x, y, z = list(cells)[int(rng.integers(len(cells)))]
            if (x, y, z + 1) not in cells and z + 1 < grid:
                cells.add((x, y, z + 1))
        if len(cells) == n_cubes and is_connected(cells):
            return normalize(cells)
    raise RuntimeError("could not generate block part")

# ---------------------------------------------------------------- orthographic views

# For each view: (u axis, v axis, depth axis, depth sign). The viewer looks along
# depth; a smaller (sign * coordinate) is nearer to the viewer.
VIEWS = {
    "front": (0, 2, 1, 1),    # look along +y, see x (right) and z (up)
    "top": (0, 1, 2, -1),     # look down -z, see x (right) and y (up on sheet)
    "right": (1, 2, 0, -1),   # look along -x from the right, see y and z
}


def depth_map(cells: Iterable[Cell], view: str) -> dict[tuple[int, int], int]:
    u, v, d, s = VIEWS[view]
    out: dict[tuple[int, int], int] = {}
    for c in cells:
        key = (c[u], c[v])
        val = s * c[d]
        if key not in out or val < out[key]:
            out[key] = val
    return out


def silhouette(cells: Iterable[Cell], view: str) -> frozenset:
    return frozenset(depth_map(cells, view).keys())


def visible_edges(cells: Iterable[Cell], view: str) -> frozenset:
    """Unit segments drawn as visible lines in an orthographic view.

    A line lies between two neighbouring sheet cells whose nearest-surface depth
    differs (an empty cell counts as infinitely far). This is exact for voxel parts
    because every face is axis aligned.
    """
    dm = depth_map(cells, view)
    if not dm:
        return frozenset()
    us = [k[0] for k in dm]
    vs = [k[1] for k in dm]
    INF = 10**9
    segs = set()
    for a in range(min(us) - 1, max(us) + 1):
        for b in range(min(vs) - 1, max(vs) + 2):
            here = dm.get((a, b), INF)
            right = dm.get((a + 1, b), INF)
            if here != right:
                segs.add(("v", a + 1, b))  # vertical segment at u=a+1 spanning v=b..b+1
    for a in range(min(us) - 1, max(us) + 2):
        for b in range(min(vs) - 1, max(vs) + 1):
            here = dm.get((a, b), INF)
            up = dm.get((a, b + 1), INF)
            if here != up:
                segs.add(("h", a, b + 1))
    return frozenset(segs)


def drawing_signature(cells: Iterable[Cell]) -> tuple:
    cells = normalize(cells)
    return tuple(visible_edges(cells, v) for v in ("front", "top", "right"))

# ---------------------------------------------------------------- visibility for pictorial views

def visible_cubes(cells: Iterable[Cell], view_dir=(1.0, -1.0, 1.0), step: float = 0.05) -> set:
    """Cubes with at least one face whose centre can see the viewer along view_dir.

    view_dir points from the part towards the viewer.
    """
    cells = set(cells)
    d = np.array(view_dir, dtype=float)
    d /= np.linalg.norm(d)
    span = max(max(c) for c in cells) + 3
    vis = set()
    for c in cells:
        for n in NEIGHBOURS:
            if np.dot(n, d) <= 0:
                continue
            if tuple(np.add(c, n)) in cells:
                continue
            p = np.array(c, dtype=float) + 0.5 + 0.5 * np.array(n) + 1e-3 * np.array(n)
            blocked = False
            t = 0.0
            while t < span * 1.8:
                t += step
                q = p + t * d
                if tuple(int(np.floor(x)) for x in q) in cells:
                    blocked = True
                    break
            if not blocked:
                vis.add(c)
                break
    return vis
