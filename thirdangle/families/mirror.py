"""F3 Mirror: is object B a rotation of object A, or its mirror image?

Tests mental rotation and chirality (Shepard-Metzler style cube figures).
Certificate: A is chiral, two independent solvers agree on same/mirror, and every
cube of both figures shows at least one visible face, so nothing that decides the
answer is hidden.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .. import certify, voxel
from ..items import Item, sha256_file
from .common import NON_IDENTITY, iso_png, rotations_about, stack_images

LEVELS = {
    # level: (n_arms, arm_len range, rotation pool name)
    1: (4, (2, 3), "z"),
    2: (4, (2, 3), "one-axis"),
    3: (4, (2, 4), "any"),
    4: (5, (1, 3), "any"),
}

QUESTION = (
    "Pictures A and B each show a solid object built from identical cubes joined face to face. "
    "Is the object in B the SAME object as in A, just turned to a different orientation, "
    "or is it the MIRROR IMAGE of A (a reflection that no rotation can produce)? "
    "Answer with exactly one word: same or mirror."
)


def _pool(name: str):
    if name == "z":
        return rotations_about(2)
    if name == "one-axis":
        return rotations_about(0) + rotations_about(1) + rotations_about(2)
    return NON_IDENTITY


def make(seed: int, level: int, want: str, out_dir: Path, idx: int) -> Item:
    rng = np.random.default_rng(seed)
    n_arms, arm_len, pool_name = LEVELS[level]
    pool = _pool(pool_name)
    for _attempt in range(400):
        a = voxel.gen_arm_figure(rng, n_arms, arm_len)
        if not voxel.is_chiral(a):
            continue
        R = pool[int(rng.integers(len(pool)))]
        base = a if want == "same" else voxel.mirror(a)
        b = voxel.rotate(base, R)
        if b == a:  # identical picture would make "same" trivial
            continue
        s1 = certify.mirror_relation_by_canonical(a, b)
        s2 = certify.mirror_relation_by_determinant(a, b)
        if s1 != want or s2 != want:
            raise AssertionError(f"solver disagreement seed={seed}: {s1} {s2} want {want}")
        if voxel.visible_cubes(a) != set(a) or voxel.visible_cubes(b) != set(b):
            continue
        break
    else:
        raise RuntimeError(f"no valid mirror item for seed {seed}")

    item_id = f"mirror-L{level}-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    unit = 30
    # common canvas size so labels share a baseline and scale is identical
    from .. import render
    wa, ha = render.iso_extent(a, unit)
    wb, hb = render.iso_extent(b, unit)
    size = (int(max(wa, wb) + 60), int(max(ha, hb) + 100))
    ia = iso_png(a, img_dir / f"{item_id}_A.png", unit, "A", size=size)
    ib = iso_png(b, img_dir / f"{item_id}_B.png", unit, "B", size=size)
    img = stack_images([[ia, ib]], gap=40)
    path = img_dir / f"{item_id}.png"
    img.save(path)
    (img_dir / f"{item_id}_A.png").unlink()
    (img_dir / f"{item_id}_B.png").unlink()

    text_only = (
        "Object A is made of unit cubes at integer (x, y, z) positions: "
        f"{sorted(a)}. Object B is made of unit cubes at: {sorted(b)}. "
        "Is B the SAME object as A in a different orientation (a rotation), or the MIRROR IMAGE of A? "
        "Answer with exactly one word: same or mirror."
    )
    return Item(
        id=item_id, family="mirror", level=level, seed=seed, question=QUESTION, answer=want,
        answer_type="binary", options=["same", "mirror"], image=f"images/{item_id}.png",
        dials={"arms": n_arms, "arm_len": list(arm_len), "rotation": pool_name, "cubes": len(a),
               "rotation_matrix": R.tolist()},
        certificate={"chiral": True, "solver_canonical": s1, "solver_determinant": s2,
                     "all_cubes_visible": True},
        text_only=text_only, image_sha256=sha256_file(path),
    )
