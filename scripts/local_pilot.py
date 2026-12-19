"""Pilot: a small per-family sample of v4 through local Ollama models, image vs blank, to rank which
open-weight model is worth the layer-level inspection (partial accuracy + image-sensitive, not floor)."""
import sys, collections
from pathlib import Path
sys.path.insert(0, ".")
from thirdangle.eval.run import run
from thirdangle.items import read_dataset

model, per_fam, modes, out = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(","), sys.argv[4]
items = read_dataset(Path("data/v4"))
seen = collections.Counter(); keep = set()
for it in items:
    if seen[it.family] < per_fam:
        seen[it.family] += 1; keep.add(it.id)
run(Path("data/v4"), [f"ollama:{model}"], modes, Path(out), workers=1, filter_fn=lambda i: i.id in keep)
