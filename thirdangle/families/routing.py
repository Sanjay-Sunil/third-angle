"""F7 Pipe routing: which outlet does the pipe from inlet k reach?

Targets path tracing: models follow a line for a while, then jump to a nearby parallel
line. Pipes are orthogonal polylines that cross but never join. Each pipe owns its own
rows and columns, so two pipes never share a track and every crossing is a clean right
angle away from any corner. Certificate: a geometry check of exactly that, and an
independent walk over the unlabelled segments from the inlet to the outlet.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import render
from ..items import Item, sha256_file

LEVELS = {1: (10, 6, 7), 2: (12, 8, 6), 3: (14, 9, 5), 4: (16, 10, 5)}  # pipes, jogs per pipe, track spacing px
LETTERS = "ABCDEFGHJKLMNPQR"


def _segments(path):
    return [(path[i], path[i + 1]) for i in range(len(path) - 1)]


def geometry_ok(paths) -> bool:
    """No collinear overlap between pipes; crossings only perpendicular and interior to both segments."""
    segs = [(p, s) for p, path in enumerate(paths) for s in _segments(path)]
    for i, (p, ((x1, y1), (x2, y2))) in enumerate(segs):
        for q, ((u1, v1), (u2, v2)) in segs[i + 1:]:
            if p == q:
                continue
            h1, h2 = y1 == y2, v1 == v2
            if h1 == h2:  # parallel: must not share a line with overlap
                if h1 and y1 == v1 and max(min(x1, x2), min(u1, u2)) <= min(max(x1, x2), max(u1, u2)):
                    return False
                if not h1 and x1 == u1 and max(min(y1, y2), min(v1, v2)) <= min(max(y1, y2), max(v1, v2)):
                    return False
                continue
            (hx1, hx2, hy), (vx, vy1, vy2) = ((x1, x2, y1), (u1, v1, v2)) if h1 else ((u1, u2, v1), (x1, y1, y2))
            inside_h = min(hx1, hx2) <= vx <= max(hx1, hx2)
            inside_v = min(vy1, vy2) <= hy <= max(vy1, vy2)
            if inside_h and inside_v and (vx in (hx1, hx2) or hy in (vy1, vy2)):
                return False  # touches a corner or an end: ambiguous
    return True


def walk(segments, start, x_end):
    """Follow unlabelled segments from start, joining only at shared endpoints."""
    ends = {}
    for s in segments:
        for e in s:
            ends.setdefault(e, []).append(s)
    cur, prev = start, None
    for _ in range(len(segments) + 1):
        if cur[0] == x_end:
            return cur
        nxt = [s for s in ends.get(cur, []) if s is not prev]
        if len(nxt) != 1:
            return None
        prev = nxt[0]
        cur = prev[1] if prev[0] == cur else prev[0]
    return None


def make(seed: int, level: int, out_dir: Path, idx: int, dial: tuple | None = None) -> Item:
    """dial=(pipes, jogs, spacing) overrides the level table (used by the breaking-point search)."""
    rng = np.random.default_rng(seed)
    n, jogs, sp = tuple(dial) if dial else LEVELS[level]
    n_rows = n * (jogs + 1)
    n_cols = n * jogs
    left, top = 70, 50
    col_sp = sp + 1
    W = int(left * 2 + (n_cols + 2) * col_sp)
    H = top * 2 + (n_rows - 1) * sp
    g = jogs + 1
    term_in = [i * g for i in range(n)]            # terminals evenly spaced so labels stay readable
    term_out = [i * g + g // 2 for i in range(n)]
    free = [r for r in range(n_rows) if r not in term_in and r not in term_out]
    for _attempt in range(500):
        tracks = list(rng.permutation(free))
        outs = list(rng.permutation(term_out))
        cols = list(rng.permutation(n_cols))
        paths = []
        for p in range(n):
            ys = [term_in[p]] + tracks[p * (jogs - 1):(p + 1) * (jogs - 1)] + [outs[p]]
            xs = sorted(cols[p * jogs:(p + 1) * jogs])
            pts = [(0, ys[0])]
            for j, x in enumerate(xs):
                pts += [(x + 1, ys[j]), (x + 1, ys[j + 1])]
            pts.append((n_cols + 2, ys[-1]))
            paths.append(pts)
        if geometry_ok(paths):
            break
    else:
        raise RuntimeError(f"no routing item for seed {seed}")
    inlets = sorted(range(n), key=lambda p: paths[p][0][1])
    outlets = sorted(range(n), key=lambda p: paths[p][-1][1])
    ask = inlets[int(rng.integers(n))]
    if outlets.index(ask) == inlets.index(ask):  # avoid the straight-across guess
        ask = inlets[(inlets.index(ask) + 1) % n]
    answer = LETTERS[outlets.index(ask)]
    inlet_no = inlets.index(ask) + 1

    segs = [s for path in paths for s in _segments(path)]
    order = rng.permutation(len(segs))
    end = walk([segs[i] for i in order], paths[ask][0], n_cols + 2)
    walk_letter = LETTERS[outlets.index(next(p for p in range(n) if paths[p][-1] == end))] if end else None

    X = lambda gx: left + gx * col_sp  # noqa: E731
    Y = lambda gy: top + gy * sp  # noqa: E731
    cv = render.Canvas(W, H)
    for path in paths:
        pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in path)
        cv.add(f'<polyline points="{pts}" fill="none" stroke="{render.INK}" stroke-width="2.2" stroke-linejoin="miter"/>')
    for k, p in enumerate(inlets):
        y = Y(paths[p][0][1])
        cv.add(f'<rect x="{X(0) - 8:.1f}" y="{y - 5:.1f}" width="8" height="10" fill="{render.INK}"/>')
        cv.text(X(0) - 24, y + 5, str(k + 1), size=14, weight="bold")
    for k, p in enumerate(outlets):
        y = Y(paths[p][-1][1])
        cv.add(f'<rect x="{X(n_cols + 2):.1f}" y="{y - 5:.1f}" width="8" height="10" fill="{render.INK}"/>')
        cv.text(X(n_cols + 2) + 26, y + 5, LETTERS[k], size=14, weight="bold")
    cv.text(18, H - 12, "PIPING LAYOUT - PLAN", size=11, anchor="start", fill="#333333")

    item_id = f"routing-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    cv.png(str(path))
    opts = list(LETTERS[:n])
    q = (f"The image is a piping layout. Inlets are numbered 1-{n} on the left and outlets lettered "
         f"{opts[0]}-{opts[-1]} on the right. Pipes never branch or join; where two pipes cross they pass over "
         f"each other without connecting. Follow the pipe from inlet {inlet_no}. Which outlet does it reach? "
         "Answer with a single letter.")
    return Item(
        id=item_id, family="routing", level=level, seed=seed, question=q, answer=answer, answer_type="choice",
        options=opts, image=f"images/{item_id}.png",
        dials={"pipes": n, "bends_per_pipe": 2 * jogs, "spacing_px": sp, "inlet": inlet_no,
               **({"override": [n, jogs, sp]} if dial else {})},
        certificate={"geometry_unambiguous": True, "walk_outlet": walk_letter},
        image_sha256=sha256_file(path),
    )
