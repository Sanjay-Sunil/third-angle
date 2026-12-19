from pathlib import Path

from thirdangle.eval import diagnose
from thirdangle.families import boltcircle, scale


def test_boltcircle_chain_grades_correct_response(tmp_path: Path):
    item = boltcircle.make(seed=1, level=1, out_dir=tmp_path, idx=0)
    quad = item.certificate["quadrant_counts"]
    response = (
        f"QUADRANT 1 (3 o'clock to 6 o'clock): {quad[0]}\n"
        f"QUADRANT 2 (6 o'clock to 9 o'clock): {quad[1]}\n"
        f"QUADRANT 3 (9 o'clock to 12 o'clock): {quad[2]}\n"
        f"QUADRANT 4 (12 o'clock to 3 o'clock): {quad[3]}\n"
        f"ANSWER: {item.answer}"
    )
    record = {"item": item.id, "model": "m", "correct": True, "response": response}
    grade = diagnose.grade_record(item.text_only, record, diagnose.CHAINS["boltcircle"])
    assert grade["failure_class"] == "correct"
    assert all(s == "correct" for s in grade["step_status"].values())


def test_boltcircle_chain_localizes_a_wrong_quadrant(tmp_path: Path):
    item = boltcircle.make(seed=1, level=1, out_dir=tmp_path, idx=0)
    quad = item.certificate["quadrant_counts"]
    bad = quad[0] + 2  # misread the first quarter
    response = (
        f"QUADRANT 1 (3 o'clock to 6 o'clock): {bad}\n"
        f"QUADRANT 2 (6 o'clock to 9 o'clock): {quad[1]}\n"
        f"QUADRANT 3 (9 o'clock to 12 o'clock): {quad[2]}\n"
        f"QUADRANT 4 (12 o'clock to 3 o'clock): {quad[3]}\n"
        f"ANSWER: {bad + quad[1] + quad[2] + quad[3]}"
    )
    record = {"item": item.id, "model": "m", "correct": False, "response": response}
    grade = diagnose.grade_record(item.text_only, record, diagnose.CHAINS["boltcircle"])
    assert grade["failure_class"] == "perception:q1"
    assert grade["step_status"]["q1"] == "wrong"
    assert grade["step_status"]["q2"] == "correct"


def test_boltcircle_chain_flags_combination_failure(tmp_path: Path):
    item = boltcircle.make(seed=1, level=1, out_dir=tmp_path, idx=0)
    quad = item.certificate["quadrant_counts"]
    response = (
        f"QUADRANT 1 (3 o'clock to 6 o'clock): {quad[0]}\n"
        f"QUADRANT 2 (6 o'clock to 9 o'clock): {quad[1]}\n"
        f"QUADRANT 3 (9 o'clock to 12 o'clock): {quad[2]}\n"
        f"QUADRANT 4 (12 o'clock to 3 o'clock): {quad[3]}\n"
        "ANSWER: 1"  # every quadrant read correctly, but it still botched the sum
    )
    record = {"item": item.id, "model": "m", "correct": False, "response": response}
    grade = diagnose.grade_record(item.text_only, record, diagnose.CHAINS["boltcircle"])
    assert grade["failure_class"] == "combination"


def test_boltcircle_chain_flags_unparsed(tmp_path: Path):
    item = boltcircle.make(seed=1, level=1, out_dir=tmp_path, idx=0)
    record = {"item": item.id, "model": "m", "correct": False, "response": "I'm not sure, maybe 70."}
    grade = diagnose.grade_record(item.text_only, record, diagnose.CHAINS["boltcircle"])
    assert grade["failure_class"] == "unparsed"


def test_scale_chain_tolerates_rounded_ratio(tmp_path: Path):
    item = scale.make(seed=1, level=1, out_dir=tmp_path, idx=0)
    true_ratio = item.certificate["measured_ratio"]
    response = f"RATIO: {true_ratio:.2f} times. ANSWER: {item.answer}"
    record = {"item": item.id, "model": "m", "correct": True, "response": response}
    grade = diagnose.grade_record(item.text_only, record, diagnose.CHAINS["scale"])
    assert grade["step_status"]["ratio"] == "correct"


def test_scale_chain_flags_misread_ratio(tmp_path: Path):
    item = scale.make(seed=1, level=1, out_dir=tmp_path, idx=0)
    true_ratio = item.certificate["measured_ratio"]
    response = f"RATIO: {true_ratio * 1.5:.2f} times. ANSWER: wrong"
    record = {"item": item.id, "model": "m", "correct": False, "response": response}
    grade = diagnose.grade_record(item.text_only, record, diagnose.CHAINS["scale"])
    assert grade["step_status"]["ratio"] == "wrong"
    assert grade["failure_class"] == "perception:ratio"


def test_summarize_chain_shapes_rates_correctly():
    grades = [
        {"model": "m", "failure_class": "correct"},
        {"model": "m", "failure_class": "perception:q1"},
        {"model": "m", "failure_class": "combination"},
        {"model": "m", "failure_class": "unparsed"},
    ]
    row = diagnose.summarize_chain(grades)[0]
    assert row["model"] == "m" and row["n"] == 4
    assert row["acc"] == 0.25
    assert row["perception_failure_share"] == 0.25
    assert row["combination_failure_share"] == 0.25
    assert row["unparsed_share"] == 0.25


def test_blank_gate_skips_families_that_dont_need_the_image():
    assert diagnose.blank_gate(0.80, 0.10) is True   # 70pt drop -- image matters, worth decomposing
    assert diagnose.blank_gate(0.30, 0.29) is False  # ~0pt drop -- not even looking, skip it
    assert diagnose.blank_gate(None, None) is True   # no evidence yet -- don't block on it


def test_breakdown_summary_counts_self_correction():
    records = [
        {"correct": True, "error": ""},
        {"correct": False, "error": ""},
        {"correct": False, "error": "timeout"},
    ]
    s = diagnose.breakdown_summary(records)
    assert s == {"n_sent": 3, "n_valid": 2, "n_errored": 1, "n_self_corrected": 1, "self_correction_rate": 0.5}
