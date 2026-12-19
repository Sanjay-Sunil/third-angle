"""Model-free validation gates over a built dataset, plus fault injection.

Gates (per item):
  G1 files      image exists and its SHA-256 matches the record
  G2 rebuild    regenerating from the seed reproduces the same image bytes and answer
  G3 certificate the family's certificate fields hold (solvers agree, CP-SAT forced, ...)
Dataset gates:
  G4 balance    no answer class above 60% within a family-level cell (mirror: exactly 50:50)
  G5 diversity  no identical images; per family, the most similar pair's ink difference is reported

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

import numpy as np

from .families import count, match, mirror
from .generate import SIMPLE
from .items import Item, read_dataset, sha256_file


def rebuild(item: Item, tmp: Path, scene_out: dict | None = None) -> Item:
    twin_of = item.dials.get("twin_of")
    if twin_of:
        from .generate import make_twin
        base = copy.deepcopy(item)
        base.id, base.dials = twin_of, {k: v for k, v in item.dials.items() if k not in ("medium", "twin_of")}
        return make_twin(rebuild(base, tmp, scene_out), tmp, item.dials["medium"])
    idx = int(item.id.split("-")[2])
    if item.family == "mirror":
        return mirror.make(item.seed, item.level, item.answer if item.answer in ("same", "mirror") else "same", tmp, idx,
                           scene_out=scene_out)
    if item.family == "match":
        return match.make(item.seed, item.level, tmp, idx, item.dials.get("shift", 0), scene_out=scene_out)
    if item.dials.get("override"):
        return SIMPLE[item.family].make(item.seed, item.level, tmp, idx, dial=item.dials["override"])
    if item.family in ("section", "assembly"):
        return SIMPLE[item.family].make(item.seed, item.level, tmp, idx, scene_out=scene_out)
    if item.family in SIMPLE:
        return SIMPLE[item.family].make(item.seed, item.level, tmp, idx)
    return count.make(item.seed, item.level, tmp, idx, item.dials.get("convention", "third"), scene_out=scene_out)


DRIFT = 0.03  # max share of ink pixels allowed to differ when only the renderer version differs


def _grow(m: np.ndarray, r: int = 1) -> np.ndarray:
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def render_drift(a: Path, b: Path) -> float:
    """Share of ink pixels in either image with no ink within 1 px in the other (tolerates anti-aliasing
    and font-hinting shifts between renderer builds, not moved or missing lines)."""
    ma, mb = _ink(a, 512), _ink(b, 512)
    union = (ma | mb).sum()
    stray = (ma & ~_grow(mb)).sum() + (mb & ~_grow(ma)).sum()
    return float(stray / union) if union else 0.0


def check_item(item: Item, base: Path, tmp: Path, notes: list | None = None) -> list[str]:
    """Gate failures for one item. A rebuild whose bytes differ only by renderer drift (another cairo or
    font build: answer and certificate identical, under DRIFT of ink pixels changed) is a note, not a failure."""
    fails = []
    img = base / item.image
    if not img.exists():
        return ["G1: image missing"]
    if sha256_file(img) != item.image_sha256:
        fails.append("G1: image hash mismatch")
    try:
        r = rebuild(item, tmp)
        if r.image_sha256 != item.image_sha256:
            d = render_drift(img, tmp / r.image)
            if d <= DRIFT and r.answer == item.answer and certificate_matches(item.certificate, r.certificate):
                if notes is not None:
                    notes.append((item.id, round(d, 4)))
            else:
                fails.append(f"G2: rebuild image differs (ink drift {d:.3f})")
        if r.answer != item.answer:
            fails.append("G2: rebuild answer differs")
        if not certificate_matches(item.certificate, r.certificate):
            fails.append("G3: certificate differs from rebuild")
    except Exception as e:  # noqa: BLE001
        fails.append(f"G2: rebuild failed: {e}")
    try:
        fails += _certificate_fails(item)
    except (TypeError, ValueError, KeyError, AttributeError):  # a tampered or malformed certificate is a rejection
        fails.append("G3: certificate malformed")
    fails += _stray_fails(item, img)
    return fails


# Certificate fields added to a family's generator after data/v3-v4 were frozen. A frozen item may
# lack them; every other field must be present and equal, and no field may be invented.
LATE_CERT_FIELDS = frozenset({"quadrant_counts", "measured_ratio"})


def certificate_matches(stored: dict, rebuilt: dict) -> bool:
    """Stored certificate equals the rebuilt one, except it may omit fields in LATE_CERT_FIELDS."""
    if set(stored) - set(rebuilt):
        return False
    if set(rebuilt) - set(stored) - LATE_CERT_FIELDS:
        return False
    return all(stored[k] == rebuilt[k] for k in stored)


STRAY_INK_MAX = 20  # ink pixels outside every declared part (anti-aliasing leaves a few at most)


def _stray_fails(item: Item, img: Path) -> list[str]:
    """G3b: a bolt-circle picture must have no ink outside its declared parts (see thirdangle.pixelcheck).
    Skipped for pictures that are not 960 px (older sets), unreadable pictures (G1/G2 already reject
    those) and degraded twins, whose noise is added on purpose."""
    if item.family != "boltcircle" or item.dials.get("twin_of"):
        return []
    from . import pixelcheck
    try:
        stray = pixelcheck.stray_ink(item.level, img)
    except (ValueError, OSError):
        return []
    return [f"G3b: {stray} stray ink pixels outside every declared part"] if stray > STRAY_INK_MAX else []


def _certificate_fails(item: Item) -> list[str]:
    """G3: the family's own certificate fields must hold."""
    fails: list[str] = []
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
    elif item.family == "boltcircle":
        if not (c.get("generator_count") == c.get("pixel_recount") == int(item.answer)):
            fails.append("G3: pixel recount disagrees with count")
    elif item.family == "routing":
        if not (c.get("geometry_unambiguous") and c.get("walk_outlet") == item.answer):
            fails.append("G3: routing walk disagrees or geometry ambiguous")
    elif item.family == "spot":
        if c.get("differing_views") != [item.answer]:
            fails.append("G3: spot differing views do not match answer")
    elif item.family == "scale":
        gap = item.dials.get("gap", 0)
        if not (c.get("generator_mm") == c.get("remeasured_mm") == c.get("option_mm")
                and c.get("min_distractor_gap", 0) >= gap * 0.85 and item.answer in item.options):
            fails.append("G3: scale remeasure or distractor gap fails")
    elif item.family == "impossible":
        imp = bool(c.get("occlusion_cycle")) and not c.get("depth_order_exists")
        pos = not c.get("occlusion_cycle") and c.get("depth_order_exists")
        if not ((item.answer == "impossible" and imp) or (item.answer == "possible" and pos)):
            fails.append("G3: impossible-figure certificate disagrees with answer")
    elif item.family == "match":
        if item.answer not in "ABCD" or not c.get("distractors_draw_differently"):
            fails.append("G3: match certificate incomplete")
    elif item.family == "depth":
        if not (c.get("generator_answer") == c.get("pixel_answer") == item.answer and c.get("size_cue_conflicts")
                and c.get("pixel_order_matches") and c.get("pixel_depth_error_max", 1) <= 0.03
                and c.get("min_depth_ratio", 0) >= item.dials.get("min_ratio", 9) * 0.999 and item.answer in item.options):
            fails.append("G3: depth floor reading disagrees, or the size cue does not conflict")
    elif item.family == "shadow":
        if not (c.get("generator_answer") == c.get("pixel_answer_raymarch") == c.get("pixel_answer_hull") == item.answer
                and c.get("ground_solver_mismatch", 1) < 0.01 and c.get("correct_iou", 0) >= 0.85
                and c.get("best_distractor_iou", 1) <= 0.80 and c.get("min_visible_diff_px", 0) >= 250
                and item.answer in item.options):
            fails.append("G3: shadow solvers or pixel readers disagree, or a distractor is too close")
    elif item.family == "laser":
        if not (item.answer == c.get("grid_exit") == c.get("geometric_exit") == c.get("pixel_exit")
                and c.get("mirror_hits") == c.get("geometric_hits") and item.answer != c.get("straight_across_port")
                and c.get("decoys_off_path") and item.answer in item.options):
            fails.append("G3: laser trace solvers disagree, or the beam goes straight across")
    elif item.family == "rowshift":
        want = ",".join(sorted(c.get("valid_set", [])))
        if not (want == ",".join(sorted(c.get("valid_set_pixels", []))) == item.answer and c.get("valid_set")
                and c.get("distractors_invalid_both_solvers") and c.get("all_options_distinct")
                and c.get("min_changed_rows", 0) >= 1):
            fails.append("G3: row-shift solvers or pixel reader disagree with the answer")
    elif item.family == "uniqueshape":
        if not (c.get("generator_classes") == c.get("pixel_classes") == int(item.answer)
                and c.get("shapes_drawn") == c.get("shapes_found") and c.get("no_mirror_pairs")
                and c.get("max_within_class_gap", 1) <= 0.08
                and c.get("min_between_class_gap", 0) >= item.dials.get("min_gap", 9) * 0.999):
            fails.append("G3: unique-shape recount disagrees, or two shapes are too alike")
    return fails


def corrupt_answer(item: Item) -> str:
    """An answer that is certainly wrong for this item (fault injection and the web studio's fault demo)."""
    if item.answer_type == "int":
        return str(int(item.answer) + 1)
    if item.answer_type == "multi":
        have = item.answer.split(",")
        pool = list(item.options)
        if len(have) < len(pool):  # add the first option that is missing
            extra = next(o for o in pool if o not in have)
            return ",".join(sorted(have + [extra]))
        return ",".join(sorted(have[1:]))  # every option was right: drop one
    if item.options and item.answer in item.options:
        return item.options[(item.options.index(item.answer) + 1) % len(item.options)]
    return "ABCD"[("ABCD".index(item.answer) + 1) % 4]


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
        elif fam in ("match", "depth", "shadow", "laser") and n >= 5 and top / n > 0.6:
            fails.append(f"G4: {fam} L{lvl} answer skew {top}/{n}")
    return fails


def _ink(path: Path, size: int = 256) -> np.ndarray:
    """Ink mask of the image fitted into a size x size box (aspect kept, centred)."""
    from PIL import Image
    im = Image.open(path).convert("L")
    im.thumbnail((size, size), Image.BILINEAR)
    box = Image.new("L", (size, size), 255)
    box.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
    return np.asarray(box) < 160


def diversity(items: list[Item], base: Path, near: float = 0.10) -> dict:
    """G5: no two distinct items (twins excluded) share an image; within each family, report how different
    the most similar pair is (share of ink pixels that differ) and flag near-duplicates below `near`."""
    originals = [it for it in items if not it.dials.get("twin_of")]
    shas = Counter(it.image_sha256 for it in originals)
    per_family, flagged = {}, []
    for fam in sorted({it.family for it in originals}):
        group = [it for it in originals if it.family == fam]
        masks = [_ink(base / it.image) for it in group]
        worst = 1.0
        for a in range(len(group)):
            for b in range(a + 1, len(group)):
                union = (masks[a] | masks[b]).sum()
                d = float((masks[a] ^ masks[b]).sum() / union) if union else 0.0
                worst = min(worst, d)
                if d < near:
                    flagged.append((group[a].id, group[b].id, round(d, 3)))
        per_family[fam] = round(worst, 3)
    return {"items": len(originals), "identical_images": sum(v - 1 for v in shas.values() if v > 1),
            "min_ink_difference_by_family": per_family, "near_duplicate_pairs": len(flagged),
            "examples": flagged[:5]}


def run_gates(dataset: Path) -> dict:
    dataset = Path(dataset)
    items = read_dataset(dataset)
    per_item, drift = {}, []
    with tempfile.TemporaryDirectory() as t:
        for it in items:
            per_item[it.id] = check_item(it, dataset, Path(t), drift)
    ds = balance(items)
    div = diversity(items, dataset)
    if div["identical_images"]:
        ds.append(f"G5: {div['identical_images']} identical images")
    passed = sum(1 for f in per_item.values() if not f)
    return {"items": len(items), "passed": passed, "byte_identical": passed - len(drift),
            "render_drift_only": len(drift), "max_drift": max((d for _, d in drift), default=0.0),
            "failed": {k: v for k, v in per_item.items() if v},
            "dataset_failures": ds, "diversity": div}


# Each fault kind and the gate(s) that should be the one to reject it.
FAULT_KINDS = {
    "wrong_answer": ("G2", "G3"),          # answer key changed
    "swapped_image": ("G1", "G2"),         # picture of a different item
    "tampered_certificate": ("G3",),       # one proof field changed
    "emptied_certificate": ("G3",),        # proof removed
    "hash_edited": ("G1",),                # stored image hash changed
    "missing_image": ("G1",),              # image file gone
    "blank_image": ("G1",),                # image replaced by a white page
    "truncated_image": ("G1",),            # image file cut short
    "seed_changed": ("G2", "G3"),          # seed no longer rebuilds this item
}


def _inject(kind: str, bad: Item, it: Item, items: list[Item], base: Path) -> None:
    """Corrupt `bad` (a copy of `it`) in place; kinds that touch the picture edit the copy under `base`."""
    if kind == "wrong_answer":
        bad.answer = corrupt_answer(bad)
    elif kind == "swapped_image":
        other = items[(items.index(it) + 1) % len(items)]
        shutil.copy(base / other.image, base / bad.image)
    elif kind == "tampered_certificate":
        key = next(iter(bad.certificate))
        v = bad.certificate[key]
        bad.certificate[key] = (not v) if isinstance(v, bool) else (v + 1 if isinstance(v, int) else "x")
    elif kind == "emptied_certificate":
        bad.certificate = {}
    elif kind == "hash_edited":
        bad.image_sha256 = "0" * 64
    elif kind == "missing_image":
        (base / bad.image).unlink()
    elif kind == "blank_image":
        from PIL import Image
        w, h = Image.open(base / bad.image).size
        Image.new("RGB", (w, h), "white").save(base / bad.image)
    elif kind == "truncated_image":
        data = (base / bad.image).read_bytes()
        (base / bad.image).write_bytes(data[: len(data) // 2])
    elif kind == "seed_changed":
        bad.seed += 1
    else:
        raise ValueError(kind)


def fault_injection(dataset: Path, n_per_kind: int = 5, kinds: tuple | None = None) -> dict:
    """Corrupt copies of items and count how many the gates catch, and how many by the gate meant to.

    Every `kinds` entry (default: all of FAULT_KINDS) is tried on up to n_per_kind items, taken
    every third item so the sample spans the dataset. `caught` = any gate rejected the copy;
    `caught_by_expected_gate` = a gate in FAULT_KINDS[kind] rejected it."""
    dataset = Path(dataset)
    items = read_dataset(dataset)
    kinds = tuple(kinds or FAULT_KINDS)
    caught, right_gate, total = Counter(), Counter(), Counter()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        base = t / "ds"
        shutil.copytree(dataset, base)
        for kind in kinds:
            for it in items[:n_per_kind * 3:3]:
                bad = copy.deepcopy(it)
                _inject(kind, bad, it, items, base)
                total[kind] += 1
                fails = check_item(bad, base, t / "rb")
                if fails:
                    caught[kind] += 1
                    if any(f.split(":")[0] in FAULT_KINDS[kind] for f in fails):
                        right_gate[kind] += 1
                shutil.copy(dataset / it.image, base / it.image)  # restore the picture
    return {k: {"caught": caught[k], "total": total[k], "caught_by_expected_gate": right_gate[k]} for k in kinds}


if __name__ == "__main__":
    import sys
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    strict = "--strict" in sys.argv  # exit 1 if any gate fails or any injected fault gets through (for CI)
    d = Path(args[0] if args else "data/pilot")
    out = {"gates": run_gates(d), "fault_injection": fault_injection(d)}
    print(json.dumps(out, indent=1))
    if strict:
        g = out["gates"]
        missed = [k for k, v in out["fault_injection"].items() if v["caught"] != v["total"]]
        sys.exit(1 if (g["failed"] or g["dataset_failures"] or missed) else 0)
