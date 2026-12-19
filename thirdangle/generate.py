"""Build a dataset: N items per family x level, deterministic from one master seed."""
from __future__ import annotations

import time
from pathlib import Path

import copy
import shutil

from . import degrade
from .families import (assembly, boltcircle, count, depth, impossible, laser, match, mirror, routing, rowshift, scale,
                       section, shadow, spot, uniqueshape)
from .items import Item, sha256_file, write_dataset

# The first ten are frozen (data/v2-v4 seeds depend on their positions): new families are only ever appended.
NEW_FAMILIES = ("depth", "shadow", "laser", "rowshift", "uniqueshape")
FAMILIES = ("mirror", "match", "count", "section", "assembly", "boltcircle", "routing", "spot", "scale",
            "impossible") + NEW_FAMILIES
SIMPLE = {"section": section, "assembly": assembly, "boltcircle": boltcircle, "routing": routing, "spot": spot,
          "scale": scale, "impossible": impossible, "depth": depth, "shadow": shadow, "laser": laser,
          "rowshift": rowshift, "uniqueshape": uniqueshape}


def item_seed(master: int, family: str, level: int, idx: int) -> int:
    return (master * 1_000_003 + FAMILIES.index(family) * 10_007 + level * 101 + idx) % (2**31)


def make_twin(item: Item, out_dir: Path, medium: str) -> Item:
    """Same task, same answer, image re-shot through a medium (photocopy / phone photo)."""
    twin = copy.deepcopy(item)
    twin.id = f"{item.id}-{medium}"
    twin.image = f"images/{twin.id}.png"
    shutil.copy(Path(out_dir) / item.image, Path(out_dir) / twin.image)
    degrade.apply(Path(out_dir) / twin.image, medium, item.seed)
    twin.dials = {**item.dials, "medium": medium, "twin_of": item.id}
    twin.image_sha256 = sha256_file(Path(out_dir) / twin.image)
    return twin


def build(out_dir: Path, master_seed: int = 7, per_level: dict | None = None, levels=(1, 2, 3, 4),
          families=FAMILIES, log=print, photo_twins: int = 0, medium: str = "photo",
          first_angle_mix: bool = False, circular: bool = False,
          twin_families=("match", "count")) -> list[Item]:
    out_dir = Path(out_dir)
    per_level = per_level or {f: 10 for f in families}
    families = [f for f in families if f in per_level]
    items: list[Item] = []
    t0 = time.time()
    seen: set[str] = set()
    for fam in families:
        for lvl in levels:
            for i in range(per_level[fam]):
                s = item_seed(master_seed, fam, lvl, i)
                if fam == "mirror":
                    it = mirror.make(s, lvl, "same" if i % 2 == 0 else "mirror", out_dir, i)
                elif fam == "match":
                    it = match.make(s, lvl, out_dir, i)
                    if circular:
                        items.extend(match.make(s, lvl, out_dir, i, k) for k in (1, 2, 3))
                else:
                    conv = "first" if (first_angle_mix and i % 2 == 1) else "third"
                    for retry in range(20):  # reseed on an exact duplicate image (G5); the seed is recorded
                        s2 = s + retry * 1_000_033
                        it = SIMPLE[fam].make(s2, lvl, out_dir, i) if fam in SIMPLE else count.make(s2, lvl, out_dir, i, conv)
                        if it.image_sha256 not in seen:
                            break
                seen.add(it.image_sha256)
                items.append(it)
                if i < photo_twins and fam in twin_families:
                    items.append(make_twin(it, out_dir, medium))
            log(f"[generate] {fam} L{lvl}: {per_level[fam]} items ({time.time() - t0:.1f}s)")
    write_dataset(items, out_dir)
    return items
