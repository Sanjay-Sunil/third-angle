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
    5: (5, (1, 3), "any"),   # + line drawing (no shading) + B from a different viewpoint
    6: (5, (1, 3), "any"),   # odd one out among four: three rotations + one mirror, no shading
}
VIEW_B = (-1.0, -1.0, 1.0)  # front-left-top viewpoint for B at level 5

QUESTION_ODD = (
    "Pictures A, B, C and D each show a solid object built from identical cubes joined face to face. "
    "Three of them show the same object in different orientations; one shows its MIRROR IMAGE "
    "(a reflection that no rotation can produce). Which picture is the mirror image? "
    "Answer with a single letter: A, B, C or D."
)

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


def make(seed: int, level: int, want: str, out_dir: Path, idx: int, scene_out: dict | None = None) -> Item:
    if level == 6:
        return make_odd(seed, out_dir, idx, scene_out)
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
        vb = VIEW_B if level == 5 else (1.0, -1.0, 1.0)
        if voxel.visible_cubes(a) != set(a) or voxel.visible_cubes(b, vb) != set(b):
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
    shaded = level < 5
    wa, ha = render.iso_extent(a, unit)
    wb, hb = render.iso_extent(b, unit, vb)
    size = (int(max(wa, wb) + 60), int(max(ha, hb) + 100))
    ia = iso_png(a, img_dir / f"{item_id}_A.png", unit, "A", size=size, shaded=shaded)
    ib = iso_png(b, img_dir / f"{item_id}_B.png", unit, "B", size=size, shaded=shaded, view_dir=vb)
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
    if scene_out is not None:
        srt = lambda c: sorted(tuple(int(v) for v in x) for x in c)  # noqa: E731
        scene_out["objects"] = [{"label": "A", "cells": srt(a)}, {"label": "B", "cells": srt(b)}]
        scene_out["sheet"] = None
    return Item(
        id=item_id, family="mirror", level=level, seed=seed, question=QUESTION, answer=want,
        answer_type="binary", options=["same", "mirror"], image=f"images/{item_id}.png",
        dials={"shaded": shaded, "view_b": list(vb), "arms": n_arms, "arm_len": list(arm_len), "rotation": pool_name, "cubes": len(a),
               "rotation_matrix": R.tolist()},
        certificate={"chiral": True, "solver_canonical": s1, "solver_determinant": s2,
                     "all_cubes_visible": True},
        text_only=text_only, image_sha256=sha256_file(path),
    )


def make_odd(seed: int, out_dir: Path, idx: int, scene_out: dict | None = None) -> Item:
    """Level 6: four line drawings, three rotations of A and one rotated mirror; pick the mirror."""
    from .. import render
    rng = np.random.default_rng(seed)
    n_arms, arm_len, _ = LEVELS[6]
    for _attempt in range(400):
        a = voxel.gen_arm_figure(rng, n_arms, arm_len)
        if not voxel.is_chiral(a):
            continue
        picks = [NON_IDENTITY[int(i)] for i in rng.choice(len(NON_IDENTITY), 4, replace=False)]
        pos = int(rng.integers(4))
        figs = [voxel.rotate(voxel.mirror(a) if i == pos else a, R) for i, R in enumerate(picks)]
        if len({tuple(sorted(f)) for f in figs}) < 4:
            continue  # two identical pictures
        rel = [certify.mirror_relation_by_determinant(figs[(pos + 1) % 4], f) for f in figs]
        rel2 = [certify.mirror_relation_by_canonical(figs[(pos + 1) % 4], f) for f in figs]
        want = ["mirror" if i == pos else "same" for i in range(4)]
        if rel != want or rel2 != want:
            raise AssertionError(f"solver disagreement seed={seed}")
        if any(voxel.visible_cubes(f) != set(f) for f in figs):
            continue
        break
    else:
        raise RuntimeError(f"no odd-one-out item for seed {seed}")
    item_id = f"mirror-L6-{idx:04d}"
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    unit = 26
    ext = [render.iso_extent(f, unit) for f in figs]
    size = (int(max(w for w, _ in ext) + 50), int(max(h for _, h in ext) + 90))
    L = "ABCD"
    imgs = [iso_png(f, img_dir / f"_{item_id}_{L[i]}.png", unit, L[i], size=size, shaded=False) for i, f in enumerate(figs)]
    img = stack_images([imgs[:2], imgs[2:]], gap=30)
    path = img_dir / f"{item_id}.png"
    img.save(path)
    for c in L:
        (img_dir / f"_{item_id}_{c}.png").unlink()
    if scene_out is not None:
        scene_out["objects"] = [{"label": L[i], "cells": sorted(tuple(int(v) for v in x) for x in f)}
                                for i, f in enumerate(figs)]
        scene_out["sheet"] = None
    return Item(
        id=item_id, family="mirror", level=6, seed=seed, question=QUESTION_ODD, answer=L[pos],
        answer_type="choice", options=list(L), image=f"images/{item_id}.png",
        dials={"shaded": False, "arms": n_arms, "arm_len": list(arm_len), "rotation": "any", "cubes": len(a),
               "format": "odd-one-out"},
        certificate={"chiral": True, "solver_canonical": rel2, "solver_determinant": rel, "all_cubes_visible": True},
        text_only="Four objects are made of unit cubes at integer (x, y, z) positions. " + " ".join(
            f"Object {L[i]}: {sorted(f)}." for i, f in enumerate(figs)) +
        " Three are the same object rotated; one is its mirror image. Which one is the mirror image? "
        "Answer with a single letter: A, B, C or D.",
        image_sha256=sha256_file(path),
    )
