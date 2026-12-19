"""F11 Laser tracing: a beam turns at two-sided 45-degree mirrors; which labelled port does it leave by?

Targets sequential path following with many direction changes: every mirror flips the heading,
so one slip anywhere sends the answer to a different port. Nothing about optics needs to be
known; the question explains how a mirror turns the beam and the picture shows every mirror.
Levels raise the grid size and the number of mirrors the beam must hit (3-4, 5-6, 8-10, 11-13), and add
decoy mirrors the beam never touches. Certificate: three independent traces agree on the exit port:
a cell-by-cell walk, an exact ray/segment walk over rational coordinates, and a walk over the mirrors
re-read from the rendered pixels. The exit is never the straight-across port.
"""
from __future__ import annotations

from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from PIL import Image

from .. import render
from ..items import Item, sha256_file

SIDES = ("top", "right", "bottom", "left")
LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"  # no I or O
# level -> (grid size, (fewest, most) mirror hits, decoy mirrors off the beam path)
LEVELS = {1: (4, (2, 3), 1), 2: (5, (4, 5), 2), 3: (6, (6, 8), 3), 4: (6, (9, 12), 3)}
MARGIN = 84
EAST, NORTH, WEST, SOUTH = (1, 0), (0, -1), (-1, 0), (0, 1)  # (dcol, drow); rows grow downward
SLASH = {EAST: NORTH, NORTH: EAST, WEST: SOUTH, SOUTH: WEST}
BACK = {EAST: SOUTH, SOUTH: EAST, WEST: NORTH, NORTH: WEST}


def _cell_px(n: int) -> int:
    return 480 // n


def _turn(mirror: str, d: tuple) -> tuple:
    return SLASH[d] if mirror == "/" else BACK[d]


def trace_grid(grid: list[str], row: int) -> tuple[str, int, int]:
    """Solver 1: step cell by cell. Returns (side, index along that side, mirror hits).

    The beam enters row `row` from the left edge heading east. Indices run left to right along the top and
    bottom sides and top to bottom along the left and right sides.
    """
    n = len(grid)
    c, r, d, hits = 0, row, EAST, 0
    for _ in range(4 * n * n + 4):
        m = grid[r][c]
        if m in "/\\":
            d = _turn(m, d)
            hits += 1
        c, r = c + d[0], r + d[1]
        if c < 0:
            return "left", r, hits
        if c >= n:
            return "right", r, hits
        if r < 0:
            return "top", c, hits
        if r >= n:
            return "bottom", c, hits
    raise RuntimeError("beam did not leave the grid")


def trace_geometric(grid: list[str], row: int) -> tuple[str, int, int]:
    """Solver 2: exact ray/segment intersection over rational coordinates, mirrors as corner-to-corner segments."""
    n = len(grid)
    segs = []  # (x1, y1, x2, y2) with y growing downward
    for r in range(n):
        for c in range(n):
            if grid[r][c] == "/":
                segs.append((Fr(c), Fr(r + 1), Fr(c + 1), Fr(r)))
            elif grid[r][c] == "\\":
                segs.append((Fr(c), Fr(r), Fr(c + 1), Fr(r + 1)))
    px, py = Fr(0), Fr(row) + Fr(1, 2)
    dx, dy = Fr(1), Fr(0)
    hits = 0
    for _ in range(4 * n * n + 4):
        best = None
        for (x1, y1, x2, y2) in segs:
            ex, ey = x2 - x1, y2 - y1
            den = dx * ey - dy * ex
            if den == 0:
                continue
            t = ((x1 - px) * ey - (y1 - py) * ex) / den
            u = ((x1 - px) * dy - (y1 - py) * dx) / den
            if t > 0 and 0 <= u <= 1 and (best is None or t < best[0]):
                best = (t, ex, ey)
        if best is None:
            break
        t, ex, ey = best
        px, py = px + dx * t, py + dy * t
        # reflect across the mirror line: d' = 2 (d.e) e / |e|^2 - d
        k = 2 * (dx * ex + dy * ey) / (ex * ex + ey * ey)
        dx, dy = k * ex - dx, k * ey - dy
        hits += 1
    else:
        raise RuntimeError("beam did not leave the grid")
    # no mirror ahead: the heading says which border the beam reaches
    if dx > 0:
        return "right", int(py), hits
    if dx < 0:
        return "left", int(py), hits
    if dy > 0:
        return "bottom", int(px), hits
    return "top", int(px), hits


def read_grid(img: Image.Image, n: int) -> list[str]:
    """Solver 3 input: recover the mirror in each cell from the rendered pixels (dark pixels on a diagonal)."""
    a = np.asarray(img.convert("L"))
    cell = _cell_px(n)
    rows = []
    for r in range(n):
        out = ""
        for c in range(n):
            x0, y0 = MARGIN + c * cell, MARGIN + r * cell
            scores = {}
            for name, (sx, sy, ex, ey) in (("/", (0, 1, 1, 0)), ("\\", (0, 0, 1, 1))):
                dark = 0
                ts = np.linspace(0.2, 0.8, 25)
                for t in ts:
                    x = int(round(x0 + (sx + (ex - sx) * t) * cell))
                    y = int(round(y0 + (sy + (ey - sy) * t) * cell))
                    dark += int(a[y - 1:y + 2, x - 1:x + 2].min() < 100)
                scores[name] = dark / len(ts)
            hit = [k for k, v in scores.items() if v > 0.9]
            out += hit[0] if len(hit) == 1 else "."
        rows.append(out)
    return rows


def _port_labels(n: int, entry_row: int) -> dict[tuple[str, int], str]:
    """Letters around the border, clockwise from the top left; the entry port has no letter."""
    order = [("top", i) for i in range(n)] + [("right", i) for i in range(n)] \
        + [("bottom", i) for i in reversed(range(n))] + [("left", i) for i in reversed(range(n))]
    labels, k = {}, 0
    for p in order:
        if p == ("left", entry_row):
            continue
        labels[p] = LETTERS[k]
        k += 1
    return labels


def _build(rng, n, hit_range, n_decoys):
    """Random grid whose beam from a random row makes between hit_range[0] and hit_range[1] mirror hits."""
    lo, hi = hit_range
    for _ in range(20000):
        row = int(rng.integers(n))
        p = float(rng.uniform(0.35, 0.8))
        cells: dict[tuple[int, int], str] = {}
        c, r, d, hits, ok = 0, row, EAST, 0, True
        visited_mirror = set()
        for _step in range(6 * n * n):
            if (c, r) not in cells:
                cells[(c, r)] = str(rng.choice(["/", "\\"])) if rng.random() < p else "."
            m = cells[(c, r)]
            if m != ".":
                if (c, r) in visited_mirror:  # a second hit on the same mirror is too confusing
                    ok = False
                    break
                visited_mirror.add((c, r))
                d = _turn(m, d)
                hits += 1
                if hits > hi:
                    ok = False
                    break
            c, r = c + d[0], r + d[1]
            if not (0 <= c < n and 0 <= r < n):
                break
        if not ok or not (lo <= hits <= hi):
            continue
        free = [(cc, rr) for rr in range(n) for cc in range(n) if (cc, rr) not in cells]
        if len(free) < n_decoys:
            continue
        for k in rng.choice(len(free), size=n_decoys, replace=False):
            cells[free[int(k)]] = str(rng.choice(["/", "\\"]))
        # cells the beam never reached stay empty unless chosen as decoys
        grid = ["".join(cells.get((cc, rr), ".") if cells.get((cc, rr)) else "." for cc in range(n)) for rr in range(n)]
        side, idx, h = trace_grid(grid, row)
        if h != hits or (side, idx) == ("right", row):
            continue
        return grid, row
    raise RuntimeError("no laser layout found")


def make(seed: int, level: int, out_dir: Path, idx: int, dial: tuple | None = None) -> Item:
    """dial=(grid size, fewest hits, most hits) overrides the level table (breaking-point search)."""
    rng = np.random.default_rng(seed)
    if dial:
        n, hit_range, n_decoys = int(dial[0]), (int(dial[1]), int(dial[2])), LEVELS[level][2]
    else:
        n, hit_range, n_decoys = LEVELS[level]
    grid, row = _build(rng, n, hit_range, n_decoys)
    side, pos, hits = trace_grid(grid, row)
    labels = _port_labels(n, row)
    answer = labels[(side, pos)]
    across = labels[("right", row)]

    cell = _cell_px(n)
    W = H = n * cell + 2 * MARGIN
    cv = render.Canvas(W, H)
    for k in range(n + 1):
        o = MARGIN + k * cell
        cv.add(f'<line x1="{MARGIN}" y1="{o}" x2="{MARGIN + n * cell}" y2="{o}" stroke="#d6d6d6" stroke-width="1"/>')
        cv.add(f'<line x1="{o}" y1="{MARGIN}" x2="{o}" y2="{MARGIN + n * cell}" stroke="#d6d6d6" stroke-width="1"/>')
    cv.add(f'<rect x="{MARGIN}" y="{MARGIN}" width="{n * cell}" height="{n * cell}" fill="none" stroke="{render.INK}" '
           f'stroke-width="2.4"/>')
    for r in range(n):
        for c in range(n):
            m = grid[r][c]
            if m == ".":
                continue
            x0, y0 = MARGIN + c * cell, MARGIN + r * cell
            pad = cell * 0.06
            a, b = ((x0 + pad, y0 + cell - pad), (x0 + cell - pad, y0 + pad)) if m == "/" else \
                ((x0 + pad, y0 + pad), (x0 + cell - pad, y0 + cell - pad))
            cv.add(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{render.INK}" '
                   f'stroke-width="6" stroke-linecap="butt"/>')
    off = 26
    for (s, i), letter in labels.items():
        mid = MARGIN + (i + 0.5) * cell
        x, y = {"top": (mid, MARGIN - off + 6), "bottom": (mid, MARGIN + n * cell + off + 2),
                "left": (MARGIN - off, mid + 6), "right": (MARGIN + n * cell + off, mid + 6)}[s]
        cv.text(x, y, letter, size=20, weight="bold")
    ey = MARGIN + (row + 0.5) * cell
    cv.add(f'<line x1="{MARGIN - 62}" y1="{ey:.1f}" x2="{MARGIN - 6}" y2="{ey:.1f}" stroke="#c0392b" stroke-width="4"/>')
    cv.add(f'<polygon points="{MARGIN - 2},{ey:.1f} {MARGIN - 16},{ey - 8:.1f} {MARGIN - 16},{ey + 8:.1f}" fill="#c0392b"/>')
    cv.text(MARGIN - 34, ey - 12, "LASER", size=12, weight="bold", fill="#c0392b")
    cv.text(18, H - 12, "OPTICAL BENCH - PLAN", size=11, anchor="start", fill="#333333")

    item_id = f"laser-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    cv.png(str(path))

    px_grid = read_grid(Image.open(path), n)
    px_side, px_pos, _ = trace_grid(px_grid, row)
    geo_side, geo_pos, geo_hits = trace_geometric(grid, row)
    on_path = _cells_on_path(grid, row)
    n_mirrors = sum(ch != "." for line in grid for ch in line)
    decoys = n_mirrors - hits

    opts = list(labels.values())
    q = ("The image is a plan view of an optical bench: a square grid with some two-sided mirrors drawn as slanted "
         "bars. A laser enters from the left edge at the red arrow and travels in a straight line. Each time it "
         "meets a mirror it turns 90 degrees, as light bounces off a flat mirror (the mirror works the same from "
         "both sides). The beam is not drawn. Letters mark the ports around the border. Which port does the beam "
         "leave through? Answer with a single letter.")
    rows_text = "\n".join(grid)
    ports = {s: " ".join(labels[(s, i)] for i in range(n) if (s, i) in labels) for s in SIDES}
    text_only = (
        f"A square grid of {n} x {n} cells; rows are listed top to bottom, '.' is empty, '/' and '\\' are two-sided "
        f"mirrors drawn like those characters.\n{rows_text}\n"
        f"A LASER enters from the left edge in row {row + 1} (rows numbered from 1 at the top) heading right and turns "
        "90 degrees at every mirror it meets (it is not drawn). Port letters, listed left to right along the top "
        f"and bottom, top to bottom along the left and right: top: {ports['top']}; right: {ports['right']}; "
        f"bottom: {ports['bottom']}; left: {ports['left']} (the entry row has no letter). "
        "Which port does the beam leave through? Answer with a single letter.")
    return Item(
        id=item_id, family="laser", level=level, seed=seed, question=q, answer=answer, answer_type="choice",
        options=opts, image=f"images/{item_id}.png", text_only=text_only,
        dials={"grid": n, "grid_rows": grid, "entry_row": row, "mirror_hits": hits, "decoys": decoys,
               **({"override": [n, hit_range[0], hit_range[1]]} if dial else {})},
        certificate={"grid_exit": labels[(side, pos)], "geometric_exit": labels.get((geo_side, geo_pos)),
                     "pixel_exit": labels.get((px_side, px_pos)), "mirror_hits": hits,
                     "geometric_hits": geo_hits, "straight_across_port": across,
                     "decoys_off_path": sum(grid[r][c] != "." for (c, r) in on_path) == hits},
        image_sha256=sha256_file(path),
    )


def _cells_on_path(grid, row) -> dict:
    """Cells the beam enters: {(col, row): True}."""
    n = len(grid)
    c, r, d, seen = 0, row, EAST, {}
    for _ in range(4 * n * n + 4):
        seen[(c, r)] = True
        m = grid[r][c]
        if m in "/\\":
            d = _turn(m, d)
        c, r = c + d[0], r + d[1]
        if not (0 <= c < n and 0 <= r < n):
            break
    return seen
