"""Breaking-point search: raise one difficulty dial until a model's accuracy falls to a target.

The benchmark adapts to the model instead of going stale: each step generates fresh certified
items at the next dial value, evaluates the model (tool-free, cached), and stops at the first
value where accuracy is at or below the target. Every item passes the same gates as the
fixed sets (the dial override is recorded, so the gates rebuild it byte for byte).
"""
from __future__ import annotations

import json
from pathlib import Path

from .eval.run import run
from .eval.score import load, wilson
from .generate import SIMPLE
from .items import write_dataset

# one dial per family: value -> generator override
DIALS = {
    "routing": {"name": "pipes", "values": [2, 4, 6, 8, 10, 12, 14, 16],
                "override": lambda v: (v, max(2, v // 2 + 2), max(5, 16 - v))},
    # beam path length on a 6x6 bench: exactly v mirror hits (the generator's hit range is [v, v])
    "laser": {"name": "mirror_hits", "values": [2, 4, 6, 8, 10, 12], "override": lambda v: (6, v, v)},
    # number of posts on the floor, depths a tight 1.12x apart
    "depth": {"name": "posts", "values": [3, 4, 5, 6, 7, 8], "override": lambda v: (v, 1.12)},
    # number of different shapes among five times as many outlines
    "uniqueshape": {"name": "classes", "values": [3, 4, 5, 6, 7, 8], "override": lambda v: (v, 5 * v)},
}


def search(family: str, model: str, out_dir: Path, n: int = 6, target: float = 0.5, seed: int = 4242,
           log=print) -> dict:
    spec = DIALS[family]
    out_dir = Path(out_dir)
    runs = out_dir / "runs.jsonl"
    steps = []
    for step, v in enumerate(spec["values"], start=1):
        ds = out_dir / f"{spec['name']}_{v}"
        make = SIMPLE[family].make
        items = [make(seed + 1000 * v + i, min(step, 4), ds, i, dial=spec["override"](v)) for i in range(n)]
        write_dataset(items, ds)
        run(ds, [model], ["image"], runs, workers=3)
        ids = {i.id for i in items}
        recs = [r for r in load(runs) if r["item"] in ids and r["model"] == model and not r.get("error")]
        k = sum(r["correct"] for r in recs)
        lo, hi = wilson(k, len(recs))
        steps.append({"value": v, "n": len(recs), "acc": k / len(recs) if recs else None, "ci": [lo, hi]})
        log(f"[breakpoint] {family} {spec['name']}={v}: {k}/{len(recs)}")
        if recs and k / len(recs) <= target:
            break
    result = {"family": family, "dial": spec["name"], "model": model, "target": target, "steps": steps,
              "breaking_point": steps[-1]["value"] if steps and steps[-1]["acc"] is not None
              and steps[-1]["acc"] <= target else None}
    (out_dir / "breakpoint.json").write_text(json.dumps(result, indent=1))
    return result
