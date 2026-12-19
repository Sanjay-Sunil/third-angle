"""Build webstudy/explain_data/summary.json: the "Why it failed" tab's data file.

Separate from webstudy/metrics_data/summary.json (the frozen v4 leaderboard, 3 models, 5
families) -- this is the newer explainability study: Claude Haiku/Sonnet over all 10 families,
the blank-image sanity check, and the count-family certificate-grading + causal-fix results.

    python scripts/build_explain_data.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from thirdangle.eval.score import load, summarize  # noqa: E402
from thirdangle.eval.certify_grade import grade_run, summarize as grade_summarize  # noqa: E402
from thirdangle.eval import diagnose  # noqa: E402

MODEL_META = {
    "claude-api:claude-haiku-4-5-20251001": {"label": "Claude Haiku 4.5"},
    "claude-api:claude-sonnet-5": {"label": "Claude Sonnet 5"},
    "claude:opus": {"label": "Claude Opus 5.5"},
}
BREAKDOWN_SOURCES = {
    "claude-api:claude-haiku-4-5-20251001": "runs/breakdown_haiku.jsonl",
    "claude-api:claude-sonnet-5": "runs/breakdown_sonnet.jsonl",
}
FAMILIES = ["boltcircle", "routing", "count", "section", "assembly", "scale", "match", "mirror", "spot",
            "impossible"]


def family_table():
    haiku = load(ROOT / "runs/full_haiku.jsonl")
    sonnet = load(ROOT / "runs/full_sonnet.jsonl")
    # Opus: the frozen v4 report (runs/v4.jsonl, model id "claude:opus") covers
    # boltcircle/routing/scale/spot/impossible; runs/full_opus.jsonl (model id
    # "claude-api:claude-opus-4-5") covers the other 5, run later -- different model id strings for
    # the same model, so normalize before grouping or summarize() would split them into two rows.
    opus = [{**r, "model": "opus"} for r in load(ROOT / "runs/v4.jsonl") if r["model"] == "claude:opus"]
    if (ROOT / "runs/full_opus.jsonl").exists():
        opus += [{**r, "model": "opus"} for r in load(ROOT / "runs/full_opus.jsonl")]
    h = {r["family"]: r for r in summarize(haiku, keys=("model", "family"))}
    s = {r["family"]: r for r in summarize(sonnet, keys=("model", "family"))}
    o = {r["family"]: r for r in summarize(opus, keys=("model", "family"))}
    return [{"family": f, "haiku_acc": (h[f]["acc"] if f in h else None), "haiku_n": h.get(f, {}).get("n", 0),
              "sonnet_acc": (s[f]["acc"] if f in s else None), "sonnet_n": s.get(f, {}).get("n", 0),
              "opus_acc": (o[f]["acc"] if f in o else None), "opus_n": o.get(f, {}).get("n", 0)}
             for f in FAMILIES]


def blank_table():
    blank = load(ROOT / "runs/full_blank.jsonl")
    haiku = load(ROOT / "runs/full_haiku.jsonl")
    sonnet = load(ROOT / "runs/full_sonnet.jsonl")
    b = {(r["model"].split(":")[-1], r["family"]): r["acc"] for r in summarize(blank, keys=("model", "family"))}
    h = {r["family"]: r["acc"] for r in summarize(haiku, keys=("model", "family"))}
    s = {r["family"]: r["acc"] for r in summarize(sonnet, keys=("model", "family"))}
    rows = []
    for f in FAMILIES:
        hr, hb = h.get(f), b.get(("claude-haiku-4-5-20251001", f))
        sr, sb = s.get(f), b.get(("claude-sonnet-5", f))
        gap = None
        if hr is not None and hb is not None and sr is not None and sb is not None:
            gap = ((hr - hb) + (sr - sb)) / 2
        rows.append({"family": f, "haiku_real": hr, "haiku_blank": hb, "sonnet_real": sr, "sonnet_blank": sb,
                      "avg_gap": gap})
    rows.sort(key=lambda r: (r["avg_gap"] if r["avg_gap"] is not None else 99))
    return rows


def certificate_grading():
    grades = grade_run(ROOT / "data/pilot", ROOT / "runs/count_decompose.jsonl")
    return grade_summarize(grades)


def causal_fix():
    text = load(ROOT / "runs/count_text.jsonl")
    image_haiku = load(ROOT / "runs/full_haiku.jsonl")  # not count-pilot scale; use count_decompose's own image acc
    decompose = load(ROOT / "runs/count_decompose.jsonl")
    img_acc = {r["model"]: r["acc"] for r in summarize(decompose, keys=("model",))}
    text_acc = {r["model"]: r["acc"] for r in summarize(text, keys=("model",))}
    rows = []
    for m in ("claude:haiku", "claude:sonnet", "claude:opus"):
        if m in img_acc or m in text_acc:
            rows.append({"model": m, "own_perception_acc": img_acc.get(m), "given_correct_views_acc": text_acc.get(m)})
    return rows


def breakdown_self_correction():
    """Stage 4 of the diagnosis pipeline (thirdangle.eval.diagnose.breakdown_summary): of the
    items each model previously got wrong, how many did forcing an explicit sub-question
    breakdown fix on its own, per family? No per-family ground truth needed -- runs/breakdown_*
    was already collected by scripts/cot_breakdown.py over all 10 families."""
    rows = []
    for model, path in BREAKDOWN_SOURCES.items():
        p = ROOT / path
        if not p.exists():
            continue
        recs = load(p)
        by_family = {}
        for r in recs:
            by_family.setdefault(r["family"], []).append(r)
        for family, rs in sorted(by_family.items()):
            s = diagnose.breakdown_summary(rs)
            rows.append({"model": MODEL_META[model]["label"], "family": family, **s})
    return rows


def main(out_path: str = "webstudy/explain_data/summary.json") -> Path:
    out = {
        "generated_from": ["runs/full_haiku.jsonl", "runs/full_sonnet.jsonl", "runs/full_blank.jsonl",
                           "runs/count_decompose.jsonl", "runs/count_text.jsonl", "runs/breakdown_haiku.jsonl",
                           "runs/breakdown_sonnet.jsonl"],
        "models": [{"id": m, **MODEL_META[m]} for m in MODEL_META],
        "families": FAMILIES,
        "by_family": family_table(),
        "blank_vs_real": blank_table(),
        "certificate_grading": certificate_grading(),
        "causal_fix": causal_fix(),
        "breakdown_self_correction": breakdown_self_correction(),
    }
    path = ROOT / out_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    return path


if __name__ == "__main__":
    print("wrote", main())
