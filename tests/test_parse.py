from thirdangle.eval.run import parse
from thirdangle.eval.score import ece, summarize, wilson
from thirdangle.items import Item


def _item(t, ans="mirror", opts=("same", "mirror")):
    return Item(id="x", family="mirror", level=1, seed=0, question="", answer=ans, answer_type=t, options=list(opts))


def test_parse_binary_with_markdown():
    assert parse("blah\nANSWER: **mirror**\n\nCONFIDENCE: **78**", _item("binary")) == ("mirror", 78)
    assert parse("ANSWER: same | CONFIDENCE: 90", _item("binary")) == ("same", 90)


def test_parse_choice_and_int():
    assert parse("ANSWER: (C) | CONFIDENCE: 40", _item("choice", "C", "ABCD"))[0] == "C"
    assert parse("ANSWER: 12 cubes | CONFIDENCE: 60", _item("int", "12", ()))[0] == "12"


def test_parse_uses_last_answer():
    assert parse("ANSWER: same\n...\nANSWER: mirror | CONFIDENCE: 5", _item("binary"))[0] == "mirror"


def test_unparsed():
    assert parse("no idea", _item("binary")) == (None, None)


def test_wilson_and_ece():
    lo, hi = wilson(5, 10)
    assert 0.2 < lo < 0.5 < hi < 0.8
    recs = [{"confidence": 90, "correct": False}, {"confidence": 90, "correct": True}]
    assert abs(ece(recs) - 0.4) < 1e-9
    rows = summarize([{"model": "m", "mode": "image", "family": "f", "level": 1, "correct": True, "pred": "a",
                       "confidence": 50, "cost_usd": 0.1}])
    assert rows[0]["acc"] == 1.0


def test_agreement():
    from thirdangle.eval.score import agreement
    recs = [{"item": "i", "model": "m", "mode": "image", "pred": "same"},
            {"item": "i", "model": "m", "mode": "reworded", "pred": "mirror"},
            {"item": "j", "model": "m", "mode": "image", "pred": "A"},
            {"item": "j", "model": "m", "mode": "reworded", "pred": "A"}]
    assert agreement(recs)["m"] == {"agree": 0.5, "n": 2}


def test_pia_and_circular():
    from thirdangle.eval.score import circular_accuracy, pia
    recs = [{"gold": "A", "pred": "A", "correct": True}, {"gold": "B", "pred": "A", "correct": False}]
    assert abs(pia(recs) - (0.5 * 0.5) / 4) < 1e-9
    rs = [{"model": "m", "mode": "image", "family": "match", "item": f"match-L1-0000{s}", "correct": True}
          for s in ("", "-c1", "-c2", "-c3")]
    assert circular_accuracy(rs)["m"] == {"acc": 1.0, "n": 1}
