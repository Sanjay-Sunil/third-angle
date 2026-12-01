import json

from thirdangle.generate import build
from thirdangle.study import build_study, score_study


def test_study_roundtrip(tmp_path):
    ds = tmp_path / "ds"
    items = build(ds, 5, {"mirror": 2, "match": 1, "count": 1}, (1,), log=lambda *_: None)
    page = build_study(ds, tmp_path / "study")
    html = page.read_text()
    assert "ITEMS" in html and items[0].id in html
    # the page must not leak answers
    data = json.loads(html.split("const ITEMS = ")[1].split(";\nconst KEY")[0])
    assert all("answer" not in d for d in data)
    exp = tmp_path / "h.json"
    exp.write_text(json.dumps({"participant": "t", "answers": {i.id: {"answer": i.answer, "seconds": 3} for i in items}}))
    rows = score_study(ds, [exp])
    assert all(r["acc"] == 1.0 for r in rows)
