from pathlib import Path

from thirdangle import voxel
from thirdangle.families import count, match, mirror
from thirdangle.generate import build
from thirdangle.items import read_dataset


def test_determinism(tmp_path):
    a = mirror.make(42, 3, "mirror", tmp_path / "a", 0)
    b = mirror.make(42, 3, "mirror", tmp_path / "b", 0)
    assert a.image_sha256 == b.image_sha256 and a.answer == b.answer
    c1 = count.make(9, 2, tmp_path / "a", 0)
    c2 = count.make(9, 2, tmp_path / "b", 0)
    assert c1.image_sha256 == c2.image_sha256


def test_count_certificate(tmp_path):
    it = count.make(3, 3, tmp_path, 0)
    assert it.certificate["cpsat_min"] == it.certificate["cpsat_max"] == int(it.answer)


def test_match_options_and_answer(tmp_path):
    it = match.make(4, 2, tmp_path, 0)
    assert it.answer in "ABCD"
    assert it.dials["distractors"].count("answer") == 1


def test_build_and_balance(tmp_path):
    items = build(tmp_path, 3, {"mirror": 4, "match": 2, "count": 2}, (1, 2), log=lambda *_: None)
    assert len(items) == 16
    mirrors = [i for i in items if i.family == "mirror"]
    assert sum(i.answer == "same" for i in mirrors) == len(mirrors) // 2
    back = read_dataset(tmp_path)
    assert [i.id for i in back] == [i.id for i in items]
    assert (tmp_path / "manifest.sha256").exists()
    for i in items:
        assert (tmp_path / i.image).exists()


def test_first_angle_count_rebuilds_and_states_convention(tmp_path):
    from thirdangle.gates import run_gates
    items = build(tmp_path, 4, {"count": 2}, (1,), families=("count",), log=lambda *_: None, first_angle_mix=True)
    assert [i.dials["convention"] for i in items] == ["third", "first"]
    assert "first-angle" in items[1].question
    assert run_gates(tmp_path)["passed"] == 2
