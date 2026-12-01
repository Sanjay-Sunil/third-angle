from thirdangle.gates import fault_injection, run_gates
from thirdangle.generate import build


def test_gates_pass_and_faults_caught(tmp_path):
    build(tmp_path, 11, {"mirror": 2, "match": 2, "count": 2}, (1, 2), log=lambda *_: None)
    g = run_gates(tmp_path)
    assert g["passed"] == g["items"] == 12 and not g["dataset_failures"]
    fi = fault_injection(tmp_path, n_per_kind=3)
    assert all(v["caught"] == v["total"] > 0 for v in fi.values())
