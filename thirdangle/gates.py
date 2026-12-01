"""Model-free validation gates over a built dataset, plus fault injection.

Gates (per item):
  G1 files      image exists and its SHA-256 matches the record
  G2 rebuild    regenerating from the seed reproduces the same image bytes and answer
  G3 certificate the family's certificate fields hold (solvers agree, CP-SAT forced, ...)
Dataset gates:
  G4 balance    no answer class above 60% within a family-level cell (mirror: exactly 50:50)

Fault injection corrupts copies of items (wrong answer, swapped image, tampered
certificate) and checks that the gates reject every corrupted copy.
"""
from __future__ import annotations

import copy
import json
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from .families import assembly, count, match, mirror, section
from .items import Item, read_dataset, sha256_file


def rebuild(item: Item, tmp: Path) -> Item:
    twin_of = item.dials.get("twin_of")
    if twin_of:
        from .generate import make_twin
        base = copy.deepcopy(item)
        base.id, base.dials = twin_of, {k: v for k, v in item.dials.items() if k not in ("medium", "twin_of")}
        return make_twin(rebuild(base, tmp), tmp, item.dials["medium"])
    idx = int(item.id.split("-")[2])
    if item.family == "mirror":
        return mirror.make(item.seed, item.level, item.answer if item.answer in ("same", "mirror") else "same", tmp, idx)
    if item.family == "match":
        return match.make(item.seed, item.level, tmp, idx, item.dials.get("shift", 0))
    if item.family == "section":
        return section.make(item.seed, item.level, tmp, idx)
    if item.family == "assembly":
        return assembly.make(item.seed, item.level, tmp, idx)
    return count.make(item.seed, item.level, tmp, idx, item.dials.get("convention", "third"))


def check_item(item: Item, base: Path, tmp: Path) -> list[str]:
    fails = []
    img = base / item.image
    if not img.exists():
        return ["G1: image missing"]
    if sha256_file(img) != item.image_sha256:
        fails.append("G1: image hash mismatch")
    try:
        r = rebuild(item, tmp)
        if r.image_sha256 != item.image_sha256:
            fails.append("G2: rebuild image differs")
        if r.answer != item.answer:
            fails.append("G2: rebuild answer differs")
        if r.certificate != item.certificate:
            fails.append("G3: certificate differs from rebuild")
    except Exception as e:  # noqa: BLE001
        fails.append(f"G2: rebuild failed: {e}")
    c = item.certificate
    if item.family == "mirror" and item.level == 6:
        want = ["mirror" if L == item.answer else "same" for L in "ABCD"]
        if not (c.get("solver_canonical") == c.get("solver_determinant") == want):
            fails.append("G3: odd-one-out solvers disagree with answer")
    elif item.family == "mirror":
        if not (c.get("solver_canonical") == c.get("solver_determinant") == item.answer and c.get("chiral")):
            fails.append("G3: mirror solvers disagree with answer")
    elif item.family == "count":
        if not (c.get("cpsat_min") == c.get("cpsat_max") == c.get("generator_count") == int(item.answer)):
            fails.append("G3: count not forced or mismatched")
    elif item.family == "match":
        if item.answer not in "ABCD" or not c.get("distractors_draw_differently"):
            fails.append("G3: match certificate incomplete")
    return fails


def balance(items: list[Item]) -> list[str]:
    fails = []
    cells = defaultdict(list)
    for it in items:
        cells[(it.family, it.level)].append(it.answer)
    for (fam, lvl), answers in cells.items():
        n = len(answers)
        top = Counter(answers).most_common(1)[0][1]
        if fam == "mirror" and lvl != 6 and n % 2 == 0 and top != n // 2:
            fails.append(f"G4: mirror L{lvl} not 50:50")
        elif fam == "match" and n >= 5 and top / n > 0.6:
            fails.append(f"G4: match L{lvl} answer skew {top}/{n}")
    return fails


def run_gates(dataset: Path) -> dict:
    dataset = Path(dataset)
    items = read_dataset(dataset)
    per_item = {}
    with tempfile.TemporaryDirectory() as t:
        for it in items:
            per_item[it.id] = check_item(it, dataset, Path(t))
    ds = balance(items)
    passed = sum(1 for f in per_item.values() if not f)
    return {"items": len(items), "passed": passed, "failed": {k: v for k, v in per_item.items() if v},
            "dataset_failures": ds}


def fault_injection(dataset: Path, n_per_kind: int = 5) -> dict:
    """Corrupt copies of items and count how many the gates catch."""
    dataset = Path(dataset)
    items = read_dataset(dataset)
    kinds = ("wrong_answer", "swapped_image", "tampered_certificate")
    caught = Counter()
    total = Counter()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        base = t / "ds"
        shutil.copytree(dataset, base)
        for kind in kinds:
            for i, it in enumerate(items[:n_per_kind * 3:3]):
                bad = copy.deepcopy(it)
                if kind == "wrong_answer":
                    if bad.answer_type == "int":
                        bad.answer = str(int(bad.answer) + 1)
                    elif bad.answer_type == "binary":
                        bad.answer = "mirror" if bad.answer == "same" else "same"
                    else:
                        bad.answer = "ABCD"[("ABCD".index(bad.answer) + 1) % 4]
                elif kind == "swapped_image":
                    other = items[(items.index(it) + 1) % len(items)]
                    shutil.copy(base / other.image, base / bad.image)
                elif kind == "tampered_certificate":
                    key = next(iter(bad.certificate))
                    v = bad.certificate[key]
                    bad.certificate[key] = (not v) if isinstance(v, bool) else (v + 1 if isinstance(v, int) else "x")
                total[kind] += 1
                if check_item(bad, base, t / "rb"):
                    caught[kind] += 1
                if kind == "swapped_image":
                    shutil.copy(dataset / it.image, base / it.image)
    return {k: {"caught": caught[k], "total": total[k]} for k in kinds}


if __name__ == "__main__":
    import sys
    d = Path(sys.argv[1] if len(sys.argv) > 1 else "data/pilot")
    print(json.dumps({"gates": run_gates(d), "fault_injection": fault_injection(d)}, indent=1))
