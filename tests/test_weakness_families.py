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


def test_routing_dial_override_rebuilds(tmp_path):
    from thirdangle.gates import check_item
    from thirdangle.items import write_dataset
    it = routing.make(3, 1, tmp_path, 0, dial=(5, 3, 9))
    write_dataset([it], tmp_path)
    assert it.dials["override"] == [5, 3, 9]
    assert check_item(it, tmp_path, tmp_path / "rb") == []


def test_prior_pull_counts_round_answers():
    from thirdangle.eval.score import prior_pull
    recs = [{"model": "m", "family": "boltcircle", "mode": "image", "error": "", "pred": p, "gold": g,
             "correct": p == g} for p, g in (("60", "61"), ("48", "47"), ("53", "53"), ("70", "73"))]
    r = prior_pull(recs)["m"]
    assert r["wrong"] == 3 and r["round_share_wrong"] == 1.0


def test_diversity_flags_identical_images(tmp_path):
    from thirdangle.gates import diversity
    a = boltcircle.make(1, 1, tmp_path, 0)
    b = boltcircle.make(2, 1, tmp_path, 1)
    assert diversity([a, b], tmp_path)["identical_images"] == 0
    b.image_sha256 = a.image_sha256
    assert diversity([a, b], tmp_path)["identical_images"] == 1
