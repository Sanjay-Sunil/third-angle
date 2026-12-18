"""Certificate-grading for the count family: don't just check the final number, check whether the
model read each of the three orthographic views correctly before it combined them.

This only works because every item's generator-known silhouettes are recoverable from its
`text_only` field (see thirdangle/families/count.py), which already contains the exact FRONT/TOP/RIGHT
grids used as the proof's ground truth. A "decompose" eval run (thirdangle/eval/run.py) asks the model
to transcribe the same three grids from the image before answering, so its transcription can be
diffed against that ground truth cell by cell. A wrong final count is then explained as either:

  - a perception failure: one or more transcribed views don't match the true silhouette, or
  - a combination failure: all three views were transcribed correctly, but the final count is wrong
    anyway -- the model can see the geometry, it just can't combine it into a cube count.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from ..items import Item, read_dataset

VIEWS = ("FRONT", "TOP", "RIGHT")

_TRUE_VIEW_RE = {
    "FRONT": re.compile(r"FRONT view[^\n]*:\n((?:[#.]+\n?)+)"),
    "TOP": re.compile(r"TOP view[^\n]*:\n((?:[#.]+\n?)+)"),
    "RIGHT": re.compile(r"RIGHT view[^\n]*:\n((?:[#.]+\n?)+)"),
}
_MODEL_VIEW_RE = {
    # Models wrap headers in markdown ("**FRONT:**"), sometimes add a line of commentary before the
    # grid, and wrap grids in code fences. Skip the header line, skip up to 3 lines that are neither
    # a fence nor a pure grid line, skip an optional fence line, then take only '#'/'.' lines.
    v: re.compile(rf"{v}[^\n]*\n(?:(?!(?:[#.]+\n)|```)[^\n]*\n){{0,3}}(?:```[a-z]*\n)?((?:[#.]+\n)+)", re.I)
    for v in VIEWS
}


def _rows(block: str) -> list[str]:
    return [ln.strip() for ln in block.strip("\n").splitlines() if ln.strip()]


def true_grids(item: Item) -> dict[str, list[str]]:
    """The generator's own FRONT/TOP/RIGHT silhouettes, recovered from text_only."""
    out = {}
    for v, pat in _TRUE_VIEW_RE.items():
        m = pat.search(item.text_only or "")
        if m:
            out[v] = _rows(m.group(1))
    return out


def parse_model_grids(text: str) -> dict[str, list[str]]:
    """The model's transcribed FRONT/TOP/RIGHT grids, in whatever order it wrote them."""
    out = {}
    for v, pat in _MODEL_VIEW_RE.items():
        m = pat.search(text or "")
        if m:
            out[v] = _rows(m.group(1))
    return out


def grid_matches(true_rows: list[str], model_rows: list[str]) -> bool:
    return true_rows == model_rows


def grade_record(item: Item, record: dict) -> dict:
    """One verdict per (item, response): which views were read correctly, and whether the final
    answer is explained by a perception error or a pure combination error."""
    true = true_grids(item)
    text = record.get("response", "")
    model = parse_model_grids(text)

    view_status = {}
    for v in VIEWS:
        if v not in true:
            view_status[v] = "no_certificate"
        elif v not in model:
            view_status[v] = "not_transcribed"
        else:
            view_status[v] = "correct" if grid_matches(true[v], model[v]) else "wrong"

    final_correct = bool(record.get("correct"))
    wrong_views = [v for v, s in view_status.items() if s == "wrong"]
    missing_views = [v for v, s in view_status.items() if s == "not_transcribed"]

    if final_correct:
        failure_class = "correct"
    elif missing_views:
        failure_class = "unparsed"
    elif wrong_views:
        failure_class = "perception:" + "+".join(sorted(wrong_views))
    else:
        failure_class = "combination"

    return {
        "item": item.id, "level": item.level, "model": record["model"], "repeat": record.get("repeat", 0),
        "final_correct": final_correct, "view_status": view_status, "failure_class": failure_class,
        "model_grids": model,  # the model's own transcription (right or wrong) of every view it gave
    }


def grade_run(items_path: Path, runs_path: Path) -> list[dict]:
    items = {i.id: i for i in read_dataset(items_path) if i.family == "count"}
    latest = {}
    for line in Path(runs_path).read_text().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("mode") != "decompose":
            continue
        latest[(rec["item"], rec["model"], rec.get("repeat", 0))] = rec  # keep the newest per key
    grades = []
    for rec in latest.values():
        if rec.get("error"):
            continue
        item = items.get(rec["item"])
        if item is None:
            continue
        grades.append(grade_record(item, rec))
    return grades


def summarize(grades: list[dict]) -> list[dict]:
    """Per model: how failures break down between perception and combination errors."""
    by_model = {}
    for g in grades:
        by_model.setdefault(g["model"], []).append(g)
    rows = []
    for model, gs in sorted(by_model.items()):
        n = len(gs)
        classes = Counter(g["failure_class"] for g in gs)
        per_view_wrong = Counter()
        for g in gs:
            for v, s in g["view_status"].items():
                if s == "wrong":
                    per_view_wrong[v] += 1
        rows.append({
            "model": model, "n": n,
            "acc": classes.get("correct", 0) / n if n else None,
            "perception_failure_share": sum(v for k, v in classes.items() if k.startswith("perception")) / n if n else None,
            "combination_failure_share": classes.get("combination", 0) / n if n else None,
            "unparsed_share": classes.get("unparsed", 0) / n if n else None,
            "front_wrong": per_view_wrong.get("FRONT", 0), "top_wrong": per_view_wrong.get("TOP", 0),
            "right_wrong": per_view_wrong.get("RIGHT", 0),
        })
    return rows


def table(rows: list[dict]) -> str:
    cols = ["model", "n", "acc", "perception_failure_share", "combination_failure_share", "unparsed_share",
            "front_wrong", "top_wrong", "right_wrong"]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        cells = [f"{r[c]:.2f}" if isinstance(r[c], float) else str(r[c]) for c in cols]
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)
