"""F11 Depth order: size says one thing, the floor says another. Which post is nearest (or farthest)?"""
import pytest
from PIL import Image

from thirdangle.families import depth
from thirdangle.gates import check_item
from thirdangle.items import write_dataset


def test_floor_geometry_roundtrip():
    for z in (2.4, 3.0, 5.5, 9.0):
        y = depth.base_y(z)
        assert y > depth.HORIZON
        assert depth.depth_from_base_y(y) == pytest.approx(z, rel=1e-9)


def test_nearer_floor_points_sit_lower_in_the_picture():
    assert depth.base_y(2.5) > depth.base_y(3.5) > depth.base_y(6.0)


def test_levels_table_has_more_posts_and_tighter_gaps_as_level_rises():
    posts = [depth.LEVELS[l][0] for l in (1, 2, 3, 4)]
    ratios = [depth.LEVELS[l][1] for l in (1, 2, 3, 4)]
    assert posts == sorted(posts) and ratios == sorted(ratios, reverse=True)
    assert depth.LEVELS[1][0] >= 4 and depth.LEVELS[4][1] > 1.05


@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_certificate_floor_reading_agrees_with_generator(level, tmp_path):
    for s in range(6):
        it = depth.make(300 + s, level, tmp_path, s)
        c = it.certificate
        assert it.answer_type == "choice" and it.answer in it.options
        assert c["generator_answer"] == c["pixel_answer"] == it.answer
        assert c["pixel_depth_error_max"] <= 0.03
        assert c["pixel_order_matches"] is True
        assert c["min_depth_ratio"] >= depth.LEVELS[level][1] * 0.999


@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_size_cue_gives_the_wrong_answer(level, tmp_path):
    for s in range(6):
        it = depth.make(400 + s, level, tmp_path, s)
        c = it.certificate
        assert c["size_cue_answer"] != it.answer
        assert c["size_cue_conflicts"] is True
        assert c["size_cue_answer"] in it.options


def test_both_questions_occur_and_text_matches(tmp_path):
    asks = set()
    for s in range(30):
        it = depth.make(500 + s, 2, tmp_path, s)
        asks.add(it.certificate["ask"])
        assert ("nearest" if it.certificate["ask"] == "nearest" else "farthest") in it.question
    assert asks == {"nearest", "farthest"}


def test_read_posts_reports_one_post_per_label_left_to_right(tmp_path):
    it = depth.make(7, 3, tmp_path, 0)
    posts = depth.read_posts(Image.open(tmp_path / it.image))
    assert len(posts) == it.dials["posts"]
    assert [p["x"] for p in posts] == sorted(p["x"] for p in posts)
    assert all(p["base_y"] > depth.HORIZON and p["height"] > 20 for p in posts)


def test_deterministic_and_byte_stable(tmp_path):
    a = depth.make(11, 4, tmp_path / "a", 0)
    b = depth.make(11, 4, tmp_path / "b", 0)
    assert a.image_sha256 == b.image_sha256 and a.answer == b.answer


def test_dial_override_rebuilds_and_passes_gates(tmp_path):
    it = depth.make(21, 2, tmp_path, 0, dial=(6, 1.1))
    assert it.dials["override"] == [6, 1.1] and it.dials["posts"] == 6
    write_dataset([it], tmp_path)
    assert check_item(it, tmp_path, tmp_path / "rb") == []


def test_text_only_lists_every_post(tmp_path):
    it = depth.make(5, 1, tmp_path, 0)
    assert it.text_only and all(f"{o}:" in it.text_only for o in it.options)


def test_passes_gates_at_every_level(tmp_path):
    items = [depth.make(60 + lv, lv, tmp_path, lv) for lv in (1, 2, 3, 4)]
    write_dataset(items, tmp_path)
    for it in items:
        assert check_item(it, tmp_path, tmp_path / "rb") == [], it.id
