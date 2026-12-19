"""F14 Row shift: each row of a pixel picture was slid sideways with wrap-around; which pictures could be the result?"""
import random

import pytest
from PIL import Image

from thirdangle.families import rowshift
from thirdangle.gates import check_item
from thirdangle.items import write_dataset


def test_font_glyphs_are_5_by_7_and_distinct():
    seen = set()
    for ch, g in rowshift.FONT.items():
        assert len(g) == 7 and all(len(r) == 5 and set(r) <= set("#.") for r in g), ch
        seen.add(tuple(g))
    assert len(seen) == len(rowshift.FONT)


def test_row_equivalence_two_implementations_agree_on_random_rows():
    rng = random.Random(1)
    for _ in range(500):
        w = rng.randint(3, 12)
        a = "".join(rng.choice("#.") for _ in range(w))
        b = "".join(rng.choice("#.") for _ in range(w)) if rng.random() < 0.5 else rowshift.rot(a, rng.randint(0, w))
        assert rowshift.row_equivalent(a, b) == rowshift.row_equivalent_canonical(a, b)


def test_wraparound_slide_examples():
    assert rowshift.rot("#..#.", 1) == ".#..#"
    assert rowshift.row_equivalent("#...", ".#..") and not rowshift.row_equivalent("##..", "#.#.")


def test_option_is_valid_only_if_every_row_is_a_slide_of_the_matching_row():
    orig = ["#..", "##.", "..#"]
    assert rowshift.valid(orig, ["..#", ".##", "#.."]) is True
    assert rowshift.valid(orig, ["..#", "..#", "#.."]) is False  # middle row lost a pixel
    assert rowshift.valid(orig, ["..#", "#..", "##."]) is False  # rows swapped, not slid


@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_certificate_generator_and_pixel_reading_agree(tmp_path, level):
    it = rowshift.make(40 + level, level, tmp_path, 0)
    c = it.certificate
    assert c["valid_set"] == c["valid_set_pixels"] == it.answer.split(",")
    assert it.answer_type == "multi" and it.answer == ",".join(sorted(it.answer.split(",")))
    assert c["distractors_invalid_both_solvers"]
    lo, hi = rowshift.LEVELS[level]["correct"]
    assert lo <= len(it.answer.split(",")) <= hi
    assert len(it.options) == rowshift.LEVELS[level]["options"]


def test_correct_options_are_really_changed_and_all_options_differ(tmp_path):
    it = rowshift.make(8, 3, tmp_path, 0)
    assert it.certificate["min_changed_rows"] >= 3
    assert it.certificate["all_options_distinct"]


def test_distractor_kinds_follow_the_level(tmp_path):
    kinds1 = set(rowshift.make(2, 1, tmp_path / "a", 0).dials["distractor_kinds"])
    kinds4 = set(rowshift.make(2, 4, tmp_path / "b", 0).dials["distractor_kinds"])
    assert kinds1 == {"row_swap"} and kinds4 == {"pixel_moved"}


def test_pixel_reader_recovers_original(tmp_path):
    it = rowshift.make(6, 2, tmp_path, 0)
    img = Image.open(tmp_path / it.image)
    assert rowshift.read_original(img, it.dials) == it.dials["original"]


def test_passes_gates(tmp_path):
    it = rowshift.make(15, 2, tmp_path, 0)
    write_dataset([it], tmp_path)
    assert check_item(it, tmp_path, tmp_path / "rb") == []


def test_text_only_has_bitmaps(tmp_path):
    it = rowshift.make(15, 1, tmp_path, 0)
    assert it.dials["original"][0] in it.text_only and "A:" in it.text_only
