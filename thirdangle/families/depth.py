"""F11 Depth order: which lettered post is nearest to (or farthest from) the camera?

Posts stand on a checkered floor seen through a pinhole camera. The two depth cues disagree: the posts that are
farther away are drawn taller (they are tall posts), the nearer ones are drawn smaller (they are short posts),
so "bigger means closer" gives the wrong post. The floor does not lie: a post stands on the floor, and
the lower its base sits in the picture the nearer it is (z = f * h / (y_base - horizon)).
Certificate: the generator's answer, an answer recomputed from the pixels alone (base rows of the blue posts converted
back to depth through the camera model) and the order of all depths must agree; the "bigger is closer" answer is
computed and must differ; consecutive depths differ by at least the level's ratio.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .. import render
from ..items import Item, sha256_file

W, H = 760, 540
HORIZON = 150.0
FOCAL = 420.0
CAM_H = 1.6
POST_RGB = (43, 76, 155)
LETTERS = "ABCDEFGH"
# level -> (posts, smallest ratio between the depths of two neighbouring posts)
LEVELS = {1: (4, 1.40), 2: (5, 1.25), 3: (5, 1.15), 4: (6, 1.10)}
H_MIN, H_MAX = 62.0, 188.0       # drawn heights of the nearest and the farthest post
ASPECT = 0.28                    # drawn width / drawn height


def base_y(z: float) -> float:
    return HORIZON + FOCAL * CAM_H / z


def depth_from_base_y(y: float) -> float:
    return FOCAL * CAM_H / (y - HORIZON)


def _floor(cv: render.Canvas) -> None:
    cv.add(f'<rect x="0" y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="#e0e0e0"/>')
    z_far = 24
    for zi in range(z_far, 1, -1):
        z0, z1 = float(zi), float(zi + 1)
        y0, y1 = base_y(z0), base_y(z1)
        reach = (W / 2) * z1 / FOCAL
        for xi in range(int(-reach) - 1, int(reach) + 2):
            if (xi + zi) % 2:
                continue
            pts = [(W / 2 + FOCAL * x / z, y) for x, z, y in ((xi, z0, y0), (xi + 1, z0, y0), (xi + 1, z1, y1), (xi, z1, y1))]
            cv.add('<polygon points="' + " ".join(f"{px:.2f},{py:.2f}" for px, py in pts) + '" fill="#cfcfcf"/>')


def _scene(rng, n: int, ratio: float):
    z = [float(rng.uniform(2.4, 2.8))]
    for _ in range(n - 1):
        z.append(z[-1] * (ratio + float(rng.uniform(0.0, 0.08))))
    hs = [H_MIN + k * (H_MAX - H_MIN) / (n - 1) for k in range(n)]
    hs = [h * float(rng.uniform(0.96, 1.04)) for h in hs]    # farther = taller on the page
    slots = [int(s) for s in rng.permutation(n)]
    return z, hs, slots


def read_posts(img: Image.Image) -> list[dict]:
    """The blue posts found in the picture, left to right: centre x, base row, drawn height."""
    a = np.asarray(img.convert("RGB")).astype(int)
    mask = (np.abs(a - np.array(POST_RGB)).sum(axis=2) < 60).astype(np.uint8)
    n, _lab, stats, cent = cv2.connectedComponentsWithStats(mask, connectivity=4)
    posts = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < 150:
            continue
        posts.append({"x": float(cent[i][0]), "base_y": float(y + h), "height": int(h), "width": int(w)})
    return sorted(posts, key=lambda p: p["x"])


def make(seed: int, level: int, out_dir: Path, idx: int, dial: tuple | None = None) -> Item:
    """dial=(posts, ratio) overrides the level table (breaking-point search)."""
    rng = np.random.default_rng(seed)
    n, ratio = LEVELS[level]
    if dial:
        n, ratio = int(dial[0]), float(dial[1])
    z, hs, slots = _scene(rng, n, ratio)          # rank 0 is the nearest post
    ask = "nearest" if rng.random() < 0.5 else "farthest"

    cv = render.Canvas(W, H)
    _floor(cv)
    col_w = W / n
    xs = [(s + 0.5) * col_w for s in slots]       # screen column of the post with depth rank k
    for k in range(n):
        by = base_y(z[k])
        w = hs[k] * ASPECT
        cv.add(f'<rect x="{xs[k] - w / 2:.2f}" y="{by - hs[k]:.2f}" width="{w:.2f}" height="{hs[k]:.2f}" '
               f'fill="rgb{POST_RGB}"/>')
    order_lr = sorted(range(n), key=lambda k: xs[k])            # ranks, left to right
    letter_of = {k: LETTERS[i] for i, k in enumerate(order_lr)}
    for k in range(n):
        cv.text(xs[k], base_y(z[k]) + 24, letter_of[k], size=20, weight="bold")

    answer_rank = 0 if ask == "nearest" else n - 1
    answer = letter_of[answer_rank]
    size_rank = max(range(n), key=lambda k: hs[k]) if ask == "nearest" else min(range(n), key=lambda k: hs[k])
    size_answer = letter_of[size_rank]

    item_id = f"depth-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    path = img_dir / f"{item_id}.png"
    cv.png(str(path))

    posts = read_posts(Image.open(path))
    options = list(LETTERS[:n])
    px_depth = [depth_from_base_y(p["base_y"]) for p in posts]            # left to right
    px_pick = (min if ask == "nearest" else max)(range(len(posts)), key=lambda i: px_depth[i])
    pixel_answer = options[px_pick] if len(posts) == n else None
    true_lr = [z[k] for k in order_lr]
    err = max(abs(a / b - 1.0) for a, b in zip(px_depth, true_lr)) if len(posts) == n else 1.0
    order_ok = len(posts) == n and sorted(range(n), key=lambda i: px_depth[i]) == sorted(range(n), key=lambda i: true_lr[i])
    min_ratio = min(z[k + 1] / z[k] for k in range(n - 1))

    q = (f"A camera looks across a flat checkered floor. Each lettered post stands on the floor. "
         f"Which post is the {ask} to the camera? Answer with a single letter.")
    text = "Posts from left to right, each standing on the floor: " + "; ".join(
        f"{letter_of[k]}: base at row {base_y(z[k]):.0f} (horizon at row {HORIZON:.0f}), drawn {hs[k]:.0f} px tall"
        for k in order_lr) + "."
    return Item(
        id=item_id, family="depth", level=level, seed=seed, question=q, answer=answer, answer_type="choice",
        options=options, image=f"images/{item_id}.png",
        dials={"posts": n, "min_ratio": ratio, "ask": ask, **({"override": [n, ratio]} if dial else {})},
        certificate={"generator_answer": answer, "pixel_answer": pixel_answer, "ask": ask,
                     "size_cue_answer": size_answer, "size_cue_conflicts": size_answer != answer,
                     "pixel_depth_error_max": round(err, 4), "pixel_order_matches": bool(order_ok),
                     "min_depth_ratio": round(min_ratio, 4)},
        text_only=text, image_sha256=sha256_file(path),
    )
