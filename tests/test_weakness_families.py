from thirdangle.eval.run import parse
from thirdangle.families import boltcircle, impossible, routing, scale, spot


def test_boltcircle_pixel_recount_matches(tmp_path):
    for lvl in (1, 2, 3, 4):
        it = boltcircle.make(30 + lvl, lvl, tmp_path, 0)
        assert it.certificate["generator_count"] == it.certificate["pixel_recount"] == int(it.answer)


def test_routing_walk_and_ambiguity_check(tmp_path):
    it = routing.make(4, 4, tmp_path, 0)
    assert it.certificate["walk_outlet"] == it.answer
    # a pipe ending on another pipe's corner is ambiguous
    assert not routing.geometry_ok([[(0, 0), (2, 0), (2, 2)], [(2, 0), (2, -2)]])
    assert routing.geometry_ok([[(0, 0), (3, 0)], [(1, -1), (1, 1)]])


def test_routing_parses_letters_beyond_d(tmp_path):
    it = routing.make(9, 4, tmp_path, 1)
    assert parse("ANSWER: K | CONFIDENCE: 40", it)[0] == "K"


def test_spot_only_the_answer_view_differs(tmp_path):
    for lvl in (1, 2, 3, 4):
        it = spot.make(50 + lvl, lvl, tmp_path, 0)
        assert it.certificate["differing_views"] == [it.answer]


def test_scale_remeasure(tmp_path):
    for lvl in (1, 2, 3, 4):
        it = scale.make(70 + lvl, lvl, tmp_path, 0)
        c = it.certificate
        assert c["generator_mm"] == c["remeasured_mm"] == c["option_mm"]
        assert c["min_distractor_gap"] >= it.dials["gap"] * 0.85


def test_impossible_cycle_logic():
    front = {0: {1}, 1: {2}, 2: {0}}
    assert impossible.find_cycle(range(3), front) and impossible.depth_order(range(3), front) is None
    front = {0: {1}, 1: {2}, 2: set()}
    assert not impossible.find_cycle(range(3), front) and impossible.depth_order(range(3), front) == [0, 1, 2]


def test_impossible_items_balanced_and_certified(tmp_path):
    a = impossible.make(5, 3, tmp_path, 0)
    b = impossible.make(6, 3, tmp_path, 1)
    assert (a.answer, b.answer) == ("possible", "impossible")
    assert a.certificate["depth_order_exists"] and not a.certificate["occlusion_cycle"]
    assert b.certificate["occlusion_cycle"] and not b.certificate["depth_order_exists"]
    assert parse("ANSWER: impossible | CONFIDENCE: 60", b)[0] == "impossible"
    assert parse("ANSWER: possible | CONFIDENCE: 60", a)[0] == "possible"
