from thirdangle.eval.attribution import (CORRECT, NO_CAUSE, UNPARSED, attribute, attribute_records, summarize,
                                         table)
from thirdangle.items import Item


def _bolt(answer=77, dials=None, quad=(20, 19, 19, 19)):
    return Item(id="b", family="boltcircle", level=1, seed=0, question="", answer=str(answer), answer_type="int",
                dials=dials or {"positions": answer, "rings": 1}, certificate={"quadrant_counts": list(quad)})


def test_correct_and_unparsed():
    it = _bolt()
    assert attribute(it, "77") == CORRECT
    assert attribute(it, None) == UNPARSED


def test_rounded_to_nearest_10():
    assert attribute(_bolt(77), "80") == "rounded_to_nearest_10"


def test_skipped_a_quarter():
    assert attribute(_bolt(77), "57") == "skipped_a_quarter"  # 77 - 20


def test_seam_mistakes():
    assert attribute(_bolt(77), "78") == "over_by_1_to_4"
    assert attribute(_bolt(77), "76") == "under_by_1_to_4"


def test_wrong_ring_beats_seam_when_it_matches_first():
    it = _bolt(77, dials={"positions": 77, "outer_ring": 79, "inner_ring": 74, "rings": 3})
    assert attribute(it, "79") == "took_wrong_ring"
    assert attribute(it, "74") == "took_wrong_ring"


def test_ignored_omissions_on_level4():
    it = _bolt(87, dials={"positions": 90, "omitted": 3})
    assert attribute(it, "90") == "ignored_omissions"


def test_no_cause_for_a_far_miss_and_non_numbers():
    assert attribute(_bolt(77), "113") == NO_CAUSE
    assert attribute(_bolt(77), "abc") == NO_CAUSE


def _route(answer="C"):
    return Item(id="r", family="routing", level=1, seed=0, question="", answer=answer, answer_type="choice",
                options=list("ABCDE"))


def test_routing_neighbouring_outlet():
    assert attribute(_route("C"), "B") == "neighbouring_outlet"
    assert attribute(_route("C"), "D") == "neighbouring_outlet"
    assert attribute(_route("C"), "A") == NO_CAUSE
    assert attribute(_route("A"), "B") == "neighbouring_outlet"  # edge: only one neighbour


def test_family_without_hypotheses_is_no_cause():
    it = Item(id="s", family="scale", level=1, seed=0, question="", answer="A", answer_type="choice",
              options=list("AB"))
    assert attribute(it, "B") == NO_CAUSE


def test_records_summary_and_table():
    items = {"b": _bolt(77)}
    recs = [{"item": "b", "model": "m", "mode": "image", "pred": "80"},
            {"item": "b", "model": "m", "mode": "image", "pred": "113"},
            {"item": "b", "model": "m", "mode": "image", "pred": "77"},
            {"item": "b", "model": "m", "mode": "blind", "pred": "5"},   # not image mode: skipped
            {"item": "b", "model": "m", "mode": "image", "pred": "1", "error": "x"},  # errored: skipped
            {"item": "zz", "model": "m", "mode": "image", "pred": "1"}]  # unknown item: skipped
    rows = attribute_records(recs, items)
    assert [r["cause"] for r in rows] == ["rounded_to_nearest_10", NO_CAUSE, CORRECT]
    s = summarize(rows)
    assert s[0]["wrong"] == 2 and s[0]["no_cause_share"] == 0.5
    assert "rounded_to_nearest_10" in table(s)
