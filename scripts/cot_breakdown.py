"""Tool 2b: a family-agnostic companion to certify_grade.py.

certify_grade.py needs a per-family ground-truth parser (built so far only for `count`), so it gives
a *verified* perception-vs-combination verdict, but only for one family. This script instead asks
the model to break its own reasoning into explicit sub-questions, for every item ANY family got
wrong -- no per-family ground truth needed, so it runs on all 10 families immediately. The tradeoff:
it's the model's own self-report, not checked against a certificate, so it's a qualitative read on
*where the model thinks it went wrong* rather than a proven verdict. Read the two together: where
certify_grade's verified answer and this self-report agree, trust it more; where they disagree,
that disagreement is itself informative (the model may not know why it's wrong).

    python scripts/cot_breakdown.py
"""
from __future__ import annotations

from pathlib import Path

from thirdangle.eval.run import run
from thirdangle.eval.score import load
from thirdangle.items import read_dataset

SOURCES = {
    "claude-api:claude-haiku-4-5-20251001": ("runs/full_haiku.jsonl", "runs/breakdown_haiku.jsonl"),
    "claude-api:claude-sonnet-5": ("runs/full_sonnet.jsonl", "runs/breakdown_sonnet.jsonl"),
    "claude-api:claude-opus-4-5": ("runs/full_opus.jsonl", "runs/breakdown_opus.jsonl"),
}
DATA_DIRS = ["data/v2", "data/v3", "data/v4"]


def main():
    for model, (src, out) in SOURCES.items():
        src_path = Path(src)
        if not src_path.exists():
            print(f"skip {model}: {src} not found")
            continue
        recs = load(src_path)
        wrong_ids = {r["item"] for r in recs if not r.get("error") and not r["correct"]}
        if not wrong_ids:
            print(f"{model}: nothing wrong in {src}")
            continue
        print(f"{model}: {len(wrong_ids)} wrong items to break down")
        keep = lambda i, ids=wrong_ids: i.id in ids  # noqa: E731
        for data_dir in DATA_DIRS:
            ids_here = {i.id for i in read_dataset(data_dir) if i.id in wrong_ids}
            if not ids_here:
                continue
            run(Path(data_dir), [model], ["breakdown"], Path(out), workers=6, filter_fn=keep)


if __name__ == "__main__":
    main()
