"""Build the fine-tune data once, exactly as section 2 of the finetuning/0*.md hand-outs says.

    python scripts/build_ft_data.py            # builds data/ft/{train,val,t2,t4_blank}, runs the leak check
    python scripts/build_ft_data.py --check    # only re-run the leak check on what is already built

TRAIN (seed 5001, 750/level), VAL (5002, 50/level), T2 fresh (5003, 25/level) are bolt circle, levels 1-4.
T1 (bolt circle rows of data/v4_chains) and T3 (scale rows) already exist. T4 is a white copy of every
T1 + T2 item. Each level is built in its own process (items are independent and seeded), then merged.
Images are never committed: data/ft/ is in .gitignore. Commit only the seeds, commands and manifest hashes.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from thirdangle.generate import build
from thirdangle.items import Item, read_dataset, write_dataset

ROOT = Path("data/ft")
SETS = {"train": (5001, 750), "val": (5002, 50), "t2": (5003, 25)}
LEVELS = (1, 2, 3, 4)
LEVEL_COUNTS = {"train": 750, "val": 50, "t2": 25}  # per level; T1 is 10 per level


def _build_level(args) -> list[dict]:
    master, per_level, level, tmp = args
    items = build(Path(tmp), master, {"boltcircle": per_level}, (level,), families=("boltcircle",), log=lambda *_: None)
    return [i.__dict__ for i in items]


def build_set(name: str) -> list[Item]:
    master, per_level = SETS[name]
    out = ROOT / name
    if out.exists():
        shutil.rmtree(out)
    with tempfile.TemporaryDirectory() as t, ProcessPoolExecutor(max_workers=4) as ex:
        jobs = [(master, per_level, lv, str(Path(t) / f"L{lv}")) for lv in LEVELS]
        results = list(ex.map(_build_level, jobs))
        (out / "images").mkdir(parents=True)
        items = []
        for lv, rows in zip(LEVELS, results):
            for row in rows:
                it = Item(**row)
                shutil.copy(Path(t) / f"L{lv}" / it.image, out / it.image)
                items.append(it)
    write_dataset(items, out)
    print(f"{name}: {len(items)} items -> {out}")
    return items


def build_blank(t1: list[Item], t2: list[Item]) -> list[Item]:
    """T4: same ids and questions as T1 and T2, but a plain white 960x960 picture."""
    out = ROOT / "t4_blank"
    if out.exists():
        shutil.rmtree(out)
    (out / "images").mkdir(parents=True)
    rows = []
    white = out / "images" / "_white.png"
    Image.new("RGB", (960, 960), "white").save(white)
    for src, items in (("t1", t1), ("t2", t2)):
        for it in items:
            path = out / "images" / f"{src}-{it.id}.png"
            shutil.copy(white, path)
            row = Item(**{**it.__dict__, "id": f"{src}-{it.id}", "image": f"images/{src}-{it.id}.png",
                          "image_sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
            rows.append(row)
    white.unlink()
    write_dataset(rows, out)
    print(f"t4_blank: {len(rows)} items -> {out}")
    return rows


def t1_items() -> list[Item]:
    return [i for i in read_dataset(Path("data/v4_chains")) if i.family == "boltcircle"]


def leak_check(sets: dict[str, list[Item]]) -> list[str]:
    """Problems found between the training-side sets (train, val) and the test sets (t1, t2, t3)."""
    problems = []
    fit, test = ("train", "val"), ("t1", "t2", "t3")
    for a in fit:
        for b in test:
            seeds = {i.seed for i in sets[a]} & {i.seed for i in sets[b]}
            if seeds:
                problems.append(f"{len(seeds)} seeds shared between {a} and {b}")
            shas = {i.image_sha256 for i in sets[a]} & {i.image_sha256 for i in sets[b]}
            if shas:
                problems.append(f"{len(shas)} identical images shared between {a} and {b}")
    for a in test:
        for b in test:
            if a < b:
                shas = {i.image_sha256 for i in sets[a]} & {i.image_sha256 for i in sets[b]}
                if shas:
                    problems.append(f"{len(shas)} identical images shared between {a} and {b}")
    want = {"train": 750, "val": 50, "t1": 10, "t2": 25, "t3": 10}
    for name, per in want.items():
        for lv in LEVELS:
            n = sum(1 for i in sets[name] if i.level == lv)
            if n != per:
                problems.append(f"{name} level {lv}: {n} items, expected {per}")
    for name in ("train", "val", "t2", "t1", "t3"):
        empty = [i.id for i in sets[name] if not i.text_only]
        if empty:
            problems.append(f"{name}: {len(empty)} items have no text_only ({empty[0]} ...)")
    return problems


def load_all() -> dict[str, list[Item]]:
    chains = read_dataset(Path("data/v4_chains"))
    return {"train": read_dataset(ROOT / "train"), "val": read_dataset(ROOT / "val"), "t2": read_dataset(ROOT / "t2"),
            "t1": [i for i in chains if i.family == "boltcircle"], "t3": [i for i in chains if i.family == "scale"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="only re-run the leak check")
    a = ap.parse_args(argv)
    if not a.check:
        for name in SETS:
            build_set(name)
        sets = load_all()
        build_blank(sets["t1"], sets["t2"])
    sets = load_all()
    problems = leak_check(sets)
    for p in problems:
        print("LEAK CHECK FAILED:", p)
    if not problems:
        print("leak check passed: no shared seeds, no shared images, level counts exact, text_only filled")
        for d in ("train", "val", "t2", "t4_blank"):
            m = ROOT / d / "manifest.sha256"
            print(f"{hashlib.sha256(m.read_bytes()).hexdigest()}  data/ft/{d}/manifest.sha256")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
