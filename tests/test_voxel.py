import numpy as np
import pytest

from thirdangle import voxel

L_PART = voxel.normalize({(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 2)})


def test_24_rotations_unique_and_proper():
    keys = {tuple(R.flatten()) for R in voxel.ROTATIONS}
    assert len(keys) == 24
    assert all(round(np.linalg.det(R)) == 1 for R in voxel.ROTATIONS)


def test_rotation_preserves_identity_under_canonical():
    for R in voxel.ROTATIONS:
        assert voxel.same_up_to_rotation(L_PART, voxel.rotate(L_PART, R))


TRIPOD = voxel.normalize({(0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 2)})


def test_tripod_with_distinct_arms_is_chiral():
    assert voxel.is_chiral(TRIPOD)
    assert not voxel.same_up_to_rotation(TRIPOD, voxel.mirror(TRIPOD))


def test_equal_arm_tripod_is_achiral():
    # x and z arms both length 2: swapping x and z is a mirror symmetry
    assert not voxel.is_chiral(L_PART)


def test_symmetric_bar_is_achiral():
    bar = voxel.normalize({(0, 0, 0), (1, 0, 0), (2, 0, 0)})
    assert not voxel.is_chiral(bar)


def test_connectivity():
    assert voxel.is_connected(L_PART)
    assert not voxel.is_connected({(0, 0, 0), (2, 0, 0)})


@pytest.mark.parametrize("seed", range(10))
def test_generators_valid(seed):
    rng = np.random.default_rng(seed)
    a = voxel.gen_arm_figure(rng)
    assert voxel.is_connected(a)
    b = voxel.gen_block_part(rng, 9, 4)
    assert len(b) == 9 and voxel.is_connected(b)
    # no overhangs
    assert all(z == 0 or (x, y, z - 1) in b for x, y, z in b)


def test_depth_and_silhouette_front():
    sil = voxel.silhouette(L_PART, "front")
    assert sil == {(0, 0), (1, 0), (2, 0), (0, 1), (0, 2)}
    dm = voxel.depth_map(L_PART, "front")
    assert dm[(0, 0)] == 0


def test_drawing_signature_detects_moved_cube():
    moved = voxel.normalize((L_PART - {(0, 1, 0)}) | {(1, 1, 0)})
    assert voxel.drawing_signature(moved) != voxel.drawing_signature(L_PART)


def test_visible_cubes_hides_back_cube():
    # a cube directly behind-left-below a big block is hidden from the iso viewpoint
    block = {(x, y, z) for x in range(2) for y in range(2) for z in range(2)}
    assert voxel.visible_cubes(block) != set(block)  # the (0,1,0) corner cube is hidden
    assert voxel.visible_cubes(L_PART) == set(L_PART)
