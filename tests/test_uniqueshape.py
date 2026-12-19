"""F15 Unique shapes: count the distinct outlines among many turned copies."""
import numpy as np
import pytest
from PIL import Image

from thirdangle.families import uniqueshape as us
from thirdangle.gates import check_item
from thirdangle.items import write_dataset


def _blob(seed):
    return us.make_blob(np.random.default_rng(seed))


def test_a_turned_copy_is_the_same_shape_and_a_different_blob_is_not():
    a = _blob(1)
    turned = us.turn(a, 117.0)
    assert us.rotation_iou(a, turned) > 0.95
    assert us.rotation_iou(a, _blob(2)) < 0.9


def test_mirror_image_is_not_counted_as_a_turned_copy():
    a = _blob(3)
    flipped = a * np.array([-1.0, 1.0])
    assert us.rotation_iou(a, flipped) < us.rotation_iou(a, us.turn(a, 40))
    assert us.mirror_gap(a, flipped) < 0.05  # but the mirror test sees them as mirrors of each other


@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_certificate_generator_and_pixel_recount_agree(tmp_path, level):
    it = us.make(60 + level, level, tmp_path, 0)
    c = it.certificate
    classes, shapes, delta = us.LEVELS[level]
    assert c["generator_classes"] == c["pixel_classes"] == int(it.answer)
    assert abs(int(it.answer) - classes) <= 1 and int(it.answer) >= 2
    assert c["shapes_drawn"] == c["shapes_found"] == shapes
    assert c["min_between_class_gap"] >= delta and c["max_within_class_gap"] <= 0.08
    assert c["no_mirror_pairs"] and it.answer_type == "int"


def test_every_class_is_drawn_at_least_twice(tmp_path):
    it = us.make(9, 3, tmp_path, 0)
    assert min(it.dials["class_sizes"]) >= 2 and sum(it.dials["class_sizes"]) == us.LEVELS[3][1]


def test_pixel_recount_works_on_the_png_alone(tmp_path):
    it = us.make(12, 2, tmp_path, 0)
    assert us.count_classes_from_image(Image.open(tmp_path / it.image)) == (int(it.answer), us.LEVELS[2][1])


def test_shapes_never_touch_each_other(tmp_path):
    it = us.make(14, 4, tmp_path, 0)
    assert it.certificate["shapes_found"] == us.LEVELS[4][1]  # touching outlines would merge into one contour


def test_dial_override_rebuilds_and_passes_gates(tmp_path):
    it = us.make(5, 1, tmp_path, 0, dial=(7, 28))
    assert int(it.answer) == 7 and it.dials["override"] == [7, 28]
    write_dataset([it], tmp_path)
    assert check_item(it, tmp_path, tmp_path / "rb") == []


def test_passes_gates_at_every_level(tmp_path):
    items = [us.make(70 + lv, lv, tmp_path, lv) for lv in (1, 2, 3, 4)]
    write_dataset(items, tmp_path)
    for it in items:
        assert check_item(it, tmp_path, tmp_path / "rb") == [], it.id


def test_class_count_varies_within_a_level_so_the_level_does_not_give_the_answer_away(tmp_path):
    answers = {int(us.make(100 + i, 2, tmp_path, i).answer) for i in range(10)}
    classes = us.LEVELS[2][0]
    assert answers == {classes - 1, classes, classes + 1}
