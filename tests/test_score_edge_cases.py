"""Edge cases for how a model reply becomes a scored answer (run.parse and score.*)."""
import pytest

from thirdangle.eval.run import parse
from thirdangle.eval.score import circular_accuracy, ece, is_round, prior_pull, summarize, wilson
from thirdangle.items import Item


def _int_item(answer="75"):
    return Item(id="x", family="boltcircle", level=1, seed=0, question="", answer=answer, answer_type="int")


def _choice_item(answer="C"):
    return Item(id="x", family="routing", level=1, seed=0, question="", answer=answer, answer_type="choice",
                options=list("ABCD"))


@pytest.mark.parametrize("reply,expected", [
    ("ANSWER: 75", "75"),
    ("ANSWER: 75.0", "75"),
    ("ANSWER: about 75", "75"),
    ("ANSWER: ~75", "75"),
    ("ANSWER: approximately 75 holes", "75"),
    ("ANSWER: **75**", "75"),
    ("answer: 75", "75"),
    ("ANSWER: 75%", "75"),
    ("ANSWER: 1,200", "1200"),
    ("ANSWER: -3", "-3"),
])
def test_int_answers_that_mean_one_number(reply, expected):
    assert parse(reply, _int_item())[0] == expected


@pytest.mark.parametrize("reply", [
    "ANSWER: 75 or 76",       # hedge: two numbers
    "ANSWER: 75-80",          # range
    "ANSWER: 7.5",            # scale slip: not a whole number, must not become 7
    "ANSWER: seventy-five",   # words are not parsed
    "I think it is 75",       # no ANSWER line
    "",                       # empty reply
    "ANSWER:",                # no value
])
def test_int_answers_that_are_not_one_whole_number(reply):
    assert parse(reply, _int_item())[0] is None


def test_scale_slip_is_wrong_not_right():
    # 7.5 vs 75: a decimal reply must never be scored as the truncated integer 7 or as 75
    assert parse("ANSWER: 7.5", _int_item("7"))[0] is None
    assert parse("ANSWER: 7.5", _int_item("75"))[0] != "75"


def test_two_answer_lines_use_the_last():
    assert parse("ANSWER: 75\n...changed my mind...\nANSWER: 76", _int_item())[0] == "76"


def test_confidence_on_the_same_line_is_not_a_second_number():
    assert parse("ANSWER: 8 CONFIDENCE: 45", _int_item("8")) == ("8", 45)
    assert parse("ANSWER: 75 holes | CONFIDENCE: 60", _int_item()) == ("75", 60)


def test_confidence_is_capped_and_optional():
    assert parse("ANSWER: 75 | CONFIDENCE: 150", _int_item())[1] == 100
    assert parse("ANSWER: 75", _int_item())[1] is None


def test_choice_reply_with_extra_words():
    assert parse("ANSWER: Outlet (C) | CONFIDENCE: 70", _choice_item())[0] == "C"
    assert parse("ANSWER: none of them", _choice_item())[0] is None


def test_wilson_edges():
    assert wilson(0, 0) == (0.0, 0.0)
    lo, hi = wilson(0, 40)
    assert lo == 0.0 and 0.05 < hi < 0.12
    lo, hi = wilson(40, 40)
    assert hi == 1.0 and 0.88 < lo < 0.97


def test_summarize_counts_unparsed_errors_and_top_answer_share():
    recs = [
        {"model": "m", "mode": "image", "family": "f", "level": 1, "correct": True, "pred": "5", "confidence": 90},
        {"model": "m", "mode": "image", "family": "f", "level": 1, "correct": False, "pred": "5", "confidence": 90},
        {"model": "m", "mode": "image", "family": "f", "level": 1, "correct": False, "pred": None, "confidence": None},
        {"model": "m", "mode": "image", "family": "f", "level": 1, "correct": False, "pred": None, "error": "boom"},
    ]
    row = summarize(recs)[0]
    assert row["n"] == 3 and row["errors"] == 1 and row["unparsed"] == 1
    assert row["correct"] == 1 and row["confident_wrong"] == 1
    assert row["top_answer_share"] == 1.0  # both parsed answers are "5"


def test_ece_ignores_records_without_confidence():
    assert ece([{"confidence": None, "correct": True}]) is None


def test_is_round_and_prior_pull():
    assert is_round(60) and is_round(72) and not is_round(77)
    recs = [{"model": "m", "family": "boltcircle", "mode": "image", "pred": "80", "gold": "77", "correct": False},
            {"model": "m", "family": "boltcircle", "mode": "image", "pred": "77", "gold": "77", "correct": True}]
    out = prior_pull(recs)["m"]
    assert out["wrong"] == 1 and out["round_share_wrong"] == 1.0 and out["round_share_truth"] == 0.0


def test_circular_accuracy_needs_all_four_rotations():
    def rec(i, ok):
        return {"model": "m", "mode": "image", "family": "match", "item": f"match-L1-0001-c{i}", "correct": ok}
    assert circular_accuracy([rec(i, True) for i in range(4)])["m"]["acc"] == 1.0
    assert circular_accuracy([rec(0, True), rec(1, True), rec(2, True), rec(3, False)])["m"]["acc"] == 0.0
    assert circular_accuracy([rec(0, True), rec(1, True)]) == {}  # incomplete group is not scored


def test_baseline_is_the_share_of_the_most_common_correct_answer():
    recs = [{"model": "m", "mode": "image", "family": "f", "level": 1, "correct": c, "pred": p, "gold": g,
             "confidence": 50} for c, p, g in [(True, "A", "A"), (False, "A", "B"), (False, "A", "A"), (True, "C", "C")]]
    row = summarize(recs)[0]
    assert row["baseline_acc"] == 0.5  # gold is A, B, A, C: always saying A is right half the time
