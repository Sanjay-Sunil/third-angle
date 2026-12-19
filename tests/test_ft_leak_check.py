import importlib.util
from pathlib import Path

from thirdangle.items import Item

_spec = importlib.util.spec_from_file_location("build_ft_data", Path(__file__).resolve().parents[1] / "scripts" / "build_ft_data.py")
ft = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ft)


def _it(i, level, seed, sha, text="QUADRANT 1: 1"):
    return Item(id=f"b-{i}", family="boltcircle", level=level, seed=seed, question="", answer="1", answer_type="int",
                image_sha256=sha, text_only=text)


def _sets(overrides=None):
    sets = {"train": [_it(f"tr{lv}{k}", lv, 1000 + lv * 1000 + k, f"tr{lv}{k}") for lv in (1, 2, 3, 4) for k in range(750)],
            "val": [_it(f"va{lv}{k}", lv, 100000 + lv * 100 + k, f"va{lv}{k}") for lv in (1, 2, 3, 4) for k in range(50)],
            "t1": [_it(f"t1{lv}{k}", lv, 500000 + lv * 100 + k, f"t1{lv}{k}") for lv in (1, 2, 3, 4) for k in range(10)],
            "t2": [_it(f"t2{lv}{k}", lv, 600000 + lv * 100 + k, f"t2{lv}{k}") for lv in (1, 2, 3, 4) for k in range(25)],
            "t3": [_it(f"t3{lv}{k}", lv, 700000 + lv * 100 + k, f"t3{lv}{k}") for lv in (1, 2, 3, 4) for k in range(10)]}
    sets.update(overrides or {})
    return sets


def test_clean_sets_pass():
    assert ft.leak_check(_sets()) == []


def test_shared_seed_is_caught():
    s = _sets()
    s["train"][0] = _it("x", 1, s["t2"][0].seed, "unique")
    assert any("seeds shared between train and t2" in p for p in ft.leak_check(s))


def test_shared_image_is_caught():
    s = _sets()
    s["val"][0] = _it("x", 1, 424242, s["t1"][0].image_sha256)
    assert any("identical images shared between val and t1" in p for p in ft.leak_check(s))


def test_wrong_level_count_and_missing_text_are_caught():
    s = _sets()
    s["t2"] = s["t2"][:-1]
    s["train"][5] = _it("y", 1, 987654, "ysha", text="")
    problems = ft.leak_check(s)
    assert any("t2 level 4: 24 items" in p for p in problems)
    assert any("no text_only" in p for p in problems)
