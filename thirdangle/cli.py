"""Command line: thirdangle generate | eval | report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser(prog="thirdangle")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="build a certified dataset")
    g.add_argument("--out", default="data/pilot")
    g.add_argument("--seed", type=int, default=7)
    g.add_argument("--per-level", type=int, default=4)
    g.add_argument("--families", default="mirror,match,count")
    g.add_argument("--levels", default="1,2,3,4")
    g.add_argument("--first-angle-mix", action="store_true", help="odd count items use first-angle projection")
    g.add_argument("--circular", action="store_true", help="add 3 option-rotated copies of each match item")
    g.add_argument("--photo-twins", type=int, default=0, help="photo twins per family-level (match, count)")

    e = sub.add_parser("eval", help="run models over a dataset")
    e.add_argument("--data", default="data/pilot")
    e.add_argument("--models", default="claude:haiku,claude:sonnet,claude:opus")
    e.add_argument("--modes", default="image")
    e.add_argument("--out", default="runs/pilot.jsonl")
    e.add_argument("--workers", type=int, default=3)
    e.add_argument("--families", default="")
    e.add_argument("--repeats", type=int, default=1)
    e.add_argument("--levels", default="")

    r = sub.add_parser("report", help="summarise a run file")
    r.add_argument("--runs", default="runs/pilot.jsonl")
    r.add_argument("--by", default="model,mode,family,level")
    r.add_argument("--json", action="store_true")

    st = sub.add_parser("study", help="build the human study page")
    st.add_argument("--data", default="data/pilot")
    st.add_argument("--out", default="out/study")
    st.add_argument("--n", type=int, default=0)

    ss = sub.add_parser("study-score", help="score human study exports")
    ss.add_argument("--data", default="data/pilot")
    ss.add_argument("exports", nargs="+")

    h = sub.add_parser("harbor", help="export items as Harbor task directories")
    h.add_argument("--data", default="data/pilot")
    h.add_argument("--out", default="out/harbor")

    t = sub.add_parser("teach", help="run a coached eval (worked examples before each item)")
    t.add_argument("--data", default="data/v4")
    t.add_argument("--family", default="boltcircle")
    t.add_argument("--models", default="agy:gemini-4-hydrogen-medium,codex:gpt-6-luna")
    t.add_argument("--out", default="runs/teach_boltcircle.jsonl")
    t.add_argument("--workers", type=int, default=3)
    t.add_argument("--levels", default="")

    b = sub.add_parser("breakpoint", help="raise a dial until a model's accuracy falls to a target")
    b.add_argument("--family", default="routing")
    b.add_argument("--model", default="codex:gpt-6-luna")
    b.add_argument("--out", default="runs/breakpoint")
    b.add_argument("--n", type=int, default=6)
    b.add_argument("--target", type=float, default=0.5)

    a = ap.parse_args(argv)
    if a.cmd == "generate":
        from .generate import build
        fams = a.families.split(",")
        build(Path(a.out), a.seed, {f: a.per_level for f in fams}, tuple(int(x) for x in a.levels.split(",")), fams,
              photo_twins=a.photo_twins, first_angle_mix=a.first_angle_mix, circular=a.circular)
    elif a.cmd == "eval":
        from .eval.run import run
        fams = set(a.families.split(",")) if a.families else None
        lvls = {int(x) for x in a.levels.split(",")} if a.levels else None
        keep = lambda i: (not fams or i.family in fams) and (not lvls or i.level in lvls)  # noqa: E731
        run(Path(a.data), a.models.split(","), a.modes.split(","), Path(a.out), a.workers, keep, a.repeats)
    elif a.cmd == "study":
        from .study import build_study
        print(build_study(Path(a.data), Path(a.out), a.n or None))
    elif a.cmd == "study-score":
        from .eval.score import table
        from .study import score_study
        print(table(score_study(Path(a.data), [Path(x) for x in a.exports]),
                    ["family", "level", "n", "acc", "ci_lo", "ci_hi", "median_seconds"]))
    elif a.cmd == "teach":
        from .eval.teach_run import run_teach
        lvls = {int(x) for x in a.levels.split(",")} if a.levels else None
        keep = lambda i: i.family == a.family and (not lvls or i.level in lvls)  # noqa: E731
        run_teach(Path(a.data), a.models.split(","), Path(a.out), workers=a.workers, filter_fn=keep)
    elif a.cmd == "breakpoint":
        from .breakpoint import search
        print(json.dumps(search(a.family, a.model, Path(a.out), a.n, a.target), indent=1))
    elif a.cmd == "harbor":
        from .harbor_export import export
        print(f"exported {export(Path(a.data), Path(a.out))} Harbor tasks to {a.out}")
    elif a.cmd == "report":
        from .eval.score import agreement, consistency, load, summarize, table
        recs = load(Path(a.runs))
        keys = tuple(a.by.split(","))
        rows = summarize(recs, keys)
        if a.json:
            print(json.dumps(rows, indent=1))
        else:
            print(table(rows, list(keys) + ["n", "acc", "ci_lo", "ci_hi", "confident_wrong", "ece", "top_answer_share", "unparsed", "errors", "cost_usd"]))
            from .eval.score import circular_accuracy, pia
            ca = circular_accuracy(recs)
            if ca:
                print("\ncircular accuracy (correct under all 4 option orders):", {k: f"{v['acc']:.0%} of {v['n']}" for k, v in ca.items()})
            ch = [r for r in recs if r.get("gold") in ("A", "B", "C", "D")]
            if ch:
                print("PIA (position-bias adjusted):", {m: round(pia([r for r in ch if r["model"] == m]) or 0, 2) for m in {r["model"] for r in ch}})
            ag = agreement(recs)
            if ag:
                print("\nsame answer under rewording:", {k: f"{v['agree']:.0%} of {v['n']}" for k, v in ag.items()})
            c = consistency(recs)
            if c:
                print("\nconsistency across repeats:", {k: round(v, 2) for k, v in c.items()})
            print(f"\ntotal cost: ${sum(x['cost_usd'] or 0 for x in recs):.2f}")


if __name__ == "__main__":
    main()
