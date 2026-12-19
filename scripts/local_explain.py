"""Behavioural stages of the failure explanation for the open-weight model, in one process (model loads once).

  1. direct + blank image, all families          -> blank gate (is the picture used?)
  2. text mode on boltcircle/scale (v4_chains)   -> causal fix: does the true intermediate, given as text, fix it?
  3. decompose on boltcircle/scale (v4_chains)   -> chain grading: which step is misread?

    .venv/bin/python scripts/local_explain.py --n 20 --dn 10      # resumes; appends to runs/local_hf/*.jsonl
Reads HF weights via the `hf:` backend (thirdangle/interp/hf_backend.py); GPU must be free of Ollama.
"""
import argparse
import os
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, ".")
from thirdangle.eval.run import run  # noqa: E402
from thirdangle.items import read_dataset  # noqa: E402

MODEL = "hf:Qwen/Qwen3.5-4B"
OUT = Path("runs/local_hf")


def spread(items, n):
    by = defaultdict(list)
    for it in items:
        by[it.family].append(it)
    keep = set()
    for fam, xs in by.items():
        keep.update(i.id for i in random.Random(0).sample(xs, min(n, len(xs))))
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--dn", type=int, default=10)
    ap.add_argument("--skip-direct", action="store_true")
    ap.add_argument("--skip-decompose", action="store_true")
    ap.add_argument("--model", default="Qwen/Qwen3.5-4B", help="HF model id, run as hf:<id>")
    ap.add_argument("--out", default=None, help="output folder (default runs/local_hf for the 4B, else runs/local_hf_<name>)")
    ap.add_argument("--direct-only", action="store_true", help="only the matched direct + blank_direct stage (model comparison)")
    a = ap.parse_args()
    global MODEL, OUT
    MODEL = f"hf:{a.model}"
    OUT = Path(a.out) if a.out else (OUT if a.model == "Qwen/Qwen3.5-4B" else Path("runs/local_hf_" + a.model.split("/")[-1]))
    OUT.mkdir(parents=True, exist_ok=True)
    v4 = read_dataset(Path("data/v4"))
    keep = spread(v4, a.n)
    os.environ["HF_MAX_NEW"] = "48"
    if "--skip-direct" not in sys.argv:
        run(Path("data/v4"), [MODEL], ["direct", "blank_direct"], OUT / "direct_blank.jsonl", workers=1,
            filter_fn=lambda i: i.id in keep)
    if a.direct_only:
        return
    ch = read_dataset(Path("data/v4_chains"))
    keepc = spread(ch, a.n)
    os.environ["HF_MAX_NEW"] = "700"  # text/decompose modes ask it to think first
    run(Path("data/v4_chains"), [MODEL], ["text"], OUT / "text.jsonl", workers=1, filter_fn=lambda i: i.id in keepc)
    if "--skip-decompose" in sys.argv:
        return
    keepd = spread(ch, a.dn)
    run(Path("data/v4_chains"), [MODEL], ["decompose"], OUT / "decompose.jsonl", workers=1,
        filter_fn=lambda i: i.id in keepd)


if __name__ == "__main__":
    main()
