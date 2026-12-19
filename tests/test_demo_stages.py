import pytest

from demo import stages


def _stages(events):
    return [e["stage"] for e in events]


def test_run_fresh_event_order_count():
    ev = list(stages.run_fresh("count", 1, 3, "clean"))
    assert _stages(ev) == ["generate", "render", "determinism", "certify", "gates", "faults"]
    by = {e["stage"]: e for e in ev}
    assert by["determinism"]["identical"] is True
    assert by["gates"]["passed"] and all(r["passed"] for r in by["gates"]["rows"])
    assert all(r["caught"] for r in by["faults"]["rows"])
    assert by["render"]["viewer"]["objects"] and by["render"]["has_svg"] is True
    assert stages.get(by["certify"]["token"]).item.family == "count"


def test_run_fresh_boltcircle_has_no_viewer():
    r = next(e for e in stages.run_fresh("boltcircle", 1, 3, "clean") if e["stage"] == "render")
    assert r["viewer"] is None and r["note"] and r["has_svg"] is False


def test_run_fresh_big_seed_is_reduced():
    g = next(iter(stages.run_fresh("count", 1, 2**31 + 5, "clean")))
    assert g["stage"] == "generate" and g["seed"] == 5


def test_run_fresh_error_event(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("no count item for seed 9")
    monkeypatch.setattr(stages, "_build", boom)
    ev = list(stages.run_fresh("count", 1, 9, "clean"))
    assert ev[-1]["stage"] == "error" and "seed 9" in ev[-1]["message"] and ev[-1]["seed"] == 9


def test_load_frozen_known_and_unknown():
    out = stages.load_frozen("boltcircle-L1-0002")
    assert out["item"]["id"] == "boltcircle-L1-0002" and all(r["passed"] for r in out["gates"])
    with pytest.raises(KeyError):
        stages.load_frozen("nope")


def test_load_frozen_voxel_has_viewer():
    out = stages.load_frozen("count-L1-0000")
    assert out["viewer"]["objects"] and out["has_svg"] is True


def test_runs_are_isolated():
    t = [next(e for e in stages.run_fresh("count", 1, s, "clean") if e["stage"] == "certify")["token"]
         for s in (3, 4)]
    assert t[0] != t[1] and stages.get(t[0]).dir != stages.get(t[1]).dir


@pytest.mark.parametrize("level", [5, 6])
def test_run_fresh_mirror_high_levels_complete(level):
    ev = list(stages.run_fresh("mirror", level, 11, "clean"))
    assert _stages(ev)[-1] == "faults", ev[-1]
    assert all(r["caught"] for r in ev[-1]["rows"])
