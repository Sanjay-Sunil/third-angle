"""Model-free certificates that a drawing decides its answer.

count_bounds: the fewest and most cubes any part could have that matches the three
silhouettes (and, optionally, has no overhangs). If min == max the count is forced
by the drawing; otherwise the drawing is ambiguous and the item must not ask it.
Silhouettes carry less information than the full line drawing, so a forced count
here is forced for the drawing too (a conservative certificate).
"""
from __future__ import annotations

from typing import Iterable

from ortools.sat.python import cp_model

from . import voxel


def count_bounds(cells: Iterable[voxel.Cell], no_overhang: bool = True, time_limit: float = 10.0) -> tuple[int, int]:
    cells = voxel.normalize(cells)
    X, Y, Z = voxel.dims(cells)
    sil = {v: voxel.silhouette(cells, v) for v in ("front", "top", "right")}

    def solve(maximize: bool) -> int:
        m = cp_model.CpModel()
        var = {}
        for x in range(X):
            for y in range(Y):
                for z in range(Z):
                    # a cube can only exist where all three silhouettes allow it
                    if (x, z) in sil["front"] and (x, y) in sil["top"] and (y, z) in sil["right"]:
                        var[(x, y, z)] = m.NewBoolVar(f"c{x}_{y}_{z}")
        for view in ("front", "top", "right"):
            u, v, d, _ = voxel.VIEWS[view]
            for (a, b) in sil[view]:
                column = [bv for c, bv in var.items() if c[u] == a and c[v] == b]
                m.AddBoolOr(column)  # every silhouette cell is covered
        if no_overhang:
            for (x, y, z), bv in var.items():
                if z > 0:
                    below = var.get((x, y, z - 1))
                    if below is None:
                        m.Add(bv == 0)
                    else:
                        m.AddImplication(bv, below)
        total = sum(var.values())
        if maximize:
            m.Maximize(total)
        else:
            m.Minimize(total)
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = time_limit
        s.parameters.num_workers = 2
        status = s.Solve(m)
        if status != cp_model.OPTIMAL:
            raise RuntimeError(f"CP-SAT did not prove optimality (status {status})")
        return int(round(s.ObjectiveValue()))

    return solve(False), solve(True)


def count_forced(cells, no_overhang: bool = True) -> bool:
    lo, hi = count_bounds(cells, no_overhang)
    return lo == hi == len(voxel.normalize(cells))


def mirror_relation_by_canonical(a, b) -> str | None:
    """Solver 1: compare rotation-canonical keys."""
    if voxel.same_up_to_rotation(a, b):
        return "same"
    if voxel.same_up_to_rotation(voxel.mirror(a), b):
        return "mirror"
    return None


def mirror_relation_by_determinant(a, b) -> str | None:
    """Solver 2: search all 48 signed permutation matrices for one mapping a onto b;
    the sign of its determinant says rotation (+1) or reflection (-1)."""
    import numpy as np
    target = voxel.normalize(b)
    found = set()
    for M in voxel._ALL:
        if voxel.normalize(tuple(int(v) for v in M @ np.array(c)) for c in a) == target:
            found.add("same" if round(np.linalg.det(M)) == 1 else "mirror")
    if len(found) == 1:
        return found.pop()
    return None  # unrelated, or achiral (both)



def _silhouette_model(cells, no_overhang=True):
    """CP-SAT model over every part matching the three silhouettes (optionally with no overhangs)."""
    cells = voxel.normalize(cells)
    X, Y, Z = voxel.dims(cells)
    sil = {v: voxel.silhouette(cells, v) for v in ("front", "top", "right")}
    m = cp_model.CpModel()
    var = {}
    for x in range(X):
        for y in range(Y):
            for z in range(Z):
                if (x, z) in sil["front"] and (x, y) in sil["top"] and (y, z) in sil["right"]:
                    var[(x, y, z)] = m.NewBoolVar(f"c{x}_{y}_{z}")
    for view in ("front", "top", "right"):
        u, v, _d, _ = voxel.VIEWS[view]
        for (a, b) in sil[view]:
            m.AddBoolOr([bv for c, bv in var.items() if c[u] == a and c[v] == b])
    if no_overhang:
        for (x, y, z), bv in var.items():
            below = var.get((x, y, z - 1))
            if z > 0:
                if below is None:
                    m.Add(bv == 0)
                else:
                    m.AddImplication(bv, below)
    return m, var, cells


def section_cells(cells, cut) -> frozenset:
    """Cross-section of a voxel part. ("z", k): (x, y) cells at height k; ("x", k): (y, z) cells at x = k."""
    axis, k = cut
    if axis == "z":
        return frozenset((x, y) for x, y, z in cells if z == k)
    return frozenset((y, z) for x, y, z in cells if x == k)


def section_forced(cells, cut, no_overhang=True) -> bool:
    """True if every part matching the drawing (silhouettes, no overhangs) has the same cross-section."""
    m0, var, cells = _silhouette_model(cells, no_overhang)
    truth = section_cells(cells, cut)
    axis, k = cut
    plane = [c for c in var if (c[2] == k if axis == "z" else c[0] == k)]
    for c in plane:
        m, v2, _ = _silhouette_model(cells, no_overhang)
        key = (c[0], c[1]) if axis == "z" else (c[1], c[2])
        m.Add(v2[c] == (0 if key in truth else 1))  # try to flip this cell
        s = cp_model.CpSolver()
        s.parameters.max_time_in_seconds = 5
        if s.Solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return False
    return True


def fits_into_box(piece, other, box) -> bool:
    """Exhaustive search: can `piece` and `other` (each turned freely) fill the box exactly?"""
    bx, by, bz = box
    full = {(x, y, z) for x in range(bx) for y in range(by) for z in range(bz)}
    if len(piece) + len(other) != len(full):
        return False
    target = voxel.canonical(other)
    seen = set()
    for R in voxel.ROTATIONS:
        p = voxel.rotate(piece, R)
        px, py, pz = voxel.dims(p)
        if px > bx or py > by or pz > bz or p in seen:
            continue
        seen.add(p)
        for dx in range(bx - px + 1):
            for dy in range(by - py + 1):
                for dz in range(bz - pz + 1):
                    placed = {(x + dx, y + dy, z + dz) for x, y, z in p}
                    rest = full - placed
                    if voxel.is_connected(rest) and voxel.canonical(rest) == target:
                        return True
    return False
