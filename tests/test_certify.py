import numpy as np

from thirdangle import certify, voxel


def test_single_column_count_forced():
    col = {(0, 0, 0), (0, 0, 1), (0, 0, 2)}
    assert certify.count_bounds(col) == (3, 3)


def test_ambiguous_count_detected():
    # 2x2 footprint, one cube high: silhouettes also fit 3 cubes in an L? No: top view
    # requires all 4 footprint cells, so forced. Make an ambiguous case with height.
    part = {(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1), (1, 1, 1)}
    lo, hi = certify.count_bounds(part)
    assert lo < hi  # diagonal towers vs. filled top layer both fit the silhouettes


def test_forced_matches_generator():
    rng = np.random.default_rng(0)
    for _ in range(10):
        p = voxel.gen_block_part(rng, 6, 3)
        lo, hi = certify.count_bounds(p)
        assert lo <= len(p) <= hi


def test_mirror_solvers_agree():
    rng = np.random.default_rng(5)
    for _ in range(20):
        a = voxel.gen_arm_figure(rng)
        if not voxel.is_chiral(a):
            continue
        R = voxel.ROTATIONS[int(rng.integers(24))]
        for want, base in (("same", a), ("mirror", voxel.mirror(a))):
            b = voxel.rotate(base, R)
            assert certify.mirror_relation_by_canonical(a, b) == want
            assert certify.mirror_relation_by_determinant(a, b) == want
