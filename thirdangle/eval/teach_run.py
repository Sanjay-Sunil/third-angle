"""Run a "coached" eval: the model sees teach.py's worked examples before each certified item.

Only the prompting differs from eval.run.run() -- scoring, parsing and the output record shape
are identical, and mode is recorded as "teach" so runs/*.jsonl stays one format. The test items
are read unmodified from an existing certified dataset (e.g. data/v4); only the worked examples
come from a separate, disjoint set built by thirdangle.teach.
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from ..items import read_dataset
from ..teach import TeachExample, build_set
from .backends import make_backend
from .run import FORMAT, parse


def run_teach(dataset: Path, models: list[str], out: Path, examples: list[TeachExample] | None = None,
              workers: int = 3, filter_fn=None, repeats: int = 1) -> Path:
    dataset = Path(dataset)
    items = read_dataset(dataset)
    if filter_fn:
        items = [i for i in items if filter_fn(i)]
    base = dataset if dataset.is_dir() else dataset.parent
    examples = examples if examples is not None else build_set(Path(out).parent / "teach_examples")
    extra = tuple((e.image, e.solution) for e in examples)

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    jobs = [(make_backend(spec), it, r) for spec in models for it in items for r in range(repeats)]

    def do(job):
        be, it, r = job
        prompt = it.question + FORMAT
        if r:
            prompt += f"\n(attempt {r + 1})"
        resp = be.ask(prompt, base / it.image, extra_images=extra)
        ans, conf = parse(resp.text, it)
        return {"item": it.id, "family": it.family, "level": it.level, "model": be.label, "mode": "teach",
                "repeat": r, "gold": it.answer, "pred": ans, "confidence": conf,
                "correct": ans is not None and ans == it.answer, "cost_usd": resp.cost_usd,
                "seconds": resp.seconds, "cached": resp.cached, "error": resp.error,
                "response": resp.text[-1500:]}

    done = 0
    with out.open("a") as f, ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(do, j) for j in jobs]
        for fut in as_completed(futs):
            rec = fut.result()
            f.write(json.dumps(rec) + "\n")
            f.flush()
            done += 1
            if done % 10 == 0 or done == len(jobs):
                print(f"[teach] {done}/{len(jobs)}", flush=True)
    return out
