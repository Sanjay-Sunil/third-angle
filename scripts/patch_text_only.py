"""Regenerate boltcircle/scale items from their stored seeds to pick up the new `text_only` field
(added to the generator after data/v4 was frozen), verifying byte-identical images along the way,
then write a standalone dataset (data/v4_chains) that reuses data/v4's images but carries the
populated text_only -- so run.py's mode="text"/"decompose" can use it without touching the frozen
data/v4/items.jsonl at all.

    python scripts/patch_text_only.py
"""
from __future__ import annotations

import shutil
from pathlib import Path

from thirdangle.families import boltcircle, scale
from thirdangle.items import Item, read_dataset, write_dataset

SRC = Path("data/v4")
OUT = Path("data/v4_chains")
MAKE = {"boltcircle": boltcircle.make, "scale": scale.make}


def main():
    items = [i for i in read_dataset(SRC) if i.family in MAKE]
    (OUT / "images").mkdir(parents=True, exist_ok=True)
    patched = []
    mismatches = []
    for it in items:
        idx = int(it.id.rsplit("-", 1)[1])
        fresh = MAKE[it.family](it.seed, it.level, OUT, idx)
        if fresh.image_sha256 != it.image_sha256:
            mismatches.append(it.id)
            continue
        (OUT / fresh.image).unlink(missing_ok=True)  # don't keep the freshly rendered copy; reuse the frozen one
        new_item = Item(**{**it.__dict__, "text_only": fresh.text_only})
        shutil.copy(SRC / it.image, OUT / it.image)
        patched.append(new_item)
    if mismatches:
        print(f"WARNING: {len(mismatches)} items did not reproduce byte-identically: {mismatches[:5]}")
    write_dataset(patched, OUT)
    print(f"wrote {len(patched)} items to {OUT} (reused frozen images, new text_only only)")


if __name__ == "__main__":
    main()
