"""Bolt-circle level-1 drawings for the layer probe (test 2). Seeds 5001 (probe-train) and 5002 (probe-val) are the
fine-tune TRAIN/VAL seeds, so no test item is ever used to fit the probe. Images stay out of git (data/probe/).

    python scripts/build_probe_data.py --train 300 --val 100
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, ".")
from thirdangle.generate import build

ap = argparse.ArgumentParser(); ap.add_argument("--train", type=int, default=300); ap.add_argument("--val", type=int, default=100)
a = ap.parse_args()
for name, seed, n in (("train", 5001, a.train), ("val", 5002, a.val)):
    out = Path("data/probe") / name
    items = build(out, seed, {"boltcircle": n}, (1,), families=("boltcircle",), log=lambda *_: None)
    rows = [{"id": i.id, "image": str(i.image), "gold": int(i.answer), "question": i.question} for i in items]
    (Path("data/probe") / f"{name}.json").write_text(json.dumps(rows))
    print(name, len(rows), "items; counts", min(r["gold"] for r in rows), "-", max(r["gold"] for r in rows))
