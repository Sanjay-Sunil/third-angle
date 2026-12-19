"""Pipeline wiring for the five v5 families: generate -> gates -> fault injection -> export -> breakpoint."""
import json

import pytest

from thirdangle import gates
from thirdangle.eval.run import parse
from thirdangle.generate import FAMILIES, NEW_FAMILIES, SIMPLE, build, item_seed
from thirdangle.items import Item, read_dataset, write_dataset

OLD = ("mirror", "match", "count", "section", "assembly", "boltcircle", "routing", "spot", "scale", "impossible")


def test_new_families_are_appended_so_frozen_seeds_do_not_move():
    assert FAMILIES[:10] == OLD
    assert FAMILIES[10:] == NEW_FAMILIES == ("depth", "shadow", "laser", "rowshift", "uniqueshape")
    assert all(f in SIMPLE for f in NEW_FAMILIES)
    # values recorded before the new families existed (data/v4 was built from these)
    assert item_seed(7, "boltcircle", 1, 0) == (7 * 1_000_003 + 5 * 10_007 + 101) % (2**31)
    assert item_seed(7, "impossible", 4, 3) == (7 * 1_000_003 + 9 * 10_007 + 4 * 101 + 3) % (2**31)


def test_build_makes_certified_items_for_every_new_family(tmp_path):
    items = build(tmp_path, 5, {f: 1 for f in NEW_FAMILIES}, (1, 2, 3, 4), families=NEW_FAMILIES, log=lambda *_: None)
    assert len(items) == 5 * 4
    assert {i.family for i in items} == set(NEW_FAMILIES)
    assert len({i.image_sha256 for i in items}) == len(items)
    g = gates.run_gates(tmp_path)
    assert g["failed"] == {} and g["passed"] == g["items"] == 20 and not g["dataset_failures"]


def test_fault_injection_catches_every_corruption_on_new_families(tmp_path):
    build(tmp_path, 6, {f: 2 for f in NEW_FAMILIES}, (1, 2), families=NEW_FAMILIES, log=lambda *_: None)
    fi = gates.fault_injection(tmp_path, n_per_kind=6)
    assert all(v["caught"] == v["total"] > 0 for v in fi.values()), fi


@pytest.mark.parametrize("answer,expect", [("A,C", "A,D"), ("B", "C"), ("A,B,C,D", "A")])
def test_corrupt_answer_always_changes_a_multi_select_answer(answer, expect):
    it = Item(id="x", family="rowshift", level=1, seed=1, question="", answer=answer, answer_type="multi",
              options=list("ABCD"))
    bad = gates.corrupt_answer(it)
    assert bad != answer and set(bad.split(",")) <= set("ABCD") and bad == ",".join(sorted(set(bad.split(","))))


def test_corrupt_answer_keeps_int_and_choice_behaviour():
    i = Item(id="x", family="count", level=1, seed=1, question="", answer="7", answer_type="int")
    c = Item(id="x", family="spot", level=1, seed=1, question="", answer="B", answer_type="choice", options=list("ABC"))
    assert gates.corrupt_answer(i) == "8" and gates.corrupt_answer(c) == "C"


def test_parse_multi_select_answers():
    it = Item(id="x", family="rowshift", level=1, seed=1, question="", answer="A,C", answer_type="multi",
              options=list("ABCD"))
    assert parse("ANSWER: A and C | CONFIDENCE: 70", it)[0] == "A,C"
    assert parse("ANSWER: c, a | CONFIDENCE: 70", it)[0] == "A,C"
    assert parse("ANSWER: A, C, E | CONFIDENCE: 70", it)[0] == "A,C"  # E is not an option
    assert parse("ANSWER: none | CONFIDENCE: 70", it)[0] is None
    assert parse("no answer line", it)[0] is None


def test_harbor_export_oracle_answers_for_new_families(tmp_path):
    from thirdangle.harbor_export import export
    build(tmp_path / "ds", 3, {f: 1 for f in NEW_FAMILIES}, (1,), families=NEW_FAMILIES, log=lambda *_: None)
    assert export(tmp_path / "ds", tmp_path / "h") == 5
    for it in read_dataset(tmp_path / "ds"):
        assert it.answer.replace(" ", "") in (tmp_path / "h" / it.id / "solution" / "solve.sh").read_text()
        assert (tmp_path / "h" / it.id / "environment" / "image.png").exists()


def test_breakpoint_dials_cover_dial_families_and_use_the_family_generator():
    from thirdangle import breakpoint as bp
    assert {"routing", "laser", "depth", "uniqueshape"} <= set(bp.DIALS)
    for fam in ("laser", "depth", "uniqueshape"):
        spec = bp.DIALS[fam]
        assert spec["values"] == sorted(spec["values"]) and len(spec["values"]) >= 4
        assert len(spec["override"](spec["values"][0])) >= 2


def test_text_only_exists_where_geometry_can_be_written_down(tmp_path):
    for fam in ("laser", "rowshift", "shadow", "depth"):
        it = SIMPLE[fam].make(12, 1, tmp_path, 0)
        assert len(it.text_only) > 40, fam


def test_rebuild_of_every_family_level_is_byte_stable(tmp_path):
    for fam in NEW_FAMILIES:
        for lvl in (1, 2, 3, 4):
            a = SIMPLE[fam].make(31 + lvl, lvl, tmp_path / "a", 0)
            b = SIMPLE[fam].make(31 + lvl, lvl, tmp_path / "b", 0)
            assert (a.image_sha256, a.answer, a.certificate) == (b.image_sha256, b.answer, b.certificate), (fam, lvl)


def test_dataset_jsonl_roundtrip_keeps_multi_answers(tmp_path):
    it = SIMPLE["rowshift"].make(5, 2, tmp_path, 0)
    write_dataset([it], tmp_path)
    back = read_dataset(tmp_path)[0]
    assert back.answer == it.answer and back.answer_type == "multi"
    json.loads(back.to_json())
