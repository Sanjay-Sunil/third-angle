import shutil

import pytest

from thirdangle import gates
from thirdangle.families import assembly, count, match, mirror, section
from thirdangle.generate import make_twin


def _make(family, level, seed, out, scene_out):
    if family == "mirror":
        return mirror.make(seed, level, "same", out, 0, scene_out=scene_out)
    mod = {"count": count, "match": match, "section": section, "assembly": assembly}[family]
    return mod.make(seed, level, out, 0, scene_out=scene_out)


CASES = [(f, lvl) for f in ("count", "match", "section", "assembly", "mirror") for lvl in (1, 3)] + [("mirror", 6)]


@pytest.mark.parametrize("family,level", CASES)
def test_with_and_without_scene_out_identical(tmp_path, family, level):
    a, b = tmp_path / "a", tmp_path / "b"
    sc = {}
    ia = _make(family, level, 5, a, None)
    ib = _make(family, level, 5, b, sc)
    assert ia == ib
    assert (a / ia.image).read_bytes() == (b / ib.image).read_bytes()
    assert sc["objects"] and all(o["cells"] == sorted(o["cells"]) for o in sc["objects"])


def test_count_scene_matches_answer(tmp_path):
    sc = {}
    it = _make("count", 2, 5, tmp_path, sc)
    assert [o["label"] for o in sc["objects"]] == ["part"]
    assert len(sc["objects"][0]["cells"]) == int(it.answer)
    assert sc["sheet"]["convention"] == "third" and sc["sheet"]["cut"] is None


def test_match_scene_has_five_objects_and_answer_option(tmp_path):
    sc = {}
    it = _make("match", 2, 5, tmp_path, sc)
    assert [o["label"] for o in sc["objects"]] == ["answer part", "A", "B", "C", "D"]
    by = {o["label"]: o["cells"] for o in sc["objects"]}
    assert by[it.answer] == by["answer part"]


def test_section_sheet_has_cut(tmp_path):
    sc = {}
    _make("section", 2, 5, tmp_path, sc)
    assert sc["sheet"]["cut"] is not None


def test_mirror_l6_has_four_objects(tmp_path):
    sc = {}
    _make("mirror", 6, 5, tmp_path, sc)
    assert [o["label"] for o in sc["objects"]] == ["A", "B", "C", "D"] and sc["sheet"] is None


def test_mirror_l1_ab(tmp_path):
    sc = {}
    _make("mirror", 1, 5, tmp_path, sc)
    assert [o["label"] for o in sc["objects"]] == ["A", "B"]


def test_assembly_labels(tmp_path):
    sc = {}
    _make("assembly", 2, 5, tmp_path, sc)
    assert [o["label"] for o in sc["objects"]] == ["given piece", "A", "B", "C", "D"]
    assert sc["sheet"] is None


def test_rebuild_passes_scene_out_for_twin(tmp_path):
    base = tmp_path / "base"
    it = count.make(5, 1, base, 0)
    twin = make_twin(it, base, "photo")
    sc = {}
    gates.rebuild(twin, tmp_path / "rb", scene_out=sc)
    assert sc["objects"]
