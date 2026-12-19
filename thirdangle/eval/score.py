"""Scores: accuracy with Wilson intervals, calibration, consistency, blind gain."""
from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def ece(records: list[dict], bins: int = 10) -> float | None:
    """Expected calibration error from verbalised confidence (0-100)."""
    rs = [r for r in records if r.get("confidence") is not None]
    if not rs:
        return None
    buckets = defaultdict(list)
    for r in rs:
        b = min(bins - 1, int(r["confidence"] / 100 * bins))
        buckets[b].append(r)
    total = 0.0
    for b, group in buckets.items():
        acc = sum(r["correct"] for r in group) / len(group)
        conf = sum(r["confidence"] for r in group) / len(group) / 100
        total += len(group) / len(rs) * abs(acc - conf)
    return total


def load(path: Path) -> list[dict]:
    recs = [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    # keep the latest record per (item, model, mode, repeat)
    latest = {}
    for r in recs:
        latest[(r["item"], r["model"], r["mode"], r.get("repeat", 0))] = r
    return list(latest.values())


def summarize(records: list[dict], keys=("model", "mode", "family", "level")) -> list[dict]:
    groups = defaultdict(list)
    for r in records:
        groups[tuple(r[k] for k in keys)].append(r)
    rows = []
    for g, rs in sorted(groups.items()):
        valid = [r for r in rs if not r.get("error")]
        k = sum(r["correct"] for r in valid)
        n = len(valid)
        lo, hi = wilson(k, n)
        confident_wrong = sum(1 for r in valid if not r["correct"] and (r.get("confidence") or 0) >= 80)
        preds = [r["pred"] for r in valid if r["pred"] is not None]
        bias = (max(preds.count(x) for x in set(preds)) / len(preds)) if preds else None
        golds = [r["gold"] for r in valid if r.get("gold") is not None]
        # the score of a "model" that always gives the single most common correct answer in this cell
        baseline = (max(golds.count(x) for x in set(golds)) / len(golds)) if golds else None
        rows.append({**dict(zip(keys, g)), "n": n, "top_answer_share": bias, "baseline_acc": baseline, "correct": k, "acc": k / n if n else None,
                     "ci_lo": lo, "ci_hi": hi, "unparsed": sum(1 for r in valid if r["pred"] is None),
                     "errors": len(rs) - n, "confident_wrong": confident_wrong,
                     "ece": ece(valid), "cost_usd": sum(r.get("cost_usd") or 0 for r in rs)})
    return rows


def consistency(records: list[dict]) -> dict:
    """Share of (item, model) pairs whose answer is identical across repeats."""
    by = defaultdict(list)
    for r in records:
        if r["mode"] == "image":
            by[(r["item"], r["model"])].append(r["pred"])
    multi = {k: v for k, v in by.items() if len(v) > 1}
    if not multi:
        return {}
    per_model = defaultdict(list)
    for (it, m), preds in multi.items():
        per_model[m].append(len(set(preds)) == 1)
    return {m: sum(v) / len(v) for m, v in per_model.items()}


def table(rows: list[dict], cols=None) -> str:
    cols = cols or ["model", "mode", "family", "level", "n", "acc", "baseline_acc", "ci_lo", "ci_hi", "confident_wrong", "ece"]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        cells = []
        for c in cols:
            v = r.get(c)
            cells.append(f"{v:.2f}" if isinstance(v, float) else ("" if v is None else str(v)))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def agreement(records: list[dict], mode_a: str = "image", mode_b: str = "reworded") -> dict:
    """Per model: share of items answered identically under two wordings of the same task."""
    a = {(r["item"], r["model"]): r["pred"] for r in records if r["mode"] == mode_a and r.get("repeat", 0) == 0}
    b = {(r["item"], r["model"]): r["pred"] for r in records if r["mode"] == mode_b and r.get("repeat", 0) == 0}
    per = defaultdict(list)
    for k in a.keys() & b.keys():
        per[k[1]].append(a[k] == b[k])
    return {m: {"agree": sum(v) / len(v), "n": len(v)} for m, v in per.items()}


def pia(records: list[dict], options=("A", "B", "C", "D")) -> float | None:
    """Position-Invariant Accuracy (PIA, Tan et al. 2024, arXiv:2410.16983): (1/M) sum_i (C_i/Pr_i)(C_i/N)."""
    rs = [r for r in records if r.get("gold") in options and not r.get("error")]
    if not rs:
        return None
    n = len(rs)
    total = 0.0
    for o in options:
        picked = sum(1 for r in rs if r["pred"] == o)
        correct = sum(1 for r in rs if r["pred"] == o and r["correct"])
        if picked:
            total += (correct / picked) * (correct / n)
    return total / len(options)


def circular_accuracy(records: list[dict]) -> dict:
    """MMBench CircularEval: a match item counts only if all its option rotations are correct."""
    import re as _re
    groups = defaultdict(list)
    for r in records:
        if r["mode"] == "image" and r["family"] == "match" and not r.get("error"):
            groups[(r["model"], _re.sub(r"-c\d$", "", r["item"]))].append(r["correct"])
    per = defaultdict(list)
    for (m, _), v in groups.items():
        if len(v) == 4:
            per[m].append(all(v))
    return {m: {"acc": sum(v) / len(v), "n": len(v)} for m, v in per.items()}


ROUND = (4, 6, 10, 12)


def is_round(v: int) -> bool:
    return any(v % k == 0 for k in ROUND)


def prior_pull(records: list[dict], family: str = "boltcircle") -> dict:
    """Do wrong counts drift to 'standard' numbers (multiples of 4, 6, 10, 12)? Per model:
    share of wrong answers that are round vs share of true answers that are round, and the mean signed error."""
    out = {}
    for m in sorted({r["model"] for r in records}):
        rs = [r for r in records if r["model"] == m and r["family"] == family and r["mode"] == "image"
              and not r.get("error") and r["pred"] is not None]
        wrong = [r for r in rs if not r["correct"]]
        if not wrong:
            continue
        out[m] = {"wrong": len(wrong),
                  "round_share_wrong": sum(is_round(int(r["pred"])) for r in wrong) / len(wrong),
                  "round_share_truth": sum(is_round(int(r["gold"])) for r in rs) / len(rs),
                  "mean_signed_error": sum(int(r["pred"]) - int(r["gold"]) for r in wrong) / len(wrong),
                  "mean_abs_rel_error": sum(abs(int(r["pred"]) - int(r["gold"])) / int(r["gold"]) for r in wrong) / len(wrong)}
    return out
