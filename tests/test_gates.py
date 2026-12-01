from thirdangle.gates import fault_injection, run_gates
from thirdangle.generate import build


def test_gates_pass_and_faults_caught(tmp_path):
    build(tmp_path, 11, {"mirror": 2, "match": 2, "count": 2}, (1, 2), log=lambda *_: None)
    g = run_gates(tmp_path)
    assert g["passed"] == g["items"] == 12 and not g["dataset_failures"]
    fi = fault_injection(tmp_path, n_per_kind=3)
    assert all(v["caught"] == v["total"] > 0 for v in fi.values())


def test_photo_twins_rebuild(tmp_path):
    items = build(tmp_path, 2, {"match": 1, "count": 1}, (1,), families=("match", "count"), log=lambda *_: None,
                  photo_twins=1)
    twins = [i for i in items if i.dials.get("medium") == "photo"]
    assert len(twins) == 2 and all(t.answer for t in twins)
    g = run_gates(tmp_path)
    assert g["passed"] == g["items"] == 4


def test_circular_match_variants(tmp_path):
    items = build(tmp_path, 8, {"match": 1}, (1,), families=("match",), log=lambda *_: None, circular=True)
    assert len(items) == 4 and len({i.answer for i in items}) == 4  # answer moves through every slot
    assert run_gates(tmp_path)["passed"] == 4
