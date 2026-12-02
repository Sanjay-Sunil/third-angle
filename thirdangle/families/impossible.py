"""F10 Impossible figure: could this cube arrangement exist in 3D?

Penrose stairs and the Reutersvard tribar fool people because each joint looks right and
only the whole loop is impossible. Here an isometric drawing of cubes is made from a real
arrangement, then the overlap order of one pair of cubes is reversed. Cubes may float and
need not touch, so the drawing is possible exactly when the "drawn in front of" relation
between overlapping cubes has no cycle (any order without a cycle can be realised by
sliding cubes along the line of sight, since isometric drawing does not show depth).
Reversing a pair either closes a loop (impossible) or not (possible, but it looks just as
odd: the near-miss control from L3 up). Certificate: the cycle, or a full depth order.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .. import render, voxel
from ..items import Item, sha256_file

LEVELS = {  # arms, arm length, shortest loop when impossible, near-miss possible items, shaded
    1: (5, (2, 3), 3, False, True),
    2: (6, (2, 4), 3, True, True),
    3: (7, (2, 4), 4, True, True),
    4: (8, (2, 4), 5, True, False),
}
SS = 2          # supersampling
UNIT = 34
FACES = ((0, 0, 1), (0, -1, 0), (1, 0, 0))   # faces seen from ISO_DIR


def _project(cells):
    _d, right, upv = render._iso_basis(render.ISO_DIR)
    polys = {}
    for c in cells:
        polys[c] = []
        for n in FACES:
            q = render._face_quad(c, n)
            polys[c].append((n, [(float(p @ right), float(-(p @ upv))) for p in q]))
    xs = [x for c in polys for _n, q in polys[c] for x, _ in q]
    ys = [y for c in polys for _n, q in polys[c] for _, y in q]
    pad = 1.0
    W = int((max(xs) - min(xs) + 2 * pad) * UNIT)
    H = int((max(ys) - min(ys) + 2 * pad) * UNIT)
    ox, oy = min(xs) - pad, min(ys) - pad
    for c in polys:
        polys[c] = [(n, [((x - ox) * UNIT * SS, (y - oy) * UNIT * SS) for x, y in q]) for n, q in polys[c]]
    return polys, W, H


def _mask(polys, W, H, outline=True):
    m = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(m)
    for _n, q in polys:
        if outline:
            d.polygon(q, fill=255, outline=255, width=2 * SS)
        else:
            d.polygon(q, fill=255)
    return np.asarray(m) > 0


def _paths(front, a, b):
    """Shortest path a => b in the front graph not using the edge a->b directly (BFS)."""
    prev, frontier, seen = {a: None}, [a], {a}
    while frontier:
        nxt = []
        for u in frontier:
            for v in front.get(u, ()):
                if (u, v) == (a, b) or v in seen:
                    continue
                prev[v] = u
                if v == b:
                    path = [b]
                    while prev[path[-1]] is not None:
                        path.append(prev[path[-1]])
                    return path[::-1]
                seen.add(v)
                nxt.append(v)
        frontier = nxt
    return None


def find_cycle(nodes, front):
    colour, stack = {n: 0 for n in nodes}, []

    def dfs(u):
        colour[u] = 1
        stack.append(u)
        for v in front.get(u, ()):
            if colour[v] == 1:
                return stack[stack.index(v):]
            if colour[v] == 0:
                r = dfs(v)
                if r:
                    return r
        colour[u] = 2
        stack.pop()
        return None

    for n in nodes:
        if colour[n] == 0:
            r = dfs(n)
            if r:
                return r
    return None


def depth_order(nodes, front):
    """A front-to-back order respecting every drawn overlap, or None (Kahn)."""
    indeg = {n: 0 for n in nodes}
    for u in nodes:
        for v in front.get(u, ()):
            indeg[v] += 1
    q = sorted(n for n in nodes if indeg[n] == 0)
    out = []
    while q:
        u = q.pop(0)
        out.append(u)
        for v in sorted(front.get(u, ())):
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    return out if len(out) == len(nodes) else None


def make(seed: int, level: int, out_dir: Path, idx: int) -> Item:
    rng = np.random.default_rng(seed)
    arms, arm_len, loop_min, near_miss, shaded = LEVELS[level]
    want = "possible" if idx % 2 == 0 else "impossible"
    for _attempt in range(300):
        cells = sorted(voxel.gen_arm_figure(rng, arms, arm_len))
        polys, W, H = _project(cells)
        masks = [_mask(polys[c], W, H) for c in cells]
        inner = [_mask(polys[c], W, H, outline=False) for c in cells]
        n = len(cells)
        depth = [c[0] - c[1] + c[2] for c in cells]   # larger = nearer the viewer
        front = {i: set() for i in range(n)}
        overlap = {}
        for i in range(n):
            for j in range(i + 1, n):
                area = int((inner[i] & inner[j]).sum())
                if area > 4 * SS * SS and depth[i] != depth[j]:
                    a, b = (i, j) if depth[i] > depth[j] else (j, i)
                    front[a].add(b)
                    overlap[(a, b)] = area
        edges = sorted(overlap, key=lambda e: -overlap[e])
        flip = None
        if want == "impossible":
            cands = []
            for a, b in edges:
                p = _paths(front, a, b)
                if p and len(p) >= loop_min:
                    cands.append((a, b))
            if cands:
                flip = cands[int(rng.integers(min(len(cands), 6)))]
        elif near_miss:
            cands = [(a, b) for a, b in edges if not _paths(front, a, b)]
            if cands:
                flip = cands[int(rng.integers(min(len(cands), 6)))]
        if (want == "impossible" or near_miss) and flip is None:
            continue
        if flip:
            a, b = flip
            front[a].discard(b)
            front[b].add(a)
        # every pixel needs one cube drawn on top of all the others covering it
        sig = np.zeros(masks[0].shape, dtype=np.int64)
        for i, m in enumerate(masks):
            sig |= m.astype(np.int64) << i
        winner = {}
        ok = True
        for s in np.unique(sig):
            if s == 0:
                continue
            cover = [i for i in range(n) if (int(s) >> i) & 1]
            # cubes in this pixel's cover that no other covering cube is drawn in front of; ties only
            # happen on shared outlines of cubes with no drawn overlap, where either looks the same
            tops = [i for i in cover if not any(i in front[k] for k in cover if k != i)]
            if not tops:
                ok = False
                break
            winner[int(s)] = max(tops, key=lambda i: (depth[i], -i))
        if ok:
            break
    else:
        raise RuntimeError(f"no impossible item for seed {seed}")

    cycle = find_cycle(range(n), front)
    order = depth_order(range(n), front)
    answer = "impossible" if cycle else "possible"
    if answer != want:
        raise RuntimeError(f"impossible item {seed}: wanted {want}, built {answer}")

    win = np.full(sig.shape, -1, dtype=np.int32)
    for s, w in winner.items():
        win[sig == s] = w
    canvas = np.full(sig.shape + (3,), 255, dtype=np.uint8)
    for i, c in enumerate(cells):
        layer = Image.new("RGB", (W * SS, H * SS), "white")
        d = ImageDraw.Draw(layer)
        for nrm, q in polys[c]:
            fill = render.SHADE[nrm] if shaded else "#ffffff"
            d.polygon(q, fill=fill, outline=render.INK, width=int(1.6 * SS))
        sel = win == i
        canvas[sel] = np.asarray(layer)[sel]
    img = Image.fromarray(canvas).resize((W, H), Image.LANCZOS)
    pad = 30
    out = Image.new("RGB", (W + 2 * pad, H + 2 * pad), "white")
    out.paste(img, (pad, pad))

    item_id = f"impossible-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    out.save(path)
    q = ("The picture is an isometric drawing of identical cubes. The cubes may float in the air and need not touch "
         "each other; where two cubes overlap in the picture, the one drawn on top is nearer to the viewer. Could "
         "this arrangement of cubes exist as real objects in 3D space? Answer with one word: possible or impossible.")
    return Item(
        id=item_id, family="impossible", level=level, seed=seed, question=q, answer=answer, answer_type="binary",
        options=["possible", "impossible"], image=f"images/{item_id}.png",
        dials={"cubes": n, "arms": arms, "overlaps": int(sum(len(v) for v in front.values())), "shaded": shaded,
               "reversed_pair": bool(flip), "loop_length": len(cycle) if cycle else 0},
        certificate={"occlusion_cycle": [[int(v) for v in cells[i]] for i in cycle] if cycle else [],
                     "depth_order_exists": order is not None},
        image_sha256=sha256_file(path),
    )
