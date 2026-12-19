"""F15 Unique shapes: how many different shapes are on this sheet of turned copies?

Targets dense counting with a visual equivalence rule. A sheet shows 12-40 outlined blanks scattered at random angles;
copies of one shape differ only by a turn (none is flipped over), so the reader must group by shape, not by
orientation, and count the groups. Levels raise the number of shapes and make the different shapes more
alike: at levels 3-4 most of them are small variations of one another.
Certificate: the generator's class count equals an independent recount that reads only the rendered pixels
(outer contours, normalised for position and size, grouped by best rotation overlap); every pair of different shapes
overlaps at most (1 - gap) at its best rotation, including against a mirror image; every copy overlaps its own
shape within 8%; no outlines touch; each shape appears at least twice.
"""
from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .. import render
from ..items import Item, sha256_file

# level -> (nominal number of different shapes, shapes drawn, smallest gap between two different shapes = 1 - best overlap);
# the count actually drawn is the nominal one, one fewer or one more, so the level alone does not give the answer
LEVELS = {1: (3, 12, 0.35), 2: (4, 20, 0.28), 3: (5, 30, 0.22), 4: (6, 40, 0.16)}
MASK = 96
SCALE = 26.0                    # mask pixels per unit; every normalised shape has the area of the unit disc
WITHIN_MAX = 0.08               # a copy may differ from its shape by at most this share of overlap
GROUP_AT = 0.12                 # pixel recount: two outlines are the same shape below this gap
SHAPE_AREA_PX = 1700.0          # drawn area of each outline, in image pixels
GAP_PX = 8


# ---------------------------------------------------------------- shapes

def _params(rng) -> list[tuple[int, float, float]]:
    """One strong harmonic (the overall look: oval, triangle, square, pentagon) plus two weaker ones."""
    k1 = int(rng.choice([2, 3, 4, 5]))
    ks = [k1] + [int(x) for x in rng.choice([k for k in (2, 3, 4, 5, 6) if k != k1], size=2, replace=False)]
    amps = [float(rng.uniform(0.25, 0.42)), float(rng.uniform(0.08, 0.20)), float(rng.uniform(0.05, 0.15))]
    return [(k, a, float(rng.uniform(0, 2 * math.pi))) for k, a in zip(ks, amps)]


def _poly(params, n=120) -> np.ndarray:
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = np.ones_like(t) + sum(a * np.cos(k * t + p) for k, a, p in params)
    return normalize(np.stack([r * np.cos(t), r * np.sin(t)], axis=1))


def make_blob(rng) -> np.ndarray:
    return _poly(_params(rng))


def normalize(poly: np.ndarray) -> np.ndarray:
    """Move the area centroid to the origin and scale to the area of the unit disc."""
    x, y = poly[:, 0], poly[:, 1]
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    cr = x * y1 - x1 * y
    area = cr.sum() / 2
    cx = ((x + x1) * cr).sum() / (6 * area)
    cy = ((y + y1) * cr).sum() / (6 * area)
    out = poly - np.array([cx, cy])
    return out * math.sqrt(math.pi / abs(area))


def turn(poly: np.ndarray, degrees: float) -> np.ndarray:
    a = math.radians(degrees)
    R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    return poly @ R.T


def _mask(poly: np.ndarray) -> np.ndarray:
    m = np.zeros((MASK, MASK), np.uint8)
    pts = np.round((poly * SCALE + MASK / 2) * 16).astype(np.int32)
    cv2.fillPoly(m, [pts], 1, lineType=cv2.LINE_8, shift=4)
    return m


def rotation_iou(a: np.ndarray, b: np.ndarray) -> float:
    """Best overlap (intersection over union) of a with b turned through every angle, no flipping."""
    ma = _mask(a)
    sa = int(ma.sum())

    def at(deg):
        mb = _mask(turn(b, deg))
        inter = int((ma & mb).sum())
        return inter / (sa + int(mb.sum()) - inter)

    coarse = max(range(0, 360, 3), key=at)
    return max(at(d) for d in np.arange(coarse - 3, coarse + 3.01, 0.5))


def mirror_gap(a: np.ndarray, b: np.ndarray) -> float:
    """1 - best overlap of the mirror image of a with b: near 0 means b is a flipped a."""
    return 1.0 - rotation_iou(a * np.array([-1.0, 1.0]), b)


# ---------------------------------------------------------------- pixel recount

def _outlines(img: Image.Image) -> list[np.ndarray]:
    g = np.asarray(img.convert("L"))
    binary = (g < 140).astype(np.uint8)
    cnts, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    polys = []
    for c in cnts:
        if cv2.contourArea(c) < 300:  # speckle or a caption glyph
            continue
        polys.append(normalize(c[:, 0, :].astype(float)))
    return polys


def count_classes_from_image(img: Image.Image) -> tuple[int, int]:
    """(different shapes, outlines found), read from the pixels alone."""
    reps: list[np.ndarray] = []
    polys = _outlines(img)
    for p in polys:
        if not any(1.0 - rotation_iou(r, p) < GROUP_AT for r in reps):
            reps.append(p)
    return len(reps), len(polys)


# ---------------------------------------------------------------- layout

def _pack(rng, radii, W, H):
    """Centres for circles of the given radii inside W x H, GAP_PX apart, or None."""
    order = sorted(range(len(radii)), key=lambda i: -radii[i])
    placed: dict[int, tuple[float, float]] = {}
    for i in order:
        for _ in range(4000):
            x = rng.uniform(radii[i] + 6, W - radii[i] - 6)
            y = rng.uniform(radii[i] + 6, H - radii[i] - 6)
            if all((x - placed[j][0]) ** 2 + (y - placed[j][1]) ** 2 >= (radii[i] + radii[j] + GAP_PX) ** 2 for j in placed):
                placed[i] = (x, y)
                break
        else:
            return None
    return [placed[i] for i in range(len(radii))]


def _classes(rng, k, delta, derived):
    """k shape prototypes whose pairwise (rotation and mirror) gaps are all at least delta.

    At the harder levels most shapes are small variations of an earlier one; the search starts over when an early
    pick leaves no room for the rest."""
    for _restart in range(30):
        protos, params = [], []
        for _ in range(300):
            if derived and params and rng.random() < 0.7:
                base = params[int(rng.integers(len(params)))]
                p = [(kk, max(0.05, a + float(rng.normal(0, 0.06))), ph + float(rng.normal(0, 0.7))) for kk, a, ph in base]
            else:
                p = _params(rng)
            cand = _poly(p)
            if all(1.0 - rotation_iou(q, cand) >= delta and mirror_gap(q, cand) >= delta for q in protos):
                protos.append(cand)
                params.append(p)
                if len(protos) == k:
                    return protos
    raise RuntimeError("could not find enough distinct shapes")


def make(seed: int, level: int, out_dir: Path, idx: int, dial: tuple | None = None) -> Item:
    """dial=(different shapes, shapes drawn) overrides the level table (breaking-point search)."""
    rng = np.random.default_rng(seed)
    k, total, delta = LEVELS[level]
    if not dial:
        k += int(rng.integers(-1, 2))   # one fewer, as many or one more than the level's nominal count
    if dial:  # an override may ask for more shapes than the level's gap allows: use the tightest gap in the table
        k, total = int(dial[0]), int(dial[1])
        delta = min(delta, LEVELS[4][2])
    derived = level >= 3
    protos = _classes(rng, k, delta, derived)
    sizes = [2] * k
    for _ in range(total - 2 * k):
        sizes[int(rng.integers(k))] += 1
    labels = [c for c in range(k) for _ in range(sizes[c])]
    rng.shuffle(labels)

    scale_px = math.sqrt(SHAPE_AREA_PX / math.pi)
    radii = [float(np.linalg.norm(protos[c], axis=1).max()) * scale_px for c in labels]
    W = int(math.sqrt(total * 8800 * 1.55))
    H = int(W / 1.55)
    for grow in range(12):
        centres = _pack(rng, radii, W, H)
        if centres:
            break
        W, H = int(W * 1.06), int(H * 1.06)
    else:
        raise RuntimeError("could not pack the sheet")
    cv = render.Canvas(W, H)
    drawn = []
    for c, (cx, cy) in zip(labels, centres):
        ang = float(rng.uniform(0, 360))
        poly = turn(protos[c], ang)
        drawn.append((c, poly))
        pts = " ".join(f"{cx + x * scale_px:.2f},{cy + y * scale_px:.2f}" for x, y in poly)
        cv.add(f'<polygon points="{pts}" fill="none" stroke="{render.INK}" stroke-width="2.2" stroke-linejoin="round"/>')

    item_id = f"uniqueshape-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    cv.png(str(path))

    px_classes, px_shapes = count_classes_from_image(Image.open(path))
    within = max(1.0 - rotation_iou(protos[c], p) for c, p in drawn)
    between = min((1.0 - rotation_iou(protos[a], protos[b]) for a in range(k) for b in range(a + 1, k)), default=1.0)
    no_mirror = all(mirror_gap(protos[a], protos[b]) >= delta for a in range(k) for b in range(a + 1, k))
    q = (f"The image is a sheet of {total} outlined shapes. Some of them are the same shape, just turned to a "
         "different angle. Turning a shape does not make it a different shape, and no shape has been flipped over. "
         "How many different shapes are on the sheet? Answer with a single integer.")
    return Item(
        id=item_id, family="uniqueshape", level=level, seed=seed, question=q, answer=str(k), answer_type="int",
        image=f"images/{item_id}.png",
        dials={"classes": k, "shapes": total, "class_sizes": sizes, "canvas": [W, H], "min_gap": delta,
               **({"override": [k, total]} if dial else {})},
        certificate={"generator_classes": k, "pixel_classes": px_classes, "shapes_drawn": total,
                     "shapes_found": px_shapes, "min_between_class_gap": round(between, 3),
                     "max_within_class_gap": round(within, 3), "no_mirror_pairs": bool(no_mirror)},
        image_sha256=sha256_file(path),
    )
