"""F12 Shadow match: which picture shows the ground shadow of this stack of cubes?

A stack of unit cubes stands on a ground grid and the sun is 45 degrees above the horizon, shining so that shadows
fall along the arrow drawn on the ground. Every option panel draws the same stack with a candidate shadow on the
ground; the wrong ones are the shadows of a different sun direction, of a different sun height (longer or shorter
shadow) or of the stack with its tallest column one cube shorter.
Certificate: two independent physics solvers compute the true ground shadow (convex hulls of each column swept along
the light, and a ray-march from each ground point toward the sun) and must agree; then two pixel readers pick the
option whose drawn shadow matches the truth, one by projecting the ray-march result into the picture, the other by
projecting the hull polygons; both must pick the generator's answer; the correct panel must match well and the closest
distractor must not; every distractor must differ visibly from the correct panel.
"""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .. import render
from ..items import Item, sha256_file

LETTERS = "ABCDEF"
_D = 1 / math.sqrt(2)
AXIS_DIRS = [(1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)]
DIRS = AXIS_DIRS + [(_D, _D), (_D, -_D), (-_D, _D), (-_D, -_D)]
# level -> (grid size, tallest column, options)
LEVELS = {1: (3, 2, 4), 2: (4, 3, 4), 3: (4, 4, 5), 4: (5, 4, 6)}
KINDS = {1: ["other_dir"], 2: ["other_dir", "scale"], 3: ["other_dir", "scale", "lowered"],
         4: ["lowered", "scale", "other_dir"]}
GAP = {1: 0.5, 2: 0.3, 3: 0.15, 4: 0.06}      # least share of the true shadow area a distractor must differ by (pixels are checked too)
SCALES = {2: (0.4, 2.0), 3: (0.45, 1.9), 4: (0.6, 1.7)}
SHADOW_RGB = (138, 138, 138)
GROUND = "#f1f1f1"
TOP, FRONT, RIGHT = "#f6e3a1", "#d9b45b", "#b98f3e"
PW, PH, HEAD, PAD = 330, 300, 30, 10
MARGIN = 2                                  # ground extends this far beyond the grid
SCREEN = 0.2                                # raster resolution used to screen distractors (pixels check them again)


# ---------------------------------------------------------------- physics (ground coordinates, x across, y back)

def _hulls(H: np.ndarray, u, k: float) -> list[np.ndarray]:
    """Ground polygon swept by every column: the convex hull of its footprint and the footprint moved by height*k*u."""
    polys = []
    g0, g1 = H.shape
    for i in range(g0):
        for j in range(g1):
            h = int(H[i, j])
            if h <= 0:
                continue
            sq = np.array([[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]], dtype=np.float32)
            moved = sq + np.array([u[0], u[1]], dtype=np.float32) * h * k
            polys.append(cv2.convexHull(np.vstack([sq, moved])).reshape(-1, 2))
    return polys


def _axis(lo, hi, res):
    return lo + np.arange(int(round((hi - lo) / res)) + 1) * res


def hull_mask(H, u, k, lo, hi, res) -> np.ndarray:
    """Solver 1: shadow raster (rows = y, cols = x) from the swept convex hulls."""
    n = int(round((hi - lo) / res)) + 1
    m = np.zeros((n, n), np.uint8)
    for poly in _hulls(np.asarray(H), u, k):
        pts = np.round((poly - lo) / res * 16).astype(np.int32)
        cv2.fillPoly(m, [pts], 1, lineType=cv2.LINE_8, shift=4)
    return m.astype(bool)


def _march(H: np.ndarray, u, k, X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Solver 2: a point is shadowed if, going toward the sun, the ray meets a column before climbing above it."""
    g0, g1 = H.shape
    hmax = int(H.max())
    out = np.zeros(X.shape, bool)
    for s in np.arange(0.01, hmax + 1e-9, 0.01):
        px = X - s * k * u[0]
        py = Y - s * k * u[1]
        ix = np.floor(px).astype(int)
        iy = np.floor(py).astype(int)
        ok = (ix >= 0) & (ix < g0) & (iy >= 0) & (iy < g1)
        hh = np.zeros(X.shape)
        hh[ok] = H[ix[ok], iy[ok]]
        out |= ok & (hh >= s)
    return out


def ray_march_mask(H, u, k, lo, hi, res) -> np.ndarray:
    ax = _axis(lo, hi, res)
    X, Y = np.meshgrid(ax, ax)
    return _march(np.asarray(H), u, k, X, Y)


def mask_mismatch(a: np.ndarray, b: np.ndarray, band: int = 2) -> float:
    """Share of the shadow's area on which two solvers disagree, ignoring a thin band along the edge of the shadow."""
    k = np.ones((2 * band + 1, 2 * band + 1), np.uint8)
    edge = cv2.dilate(a.astype(np.uint8), k) ^ cv2.erode(a.astype(np.uint8), k)
    edge |= cv2.dilate(b.astype(np.uint8), k) ^ cv2.erode(b.astype(np.uint8), k)
    return float(((a != b) & ~edge.astype(bool)).sum() / max(1, a.sum()))


# ---------------------------------------------------------------- drawing

def _geom(g: int, hmax: int):
    """Panel-local projection (unit, cx, cy) that fits the ground square and the tallest column."""
    lo, hi = -MARGIN, g + MARGIN
    pts = [((x + y) / math.sqrt(2), (-x + y + 2 * z) / math.sqrt(6)) for x in (lo, hi) for y in (lo, hi) for z in (0, hmax)]
    xs, ys = zip(*pts)
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    unit = min((PW - 24) / w, (PH - 24) / h)
    cx = PW / 2 - (min(xs) + max(xs)) / 2 * unit
    cy = PH / 2 + (min(ys) + max(ys)) / 2 * unit
    return unit, cx, cy


def _proj(geom, x, y, z=0.0):
    unit, cx, cy = geom
    return cx + (x + y) / math.sqrt(2) * unit, cy - (-x + y + 2 * z) / math.sqrt(6) * unit


def _poly(pts, fill, stroke=None):
    s = f' stroke="{stroke}" stroke-width="1.4" stroke-linejoin="round"' if stroke else ""
    return '<polygon points="' + " ".join(f"{x:.2f},{y:.2f}" for x, y in pts) + f'" fill="{fill}"{s}/>'


def _panel(cv, ox, oy, H, g, hmax, shadow, pid, arrow=None):
    """One panel with its top-left corner at (ox, oy): ground, optional shadow, cubes, optional sun arrow."""
    geom = _geom(g, hmax)
    P = lambda x, y, z=0.0: tuple(np.add(_proj(geom, x, y, z), (ox, oy)))
    lo, hi = -MARGIN, g + MARGIN
    ground = [P(lo, lo), P(hi, lo), P(hi, hi), P(lo, hi)]
    cv.add(f'<clipPath id="cp{pid}">{_poly(ground, "#000")}</clipPath>')
    cv.add(_poly(ground, GROUND, "#b8b8b8"))
    for t in range(lo + 1, hi):
        cv.add(f'<line x1="{P(t, lo)[0]:.1f}" y1="{P(t, lo)[1]:.1f}" x2="{P(t, hi)[0]:.1f}" y2="{P(t, hi)[1]:.1f}" stroke="#dcdcdc" stroke-width="0.8"/>')
        cv.add(f'<line x1="{P(lo, t)[0]:.1f}" y1="{P(lo, t)[1]:.1f}" x2="{P(hi, t)[0]:.1f}" y2="{P(hi, t)[1]:.1f}" stroke="#dcdcdc" stroke-width="0.8"/>')
    if shadow is not None:
        u, k, Hs = shadow
        cv.add(f'<g clip-path="url(#cp{pid})">')
        for poly in _hulls(np.asarray(Hs), u, k):
            cv.add(_poly([P(x, y) for x, y in poly], f"rgb{SHADOW_RGB}"))
        cv.add("</g>")
    cubes = sorted(((x, y, z) for x in range(g) for y in range(g) for z in range(int(H[x, y]))), key=lambda c: c[0] - c[1] + c[2])
    h = lambda x, y: int(H[x, y]) if 0 <= x < g and 0 <= y < g else 0
    for x, y, z in cubes:
        if h(x, y) <= z + 1:
            cv.add(_poly([P(x, y, z + 1), P(x + 1, y, z + 1), P(x + 1, y + 1, z + 1), P(x, y + 1, z + 1)], TOP, render.INK))
        if h(x, y - 1) <= z:
            cv.add(_poly([P(x, y, z), P(x + 1, y, z), P(x + 1, y, z + 1), P(x, y, z + 1)], FRONT, render.INK))
        if h(x + 1, y) <= z:
            cv.add(_poly([P(x + 1, y, z), P(x + 1, y + 1, z), P(x + 1, y + 1, z + 1), P(x + 1, y, z + 1)], RIGHT, render.INK))
    if arrow is not None:
        u = arrow
        # draw the arrow along the ground in the margin, clear of the stack, in the direction the shadows fall
        start = (g / 2 - 0.9 * u[0] * (g / 2 + 1.2), g / 2 - 0.9 * u[1] * (g / 2 + 1.2))
        end = (start[0] + 1.8 * u[0], start[1] + 1.8 * u[1])
        (x1, y1), (x2, y2) = P(*start), P(*end)
        cv.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#c0392b" stroke-width="4"/>')
        ang = math.atan2(y2 - y1, x2 - x1)
        hd = [(x2 + 12 * math.cos(ang), y2 + 12 * math.sin(ang)),
              (x2 + 8 * math.cos(ang + 2.3), y2 + 8 * math.sin(ang + 2.3)),
              (x2 + 8 * math.cos(ang - 2.3), y2 + 8 * math.sin(ang - 2.3))]
        cv.add(_poly(hd, "#c0392b"))


# ---------------------------------------------------------------- pixel readers

def _gray(panel: np.ndarray) -> np.ndarray:
    m = (np.abs(panel.astype(int) - np.array(SHADOW_RGB)).sum(axis=2) <= 30).astype(np.uint8)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)


def _open(m: np.ndarray) -> np.ndarray:
    """The same thin-line removal the drawn mask gets, so that both sides of a comparison are treated alike."""
    return cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)


def _iou(a, b) -> float:
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 1.0


def _ground_clip(g: int, geom) -> np.ndarray:
    lo, hi = -MARGIN, g + MARGIN
    m = np.zeros((PH, PW), np.uint8)
    pts = np.array([_proj(geom, x, y) for x, y in ((lo, lo), (hi, lo), (hi, hi), (lo, hi))])
    cv2.fillPoly(m, [np.round(pts * 16).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=4)
    return m.astype(bool)


def _expected_raymarch(H, u, g, hmax, geom, cubes) -> np.ndarray:
    unit, cx, cy = geom
    py, px = np.mgrid[0:PH, 0:PW]
    a = (px + 0.5 - cx) / unit
    b = (cy - (py + 0.5)) / unit
    X = (a * math.sqrt(2) - b * math.sqrt(6)) / 2
    Y = (a * math.sqrt(2) + b * math.sqrt(6)) / 2
    return _march(np.asarray(H), u, 1.0, X, Y) & _ground_clip(g, geom) & ~cubes


def _expected_hull(H, u, g, geom, cubes) -> np.ndarray:
    m = np.zeros((PH, PW), np.uint8)
    for poly in _hulls(np.asarray(H), u, 1.0):
        pts = np.array([_proj(geom, x, y) for x, y in poly])
        cv2.fillPoly(m, [np.round(pts * 16).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=4)
    return m.astype(bool) & _ground_clip(g, geom) & ~cubes


def _cube_mask(H, g, hmax, tmp: Path) -> np.ndarray:
    """Pixels covered by the cubes: a bare-ground render and a stack render, compared."""
    arrs = []
    for HH in (np.zeros_like(H), H):
        cv = render.Canvas(PW, PH)
        _panel(cv, 0, 0, HH, g, hmax, None, 0)
        cv.png(str(tmp))
        arrs.append(np.asarray(Image.open(tmp).convert("RGB")).astype(int))
    m = (np.abs(arrs[0] - arrs[1]).sum(axis=2) > 0).astype(np.uint8)
    return cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(bool)


# ---------------------------------------------------------------- scene construction

def _stack(rng, g: int, hmax: int) -> np.ndarray:
    for _ in range(500):
        H = np.where(rng.random((g, g)) < 0.65, rng.integers(1, hmax + 1, size=(g, g)), 0)
        if H.max() == hmax and (H > 0).sum() >= max(3, g * g // 2):
            return H
    raise RuntimeError("no stack")


def _diff(a, b) -> float:
    return float((a != b).sum() / max(1, a.sum()))


def _distractor(rng, kind: str, H, u, level: int, allowed, truth=None, res=0.1, lo=-MARGIN, hi=None, gap=0.06):
    if kind == "other_dir":
        v = [d for d in allowed if d != u]
        return {"u": v[int(rng.integers(len(v)))], "k": 1.0, "H": H}
    if kind == "scale":
        return {"u": u, "k": float(rng.choice(SCALES[level])), "H": H}
    # lowered: shorten one column (any column, any amount) so that the shadow visibly changes
    cand = [(int(i), int(j), nh) for i, j in np.argwhere(H > 0) for nh in range(int(H[i, j]) - 1, -1, -1)]
    order = rng.permutation(len(cand))[:14]
    best = None
    for c in order:
        i, j, new_h = cand[int(c)]
        H2 = H.copy()
        H2[i, j] = new_h
        if H2.max() == 0:
            continue
        d = _diff(hull_mask(H2, u, 1.0, lo, hi, res), truth)
        if best is None or d > best[0]:
            best = (d, H2)
        if d >= gap:
            return {"u": u, "k": 1.0, "H": H2}
    if best is None:
        return {"u": u, "k": 1.0, "H": H}
    return {"u": u, "k": 1.0, "H": best[1]}


def _dir_name(u) -> str:
    return ", ".join(f"{'+' if v > 0 else '-'}{n}" for v, n in zip(u, "xy") if abs(v) > 1e-9)


def make(seed: int, level: int, out_dir: Path, idx: int, dial: tuple | None = None) -> Item:
    """dial=(grid size, options) overrides the level table (breaking-point search)."""
    rng = np.random.default_rng(seed)
    g, hmax, n_opt = LEVELS[level]
    if dial:
        g, n_opt = int(dial[0]), int(dial[1])
    allowed = AXIS_DIRS if level == 1 else DIRS
    kinds_lv = KINDS[level]
    gap = min(GAP[level], GAP[4]) if dial else GAP[level]   # an override may ask for more than the level can separate
    item_id = f"shadow-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    tmp = img_dir / f".{item_id}.tmp.png"
    geom = _geom(g, hmax)
    lo, hi = -MARGIN, g + MARGIN

    for _attempt in range(80):
        H = _stack(rng, g, hmax)
        u = allowed[int(rng.integers(len(allowed)))]
        truth = hull_mask(H, u, 1.0, lo, hi, SCREEN)
        opts, kinds, masks, ok = [], [], [], True
        for j in range(n_opt - 1):
            for _ in range(24):
                kind = kinds_lv[j % len(kinds_lv)]
                d = _distractor(rng, kind, H, u, level, allowed, truth, SCREEN, lo, hi, gap)
                m = hull_mask(d["H"], d["u"], d["k"], lo, hi, SCREEN)
                if _diff(m, truth) >= gap and all(_diff(m, mo) >= gap / 2 for mo in masks):
                    opts.append(d)
                    kinds.append(kind)
                    masks.append(m)
                    break
            else:
                ok = False
                break
        if not ok:
            continue
        specs = [{"u": u, "k": 1.0, "H": H}] + opts
        order = [int(i) for i in rng.permutation(n_opt)]        # order[i] = which spec sits in slot i
        correct_slot = order.index(0)
        cols = 2 if n_opt <= 4 else 3
        rows = 1 + (n_opt + cols - 1) // cols
        W = cols * PW + (cols + 1) * PAD
        Hh = rows * (PH + HEAD) + (rows + 1) * PAD
        cv = render.Canvas(W, Hh)
        cell = lambda r, c: (PAD + c * (PW + PAD), PAD + r * (PH + HEAD + PAD))
        ox, oy = cell(0, 0)
        cv.text(ox + 4, oy + 22, "SCENE", size=20, weight="bold", anchor="start")
        _panel(cv, ox, oy + HEAD, H, g, hmax, None, 0, arrow=u)
        cv.add(f'<rect x="{ox}" y="{oy + HEAD}" width="{PW}" height="{PH}" fill="none" stroke="#999" stroke-width="1"/>')
        nx, ny = cell(0, 1)
        cv.text(nx + 6, ny + 60, "Sun: 45 degrees above the horizon.", size=17, anchor="start")
        cv.text(nx + 6, ny + 88, "The red arrow shows the direction", size=17, anchor="start")
        cv.text(nx + 6, ny + 112, "in which shadows fall.", size=17, anchor="start")
        panels = []
        for i in range(n_opt):
            r, c = 1 + i // cols, i % cols
            px, py = cell(r, c)
            cv.text(px + 4, py + 24, LETTERS[i], size=24, weight="bold", anchor="start")
            s = specs[order[i]]
            _panel(cv, px, py + HEAD, H, g, hmax, (s["u"], s["k"], s["H"]), i + 1)
            cv.add(f'<rect x="{px}" y="{py + HEAD}" width="{PW}" height="{PH}" fill="none" stroke="#999" stroke-width="1"/>')
            panels.append((px, py + HEAD))
        cv.png(str(path))

        img = np.asarray(Image.open(path).convert("RGB"))
        cubes = _cube_mask(H, g, hmax, tmp)
        exp_a = _open(_expected_raymarch(H, u, g, hmax, geom, cubes))
        exp_b = _open(_expected_hull(H, u, g, geom, cubes))
        grays = [_gray(img[py:py + PH, px:px + PW]) for px, py in panels]
        iou_a = [_iou(G, exp_a) for G in grays]
        iou_b = [_iou(G, exp_b) for G in grays]
        pick_a, pick_b = int(np.argmax(iou_a)), int(np.argmax(iou_b))
        others = [i for i in range(n_opt) if i != correct_slot]
        vis = min(int((grays[i] ^ grays[correct_slot]).sum()) for i in others)
        best_d = max(iou_a[i] for i in others)
        if iou_a[correct_slot] >= 0.85 and best_d <= 0.80 and vis >= 250 and pick_a == pick_b == correct_slot:
            break
    else:
        raise RuntimeError(f"no shadow item for seed {seed}")
    tmp.unlink(missing_ok=True)

    mism = mask_mismatch(hull_mask(H, u, 1.0, lo, hi, 0.05), ray_march_mask(H, u, 1.0, lo, hi, 0.05))
    options = list(LETTERS[:n_opt])
    answer = options[correct_slot]
    q = (f"The picture shows a stack of cubes on a ground grid. The sun is 45 degrees above the horizon and "
         f"shadows fall in the direction of the red arrow. Which of the lettered pictures shows the shadow that the "
         f"stack casts on the ground? Answer with a single letter.")
    heights = "; ".join(f"x={i}: " + " ".join(str(int(v)) for v in H[i]) for i in range(g))
    text = (f"Column heights in cubes on a {g} by {g} ground grid (rows are x, entries are y = 0..{g - 1}): {heights}. "
            f"Sun at 45 degrees elevation, shadows fall toward {_dir_name(u)} (one cube of length per cube of height). "
            + " ".join(f"{LETTERS[i]}: shadow computed with fall direction {_dir_name(specs[order[i]]['u'])}, "
                       f"length factor {specs[order[i]]['k']:.2f}, tallest column {int(specs[order[i]]['H'].max())}."
                       for i in range(n_opt)))
    return Item(
        id=item_id, family="shadow", level=level, seed=seed, question=q, answer=answer, answer_type="choice",
        options=options, image=f"images/{item_id}.png",
        dials={"grid": g, "options": n_opt, "light": list(map(float, u)), "heights": H.tolist(),
               **({"override": [g, n_opt]} if dial else {})},
        certificate={"generator_answer": answer, "pixel_answer_raymarch": options[pick_a],
                     "pixel_answer_hull": options[pick_b], "ground_solver_mismatch": round(mism, 5),
                     "correct_iou": round(iou_a[correct_slot], 3), "best_distractor_iou": round(best_d, 3),
                     "min_visible_diff_px": vis, "distractor_kinds": kinds},
        text_only=text, image_sha256=sha256_file(path),
    )
