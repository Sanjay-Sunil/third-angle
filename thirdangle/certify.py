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
