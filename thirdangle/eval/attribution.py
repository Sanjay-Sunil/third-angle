"""Cause labels for wrong answers: which specific mistake reproduces the wrong answer?

Each family has an ordered list of "what if the model made mistake X" hypotheses. A hypothesis
predicts the exact wrong answer the mistake would give, from numbers the generator already
stores (dials, certificate quarter counts). A wrong answer gets the label of the FIRST hypothesis
that reproduces it, or `no_cause` if none does. No model calls are needed: this runs on answers
already recorded in runs/*.jsonl.

A label says "this mistake would give exactly this answer". It is not proof the model made that
mistake, and the ordered list means a coincidence is credited to the earlier hypothesis.

`over_by_1_to_4` and `under_by_1_to_4` are the loose ones: a small miscount, often a hole counted twice or
missed where two quarters meet, but the stored numbers cannot say which. Read them as "off by a few".

Not checkable from stored numbers (no per-hole or per-pipe layout is kept): "counted only visible
holes", "stopped at a bend" and "took the neighbouring pipe at a crossing" (only the nearest-outlet
version is tested here, as `neighbouring_outlet`).
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from ..items import Item, read_dataset

# Counts a person would expect on a flange or gear without looking (round or catalogue sizes).
STANDARD_COUNTS = frozenset({4, 6, 8, 10, 12, 16, 20, 24, 30, 32, 36, 40, 48, 50, 60, 64, 72, 75, 80, 90, 96,
                             100, 120, 128})

NO_CAUSE = "no_cause"
UNPARSED = "unparsed"
CORRECT = "correct"


def _to_int(x) -> int | None:
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def boltcircle_hypotheses(item: Item) -> list[tuple[str, set[int]]]:
    """Ordered (label, set of answers that mistake would give) for one bolt-circle item."""
    gold = int(item.answer)
    quad = [int(q) for q in item.certificate.get("quadrant_counts", [])]
    d = item.dials or {}
    hyps: list[tuple[str, set[int]]] = []
    if "outer_ring" in d:  # level 2: three close rings, asked for the middle one
        hyps.append(("took_wrong_ring", {int(d["outer_ring"]), int(d["inner_ring"])}))
    if "omitted" in d:  # level 4: holes left out, model answers the full pattern
        hyps.append(("ignored_omissions", {int(d["positions"])}))
    if quad:
        hyps.append(("skipped_a_quarter", {gold - q for q in quad if q}))
    hyps.append(("rounded_to_nearest_10", {round(gold / 10) * 10} - {gold}))
    hyps.append(("over_by_1_to_4", {gold + k for k in (1, 2, 3, 4)}))
    hyps.append(("under_by_1_to_4", {gold - k for k in (1, 2, 3, 4)}))
    hyps.append(("standard_count", set(STANDARD_COUNTS) - {gold}))
    return hyps


def routing_hypotheses(item: Item) -> list[tuple[str, set[str]]]:
    """Routing keeps only the true outlet, so the one testable mistake is landing on a next-door outlet."""
    opts = list(item.options)
    i = opts.index(item.answer) if item.answer in opts else -1
    near = {opts[j] for j in (i - 1, i + 1) if 0 <= j < len(opts)} if i >= 0 else set()
    return [("neighbouring_outlet", near)]


HYPOTHESES = {"boltcircle": boltcircle_hypotheses, "routing": routing_hypotheses}


def attribute(item: Item, pred) -> str:
    """The label for one answer: correct, unparsed, the first matching cause, or no_cause."""
    if pred is None:
        return UNPARSED
    if str(pred) == str(item.answer):
        return CORRECT
    make = HYPOTHESES.get(item.family)
    if make is None:
        return NO_CAUSE
    key = _to_int(pred) if item.answer_type == "int" else str(pred)
    if key is None:
        return NO_CAUSE
    for label, answers in make(item):
        if key in answers:
            return label
    return NO_CAUSE


def attribute_records(records: list[dict], items: dict[str, Item]) -> list[dict]:
    """One row per image-mode answer to a family that has hypotheses."""
    rows = []
    for r in records:
        it = items.get(r["item"])
        if it is None or it.family not in HYPOTHESES or r.get("mode") != "image" or r.get("error"):
            continue
        rows.append({"item": r["item"], "family": it.family, "level": it.level, "model": r["model"],
                     "gold": it.answer, "pred": r.get("pred"), "cause": attribute(it, r.get("pred"))})
    return rows


def summarize(rows: list[dict]) -> list[dict]:
    """Per (family, model): wrong-answer count and the share of those wrong answers per cause."""
    groups = defaultdict(list)
    for r in rows:
        if r["cause"] != CORRECT:
            groups[(r["family"], r["model"])].append(r["cause"])
    out = []
    for (family, model), causes in sorted(groups.items()):
        n = len(causes)
        c = Counter(causes)
        out.append({"family": family, "model": model, "wrong": n,
                    "no_cause_share": c.get(NO_CAUSE, 0) / n, "unparsed": c.get(UNPARSED, 0),
                    "causes": {k: v / n for k, v in c.most_common() if k not in (NO_CAUSE, UNPARSED)}})
    return out


def table(summary: list[dict]) -> str:
    labels = sorted({k for s in summary for k in s["causes"]})
    head = ["family", "model", "wrong", *labels, NO_CAUSE]
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for s in summary:
        cells = [s["family"], s["model"], str(s["wrong"])]
        cells += [f"{s['causes'].get(k, 0):.0%}" for k in labels]
        cells.append(f"{s['no_cause_share']:.0%}")
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def load_runs(path: Path) -> list[dict]:
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Label the likely cause of each wrong answer (no model calls).")
    ap.add_argument("dataset", type=Path, help="dataset folder, e.g. data/v4")
    ap.add_argument("runs", type=Path, help="run file, e.g. runs/v4.jsonl")
    ap.add_argument("--json", type=Path, help="also write the per-model summary here")
    a = ap.parse_args(argv)
    items = {i.id: i for i in read_dataset(a.dataset)}
    summary = summarize(attribute_records(load_runs(a.runs), items))
    print(table(summary))
    if a.json:
        a.json.write_text(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
