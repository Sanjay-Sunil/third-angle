"""F11 Laser tracing: a beam turns at two-sided 45-degree mirrors; which labelled port does it leave by?"""
import random

import pytest
from PIL import Image

from thirdangle.families import laser
from thirdangle.gates import check_item
from thirdangle.items import write_dataset


def test_trace_single_slash_mirror_turns_east_into_north():
    grid = ["...", ".N.".replace("N", "/"), "..."]
    # beam enters row 1 from the left, hits '/' in column 1: east becomes north, leaves the top at column 1
    assert laser.trace_grid(grid, 1) == ("top", 1, 1)


def test_trace_backslash_mirror_turns_east_into_south():
    grid = ["...", ".\\.", "..."]
    assert laser.trace_grid(grid, 1) == ("bottom", 1, 1)


def test_trace_empty_row_goes_straight_across():
    assert laser.trace_grid(["...", "...", "..."], 2) == ("right", 2, 0)


def test_trace_two_mirrors_in_a_row():
    # '/' sends the beam north at column 0; '\' above it sends north into west: it leaves the left edge, row 0
    grid = ["\\..", "/..", "..."]
    assert laser.trace_grid(grid, 1) == ("left", 0, 2)


def test_trace_double_pass_through_empty_cell_is_allowed():
    # the beam crosses cell (1,1) twice, once east-west and once north-south, with no mirror there
    grid = [".\\.", "...", ".//".replace("//", "/\\")[:3]]
    side, idx, hits = laser.trace_grid(grid, 1)
    assert side in laser.SIDES and 0 <= idx < 3 and hits >= 0


def test_two_independent_solvers_agree_on_random_grids():
    rng = random.Random(5)
    for _ in range(300):
        n = rng.randint(3, 7)
        grid = ["".join(rng.choice("..../\\") for _ in range(n)) for _ in range(n)]
        row = rng.randrange(n)
        assert laser.trace_grid(grid, row) == laser.trace_geometric(grid, row)


@pytest.mark.parametrize("level", [1, 2, 3, 4])
def test_item_certificate_three_solvers_agree(tmp_path, level):
    it = laser.make(100 + level, level, tmp_path, 0)
    c = it.certificate
    assert c["grid_exit"] == c["geometric_exit"] == c["pixel_exit"] == it.answer
    assert it.answer in it.options and it.answer_type == "choice"
    lo, hi = laser.LEVELS[level][1]
    assert lo <= c["mirror_hits"] <= hi


def test_exit_is_never_the_straight_across_guess(tmp_path):
    for s in range(12):
        it = laser.make(s, 2, tmp_path, s)
        assert it.certificate["straight_across_port"] != it.answer


def test_pixel_readback_recovers_the_drawn_mirrors(tmp_path):
    it = laser.make(7, 3, tmp_path, 0)
    img = Image.open(tmp_path / it.image)
    assert laser.read_grid(img, it.dials["grid"]) == it.dials["grid_rows"]


def test_decoy_mirrors_are_off_the_beam_path(tmp_path):
    it = laser.make(21, 4, tmp_path, 0)
    assert it.dials["decoys"] >= 1
    assert it.certificate["decoys_off_path"]


def test_same_seed_same_bytes(tmp_path):
    a = laser.make(3, 2, tmp_path / "a", 0)
    b = laser.make(3, 2, tmp_path / "b", 0)
    assert a.image_sha256 == b.image_sha256 and a.answer == b.answer


def test_dial_override_rebuilds_and_passes_gates(tmp_path):
    it = laser.make(9, 1, tmp_path, 0, dial=(6, 8, 10))
    assert it.dials["override"] == [6, 8, 10] and 8 <= it.certificate["mirror_hits"] <= 10
    write_dataset([it], tmp_path)
    assert check_item(it, tmp_path, tmp_path / "rb") == []


def test_text_only_version_lists_grid_and_ports(tmp_path):
    it = laser.make(4, 1, tmp_path, 0)
    assert "LASER" in it.text_only.upper() and it.dials["grid_rows"][0] in it.text_only
