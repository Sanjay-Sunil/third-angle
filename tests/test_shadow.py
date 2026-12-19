"""F12 Shadow match: which picture shows the ground shadow of this stack of cubes?"""
import numpy as np
import pytest

from thirdangle.families import shadow
from thirdangle.gates import check_item
from thirdangle.items import write_dataset


def _flat(H):
    return np.array(H, dtype=int)


def test_single_tall_cube_throws_a_shadow_along_the_light_direction():
    H = _flat([[0, 0, 0], [0, 2, 0], [0, 0, 0]])
    m = shadow.ray_march_mask(H, (1.0, 0.0), 1.0, lo=-1, hi=5, res=0.1)
    pt = lambda x, y: m[int(round((y + 1) / 0.1)), int(round((x + 1) / 0.1))]
    assert pt(3.5, 1.5) and pt(1.5, 1.5)            # beside it and under it
    assert not pt(3.5, 2.5) and not pt(0.5, 0.5)    # off to the side, and not toward the sun
    assert not pt(4.5, 1.5)                          # beyond the end of the shadow (x from 1 to 4)


def test_taller_means_longer_shadow():
    short = shadow.hull_mask(_flat([[1]]), (1.0, 0.0), 1.0, lo=-1, hi=5, res=0.1).sum()
    tall = shadow.hull_mask(_flat([[3]]), (1.0, 0.0), 1.0, lo=-1, hi=5, res=0.1).sum()
    assert tall > short * 1.8          # areas ~4 vs ~2 unit squares


def test_two_independent_solvers_agree_on_random_stacks():
    rng = np.random.default_rng(3)
    for _ in range(60):
        g = int(rng.integers(2, 6))
        H = rng.integers(0, 5, size=(g, g))
        u = shadow.DIRS[int(rng.integers(len(shadow.DIRS)))]
        k = float(rng.choice([0.5, 1.0, 1.5]))
        a = shadow.hull_mask(H, u, k, lo=-3, hi=g + 3, res=0.05)
        b = shadow.ray_march_mask(H, u, k, lo=-3, hi=g + 3, res=0.05)
        assert shadow.mask_mismatch(a, b) < 0.005


def test_levels_grow_in_difficulty():
    grid = [shadow.LEVELS[l][0] for l in (1, 2, 3, 4)]
    opts = [shadow.LEVELS[l][2] for l in (1, 2, 3, 4)]
    assert grid == sorted(grid) and opts == sorted(opts) and opts[-1] >= 5


@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_certificate_solvers_and_pixels_agree(level, tmp_path):
    for s in range(3):
        it = shadow.make(700 + s, level, tmp_path, s)
        c = it.certificate
        assert it.answer_type == "choice" and it.answer in it.options
        assert len(it.options) == shadow.LEVELS[level][2]
        assert c["generator_answer"] == c["pixel_answer_raymarch"] == c["pixel_answer_hull"] == it.answer
        assert c["ground_solver_mismatch"] < 0.01
        assert c["correct_iou"] >= 0.85 and c["best_distractor_iou"] <= 0.80
        assert c["min_visible_diff_px"] >= 250


def test_distractors_come_from_the_level_kinds(tmp_path):
    kinds = set()
    for s in range(4):
        kinds |= set(shadow.make(800 + s, 1, tmp_path, s).certificate["distractor_kinds"])
    assert kinds == {"other_dir"}
    kinds = set()
    for s in range(2):
        kinds |= set(shadow.make(900 + s, 4, tmp_path, s).certificate["distractor_kinds"])
    assert "lowered" in kinds and "scale" in kinds


def test_deterministic_and_byte_stable(tmp_path):
    a = shadow.make(11, 3, tmp_path / "a", 0)
    b = shadow.make(11, 3, tmp_path / "b", 0)
    assert a.image_sha256 == b.image_sha256 and a.answer == b.answer


def test_dial_override_rebuilds_and_passes_gates(tmp_path):
    it = shadow.make(21, 2, tmp_path, 0, dial=(5, 6))
    assert it.dials["override"] == [5, 6] and it.dials["grid"] == 5 and len(it.options) == 6
    write_dataset([it], tmp_path)
    assert check_item(it, tmp_path, tmp_path / "rb") == []


def test_text_only_gives_height_map_and_sun(tmp_path):
    it = shadow.make(5, 2, tmp_path, 0)
    assert it.text_only and "height" in it.text_only.lower() and "sun" in it.text_only.lower()


def test_passes_gates_at_every_level(tmp_path):
    items = [shadow.make(60 + lv, lv, tmp_path, lv) for lv in (1, 2, 3, 4)]
    write_dataset(items, tmp_path)
    for it in items:
        assert check_item(it, tmp_path, tmp_path / "rb") == [], it.id
