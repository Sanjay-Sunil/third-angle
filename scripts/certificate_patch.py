"""Tool 3: localize the broken sub-claim (certify_grade.py), then hand the model a correction and
re-ask -- a causal test, not just a correlation.

Two versions, run together here:
  - full fix: give the TRUE grid for every view (correct ones restated, wrong ones corrected), so
    the model has complete, accurate information. This is the clean ceiling test.
  - marginal fix (per wrong view, when >1 view was wrong): give the TRUE grid for exactly ONE wrong
    view, and the model's OWN ORIGINAL transcription (right or wrong) for every other view -- i.e.
    change only one thing at a time, holding the model's own (possibly still-wrong) perception of
    the rest fixed. This isolates which specific view's correction, alone, recovers the answer.

Earlier version of this script only told the model "the other views were already correct" without
restating them -- since each call is a fresh, memory-less request, the model had nothing to actually
recall, which confounded the result. This version always restates every view's content explicitly.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from thirdangle.eval.backends import make_backend
from thirdangle.eval.certify_grade import grade_run, true_grids
from thirdangle.eval.run import FORMAT
from thirdangle.items import read_dataset

_ANS = re.compile(r"ANSWER\s*[:：]\s*\**\s*(-?\d+)", re.I)
VIEWS = ("FRONT", "TOP", "RIGHT")


def views_prompt(question: str, grids: dict[str, list[str]]) -> str:
    body = "\n".join(f"{v}:\n" + "\n".join(grids[v]) for v in VIEWS if v in grids)
    return (f"{question}\n\nHere are the three views, already transcribed as grids ('#' = filled, "
            f"'.' = empty, rows top to bottom):\n\n{body}\n\n"
            f"Using ONLY this information, compute the total number of cubes." + FORMAT)


def ask_and_check(be, question: str, grids: dict, gold: str) -> str | None:
    resp = be.ask(views_prompt(question, grids), None, use_cache=True)
    m = _ANS.search(resp.text or "")
    pred = m.group(1) if m else None
    return pred


def main():
    items = {i.id: i for i in read_dataset("data/pilot") if i.family == "count"}
    grades = grade_run("data/pilot", "runs/count_decompose.jsonl")
    targets = [g for g in grades if g["failure_class"].startswith("perception:")]
    print(f"{len(targets)} perception-failure records\n")

    backends = {}
    results = []
    for g in targets:
        model_spec = g["model"]
        backends.setdefault(model_spec, make_backend(model_spec))
        be = backends[model_spec]
        it = items[g["item"]]
        true = true_grids(it)
        own = g["model_grids"]  # the model's own (right-or-wrong) transcription, all 3 views
        wrong_views = g["failure_class"].split(":")[1].split("+")

        full_pred = ask_and_check(be, it.question, true, it.answer)
        full_fixed = full_pred == it.answer
        print(f"{it.id} [{model_spec}] full-fix: pred={full_pred} gold={it.answer} "
              f"-> {'FIXED' if full_fixed else 'still wrong'}")

        marginal = {}
        if len(wrong_views) > 1:
            for v in wrong_views:
                mix = dict(own)
                mix[v] = true[v]  # correct exactly this one view; leave the model's own take on the rest
                pred = ask_and_check(be, it.question, mix, it.answer)
                fixed = pred == it.answer
                marginal[v] = {"pred": pred, "fixed": fixed}
                print(f"    marginal fix of {v} alone: pred={pred} -> {'FIXED' if fixed else 'still wrong'}")

        results.append({"item": it.id, "model": model_spec, "wrong_views": wrong_views, "gold": it.answer,
                         "full_fix_pred": full_pred, "full_fixed": full_fixed, "marginal": marginal})

    Path("runs/count_patch.jsonl").write_text("\n".join(json.dumps(r) for r in results) + "\n")

    by_model = {}
    for r in results:
        by_model.setdefault(r["model"], []).append(r["full_fixed"])
    print("\n--- full-fix summary (all wrong views corrected) ---")
    for m, fixes in by_model.items():
        print(f"{m}: {sum(fixes)}/{len(fixes)} fixed")

    view_hits = {}
    for r in results:
        for v, m in r["marginal"].items():
            view_hits.setdefault(v, []).append(m["fixed"])
    print("\n--- marginal fix summary (single view corrected, others left as the model originally saw them) ---")
    for v, hits in sorted(view_hits.items()):
        print(f"{v}: fixing it alone recovered the answer in {sum(hits)}/{len(hits)} cases")


if __name__ == "__main__":
    main()
