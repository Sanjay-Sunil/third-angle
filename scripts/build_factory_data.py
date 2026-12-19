"""Build the static data behind the Factory and Failure-gallery tabs of webstudy/.

family_stats.json  per family: how each model did on the frozen sets (tool-use-checked runs only)
gallery.json       certified v4 items that models got wrong while confident, with every model's answer
gallery/*.png      the images for those items, copied byte-for-byte from data/v4
"""
from __future__ import annotations

import json
import shutil
from collections import defaultdict
from pathlib import Path

from thirdangle.eval.score import load as load_runs
from thirdangle.items import read_dataset

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "webstudy" / "factory_data"
LABEL = {"claude:opus": "Claude Opus 5.5", "agy:gemini-4-hydrogen-medium": "Gemini 4 Hydrogen",
         "codex:gpt-6-luna": "GPT-6 Luna", "claude-api:claude-haiku-4-5-20251001": "Claude Haiku 4.5",
         "claude-api:claude-sonnet-5": "Claude Sonnet 5"}
# Gemini's v2/v3 runs predate the tool-use check (its agent CLI could run Python), so they are left out.
SOURCES = [("runs/v4.jsonl", "v4", None), ("runs/v2.jsonl", "v2", {"agy:gemini-4-hydrogen-medium"}),
           ("runs/v3.jsonl", "v3", {"agy:gemini-4-hydrogen-medium"})]
# The later Haiku/Sonnet explainability study ran over the same v4 items; shown in the gallery
# alongside the three frozen models, kept separate from family_stats' frozen numbers.
GALLERY_EXTRA_SOURCES = ["runs/full_haiku.jsonl", "runs/full_sonnet.jsonl"]


def rows():
    for path, ver, skip in SOURCES:
        for line in (ROOT / path).read_text().splitlines():
            r = json.loads(line)
            if r.get("error") or r.get("mode", "image") != "image" or (skip and r["model"] in skip):
                continue
            r["set"] = ver
            yield r


def family_stats(all_rows):
    cell = defaultdict(lambda: [0, 0])
    sets = {}
    for r in all_rows:
        k = (r["family"], r["model"])
        cell[k][0] += bool(r["correct"])
        cell[k][1] += 1
        sets[r["family"]] = r["set"]
    out = defaultdict(list)
    for (fam, model), (c, n) in sorted(cell.items()):
        out[fam].append({"model": model, "label": LABEL[model], "correct": c, "n": n, "set": sets[fam]})
    return out


def _extra_gallery_rows():
    """Haiku/Sonnet's own v4 answers, keyed by item id, for items the gallery already picked.
    load() dedupes to the latest record per (item, model, mode, repeat) -- full_sonnet.jsonl has
    retry-pass duplicates for items that first errored out."""
    out = defaultdict(list)
    for path in GALLERY_EXTRA_SOURCES:
        for r in load_runs(ROOT / path):
            if r.get("error") or r.get("mode", "image") != "image":
                continue
            out[r["item"]].append(r)
    return out


def gallery(v4_rows, per_family=3):
    items = {it.id: it for it in read_dataset(ROOT / "data" / "v4")}
    extra = _extra_gallery_rows()
    by_item = defaultdict(list)
    for r in v4_rows:
        by_item[r["item"]].append(r)
    scored = []
    for iid, rs in by_item.items():
        wrong = [r for r in rs if not r["correct"] and (r.get("confidence") or 0) >= 80]
        if wrong:
            scored.append((len(wrong), sum(r["confidence"] for r in wrong), iid))
    picked, per = [], defaultdict(int)
    for _, _, iid in sorted(scored, reverse=True):
        it = items[iid]
        if per[it.family] >= per_family:
            continue
        per[it.family] += 1
        all_model_rows = by_item[iid] + extra.get(iid, [])
        picked.append({
            "id": iid, "family": it.family, "level": it.level, "seed": it.seed, "question": it.question,
            "options": it.options, "answer": it.answer, "certificate": it.certificate,
            "image": f"factory_data/gallery/{iid}.png",
            "models": [{"model": r["model"], "label": LABEL[r["model"]], "pred": r["pred"],
                        "confidence": r.get("confidence"), "correct": r["correct"]}
                       for r in sorted(all_model_rows, key=lambda r: r["model"])],
        })
        shutil.copy(ROOT / "data" / "v4" / it.image, OUT / "gallery" / f"{iid}.png")
    rank = defaultdict(int)
    for p in sorted(picked, key=lambda p: (p["family"], p["level"])):
        p["_r"] = rank[p["family"]]
        rank[p["family"]] += 1
    order = ["boltcircle", "routing", "spot", "impossible", "scale"]  # interleave so the first screen shows variety
    picked.sort(key=lambda p: (p["_r"], order.index(p["family"]) if p["family"] in order else 9))
    for p in picked:
        del p["_r"]
    return picked


def tiles(size=240, only=None):
    """One small, recognisable thumbnail per puzzle type for the factory's picker (L1, fixed seed)."""
    import tempfile
    from PIL import Image
    from thirdangle.families import count, match, mirror
    from thirdangle.generate import FAMILIES, SIMPLE
    (OUT / "tiles").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        for fam in FAMILIES:
            if only and fam not in only:
                continue
            if fam == "mirror":
                it = mirror.make(11, 1, "mirror", Path(d), 0)
            elif fam == "match":
                it = match.make(11, 1, Path(d), 0)
            elif fam == "count":
                it = count.make(11, 2, Path(d), 0, "third")
            else:
                it = SIMPLE[fam].make(11, 1, Path(d), 0)
            im = Image.open(Path(d) / it.image).convert("L")
            if fam == "shadow":  # the whole sheet is tall: keep the scene and the first row of options
                im = im.crop((0, 0, im.width, int(im.height * 0.62)))
            bbox = Image.eval(im, lambda v: 255 - v).getbbox()  # trim the white margin so the drawing fills the tile
            if bbox:
                im = im.crop(bbox)
            im.thumbnail((size - 16, size - 16), Image.LANCZOS)
            canvas = Image.new("L", (size, size), 255)
            canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
            canvas.save(OUT / "tiles" / f"{fam}.png", optimize=True)


def main():
    (OUT / "gallery").mkdir(parents=True, exist_ok=True)
    tiles()
    all_rows = list(rows())
    (OUT / "family_stats.json").write_text(json.dumps(family_stats(all_rows), indent=1))
    g = gallery([r for r in all_rows if r["set"] == "v4"])
    (OUT / "gallery.json").write_text(json.dumps(g, indent=1))
    print(f"family_stats: {len(set(r['family'] for r in all_rows))} families; gallery: {len(g)} items")


if __name__ == "__main__":
    main()
