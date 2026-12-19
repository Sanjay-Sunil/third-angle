"""The subtask-walkthrough framework: one generalized mechanism behind certificate grading
(thirdangle.eval.certify_grade, built first for `count`) and the causal-fix test.

Every family that wants a diagnosis, not just a pass/fail, decomposes its task into an ordered
chain of named subtasks with a generator-known-correct value at each step (count: three
orthographic views; boltcircle: four quadrant counts; scale: one measured ratio -- see each
family's `text_only` field, which already carries this text and doubles as the causal-fix control
input). A `Chain` tells this module how to pull the true value for each step out of `text_only`,
and how to pull the model's own transcription of each step out of its response. Everything else
here -- grading a response against the chain, summarizing many graded responses, and deciding
whether a family is even worth decomposing in the first place -- is family-agnostic.

Three pieces, run in order for a wrong item:
  1. blank_gate()     -- is the model using the image at all? If accuracy barely drops on a blank
                          image, a chain diagnosis on that family would be measuring noise, not
                          perception, so skip it.
  2. grade_record()   -- which step did it break at? (needs a `decompose`-mode response that
                          transcribes each step, and a Chain for the family)
  3. (causal fix)      -- handing the model its own `text_only` field as a plain-text prompt
                          (mode="text" in thirdangle.eval.run) and seeing if it then gets the
                          final answer right *is* the causal-fix test; no separate code needed
                          here, just a model run with mode="text" and a comparison of accuracies.

A fourth, cheaper diagnostic that needs no chain at all -- asking the model to break its own
reasoning into sub-questions (mode="breakdown") and checking whether that self-decomposition lets
it catch its own mistake -- is summarized below as `breakdown_summary()`. It runs on every family
immediately (no per-family ground truth required) but is a self-report, not a verified verdict;
read it alongside grade_record()'s checked answer, never instead of it.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Chain:
    """One family's subtask decomposition: an ordered list of step names, plus regexes that pull
    the true value (out of `text_only`) and the model's own value (out of a decompose-mode
    response) for each step. `tolerance[step]` marks a step as a measurement rather than a count:
    its true/model values are compared as floats within that relative tolerance instead of by
    exact string match (scale's ratio step is read off a drawing, not counted, so "0.84" grading
    as wrong against a true "0.8367" would be punishing rounding, not a real misread)."""

    family: str
    steps: tuple[str, ...]
    true_pattern: dict[str, re.Pattern] = field(default_factory=dict)
    model_pattern: dict[str, re.Pattern] = field(default_factory=dict)
    tolerance: dict[str, float] = field(default_factory=dict)


def _first(pattern: re.Pattern, text: str) -> str | None:
    m = pattern.search(text or "")
    return m.group(1).strip() if m else None


def _last(pattern: re.Pattern, text: str) -> str | None:
    """Last match wins: a model often restates the template or its plan first and gives its real
    reading afterwards. Takes the first non-empty capture group so a pattern may have alternatives."""
    found = None
    for m in pattern.finditer(text or ""):
        g = next((x for x in m.groups() if x is not None), None)
        if g is not None:
            found = g.strip()
    return found


def true_steps(text_only: str, chain: Chain) -> dict[str, str]:
    """The generator's own value for each step, recovered from the item's text_only field."""
    return {s: v for s in chain.steps if (v := _first(chain.true_pattern[s], text_only)) is not None}


def parse_model_steps(response: str, chain: Chain) -> dict[str, str]:
    """The model's own transcription of each step, in whatever order it wrote them."""
    return {s: v for s in chain.steps if (v := _last(chain.model_pattern[s], response)) is not None}


def grade_record(item_text_only: str, record: dict, chain: Chain) -> dict:
    """One verdict per (item, response): which steps the model read correctly, and whether a wrong
    final answer is explained by a specific wrong/missing step or by a pure combination error
    (every step right, final answer still wrong)."""
    true = true_steps(item_text_only, chain)
    model = parse_model_steps(record.get("response", ""), chain)

    step_status = {}
    for s in chain.steps:
        if s not in true:
            step_status[s] = "no_certificate"
        elif s not in model:
            step_status[s] = "not_transcribed"
        elif s in chain.tolerance:
            try:
                close = abs(float(true[s]) - float(model[s])) <= chain.tolerance[s] * float(true[s])
            except (ValueError, ZeroDivisionError):
                close = False
            step_status[s] = "correct" if close else "wrong"
        else:
            step_status[s] = "correct" if true[s] == model[s] else "wrong"

    final_correct = bool(record.get("correct"))
    wrong_steps = [s for s, st in step_status.items() if st == "wrong"]
    missing_steps = [s for s, st in step_status.items() if st == "not_transcribed"]

    if final_correct:
        failure_class = "correct"
    elif missing_steps:
        failure_class = "unparsed"
    elif wrong_steps:
        failure_class = "perception:" + "+".join(wrong_steps)
    else:
        failure_class = "combination"

    return {"item": record.get("item"), "model": record.get("model"), "chain": chain.family,
            "final_correct": final_correct, "step_status": step_status, "failure_class": failure_class}


def summarize_chain(grades: list[dict]) -> list[dict]:
    """Per model: how failures break down between a specific wrong step and a pure combination
    error -- the same shape as thirdangle.eval.certify_grade.summarize, generalized to any chain."""
    by_model = {}
    for g in grades:
        by_model.setdefault(g["model"], []).append(g)
    rows = []
    for model, gs in sorted(by_model.items()):
        n = len(gs)
        classes = Counter(g["failure_class"] for g in gs)
        rows.append({
            "model": model, "n": n,
            "acc": classes.get("correct", 0) / n if n else None,
            "perception_failure_share": sum(v for k, v in classes.items() if k.startswith("perception")) / n if n else None,
            "combination_failure_share": classes.get("combination", 0) / n if n else None,
            "unparsed_share": classes.get("unparsed", 0) / n if n else None,
        })
    return rows


def blank_gate(real_acc: float | None, blank_acc: float | None, threshold: float = 0.05) -> bool:
    """True if a family is worth decomposing at all: the model's accuracy drops by at least
    `threshold` when the real drawing is swapped for a blank one. If it doesn't, the model wasn't
    using the picture either way, and a step-by-step diagnosis would just be measuring how it
    guesses from the question text."""
    if real_acc is None or blank_acc is None:
        return True  # no blank-run evidence yet -- don't block the diagnosis on missing data
    return (real_acc - blank_acc) >= threshold


def breakdown_summary(records: list[dict]) -> dict:
    """Of the items sent to mode="breakdown" (always a model's own prior wrong answers, see
    scripts/cot_breakdown.py), how many did forcing an explicit sub-question decomposition fix?
    This is the model's own self-report, not checked against a certificate -- a high
    self-correction rate says "the model could have gotten this with more structure", a low one
    says "structure alone didn't help", but neither says *which* step it was missing; that's what
    grade_record() is for."""
    valid = [r for r in records if not r.get("error")]
    n = len(valid)
    fixed = sum(1 for r in valid if r["correct"])
    return {"n_sent": len(records), "n_valid": n, "n_errored": len(records) - n,
            "n_self_corrected": fixed, "self_correction_rate": fixed / n if n else None}


# --- family chains -----------------------------------------------------------------------------
# count's chain already exists as thirdangle.eval.certify_grade (view-grid parsing predates this
# module); it is not re-implemented here to avoid disturbing its working regexes. boltcircle and
# scale are new: their text_only format is defined alongside their generator, so the patterns
# below only have to match that one format.

_INT = r"(-?\d+)"


def _bolt_model(n: int) -> str:
    """The model's count for quadrant n. Either `QUADRANT n (...): 12` on one line, or a heading
    followed within a few lines by `12 holes/teeth/bolts`. A number that is really a clock position
    ("Quadrant 1: 3 o'clock to 6 o'clock") is rejected, so the preamble that restates the quadrants
    cannot be read as a count."""
    head = rf"QUADRANT\s*{n}\b"
    labelled = rf"{head}[^\n]*?:[* \t]*(\d+)(?![\d.]|\s*(?:o.?clock|to\b|-))"
    free = rf"{head}[^\n]*\n(?:(?!\W*quadrant\s*\d)[^\n]*\n){{0,6}}?[^\n]*?(?<!o.clock: )\b(\d+)\s+(?:holes?|teeth|tooth|bolts?|positions?)"
    return rf"(?:{labelled})|(?:{free})"

BOLTCIRCLE_CHAIN = Chain(
    family="boltcircle",
    steps=("q1", "q2", "q3", "q4"),
    true_pattern={
        "q1": re.compile(r"QUADRANT 1[^\n]*:\s*" + _INT),
        "q2": re.compile(r"QUADRANT 2[^\n]*:\s*" + _INT),
        "q3": re.compile(r"QUADRANT 3[^\n]*:\s*" + _INT),
        "q4": re.compile(r"QUADRANT 4[^\n]*:\s*" + _INT),
    },
    model_pattern={f"q{n}": re.compile(_bolt_model(n), re.I) for n in (1, 2, 3, 4)},
)

SCALE_CHAIN = Chain(
    family="scale",
    steps=("ratio",),
    true_pattern={"ratio": re.compile(r"(\d+\.\d+) times as long")},
    model_pattern={"ratio": re.compile(
        r"^\W*RATIO\s*:[^\n]*?(\d+\.?\d*)\s*(?:times|x|\u00d7)"      # RATIO: 25/28 ~ 0.89 times
        r"|^\W*RATIO\s*:\s*\**\s*(\d+\.?\d*)(?![\d.]|\s*/)", re.I | re.M)},
    tolerance={"ratio": 0.03},  # within 3% of the true ratio counts as a correct read
)

CHAINS: dict[str, Chain] = {"boltcircle": BOLTCIRCLE_CHAIN, "scale": SCALE_CHAIN}
