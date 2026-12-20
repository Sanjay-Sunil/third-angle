"""Test 1: does a higher image resolution fix the count? Same 20 bolt-circle (and scale) items, direct mode,
only the image-token budget changes (HF_MAX_IMAGE_TOKENS; 700 = current default, ~740 px of a 960 px drawing).

    HF_MAX_IMAGE_TOKENS=1200 .venv/bin/python scripts/resolution_check.py --tag 1200
Writes runs/local_hf_res/direct_<tag>.jsonl.
"""
import argparse, os, sys
from collections import defaultdict
from pathlib import Path
import random

sys.path.insert(0, ".")
from thirdangle.eval.run import run  # noqa: E402
from thirdangle.items import read_dataset  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--n", type=int, default=20)
ap.add_argument("--families", default="boltcircle,scale")
a = ap.parse_args()
os.environ["HF_MAX_NEW"] = "48"
items = [i for i in read_dataset(Path("data/v4")) if i.family in a.families.split(",")]
by = defaultdict(list)
for i in items:
    by[i.family].append(i)
keep = set()
for f, xs in by.items():  # same seeded sample as scripts/local_explain.py
    keep.update(i.id for i in random.Random(0).sample(xs, min(a.n, len(xs))))
out = Path("runs/local_hf_res"); out.mkdir(exist_ok=True, parents=True)
run(Path("data/v4"), ["hf:Qwen/Qwen3.5-4B"], ["direct"], out / f"direct_{a.tag}.jsonl", workers=1, filter_fn=lambda i: i.id in keep)
