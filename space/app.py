"""Third Angle live factory API (Render web service, Dockerfile.api).

Wraps the real pipeline in thirdangle/ -- nothing here re-implements generation or checking:
  /api/generate  build one item from (family, level, seed, medium), run gates G1-G3 on it, return it
  /api/faults    corrupt copies of that item three ways and show which gate rejects each copy
  /api/batch     build a small multi-family set, run every item gate plus the dataset gates (G4, G5)
  /api/download  the same batch as a zip (items.jsonl + images + manifest), ready for an eval harness
No model is called anywhere: every answer comes from the data that drew the image.
"""
from __future__ import annotations

import base64
import copy
import io
import random
import shutil
import tempfile
import time
import zipfile
from pathlib import Path
from threading import Semaphore

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from thirdangle import degrade
from thirdangle.families import count, match, mirror
from thirdangle import gates
from thirdangle.gates import balance, check_item, diversity
from thirdangle.generate import FAMILIES, SIMPLE, build, make_twin
from thirdangle.items import Item

app = FastAPI(title="Third Angle factory", docs_url="/api/docs", openapi_url="/api/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])
BUSY = Semaphore(2)  # a free instance has a fraction of a CPU; queue the rest instead of thrashing

GATES = {
    "G1": "Image file matches its recorded SHA-256",
    "G2": "Rebuilding from the seed reproduces the same image bytes and answer",
    "G3": "The family's certificate holds and agrees with the answer",
}


def _make(family: str, level: int, seed: int, out: Path, idx: int = 0) -> Item:
    if family == "mirror":
        return mirror.make(seed, level, "same" if seed % 2 == 0 else "mirror", out, idx)
    if family == "match":
        return match.make(seed, level, out, idx)
    if family == "count":
        return count.make(seed, level, out, idx, "third")
    return SIMPLE[family].make(seed, level, out, idx)


def _check(family: str, level: int, medium: str):
    if family not in FAMILIES:
        raise HTTPException(400, f"family must be one of {', '.join(FAMILIES)}")
    if level not in (1, 2, 3, 4):
        raise HTTPException(400, "level must be 1-4")
    if medium not in degrade.MEDIA:
        raise HTTPException(400, f"medium must be one of {', '.join(degrade.MEDIA)}")


def _gate_rows(fails: list[str]) -> list[dict]:
    return [{"gate": g, "what": w, "passed": not any(f.startswith(g) for f in fails),
             "detail": "; ".join(f for f in fails if f.startswith(g))} for g, w in GATES.items()]


def _public(it: Item, base: Path) -> dict:
    return {"id": it.id, "family": it.family, "level": it.level, "seed": it.seed, "question": it.question,
            "options": it.options, "answer": it.answer, "answer_type": it.answer_type, "dials": it.dials,
            "certificate": it.certificate, "text_only": it.text_only, "image_sha256": it.image_sha256,
            "image_png_b64": base64.b64encode((base / it.image).read_bytes()).decode()}


def _one(family: str, level: int, seed: int, medium: str, out: Path) -> tuple[Item, float]:
    t0 = time.perf_counter()
    it = _make(family, level, seed, out)
    if medium != "clean":
        it = make_twin(it, out, medium)
    return it, time.perf_counter() - t0


@app.get("/api/health")
def health():
    return {"ok": True, "families": FAMILIES, "media": degrade.MEDIA, "levels": [1, 2, 3, 4]}


@app.get("/api/generate")
def generate(family: str = "boltcircle", level: int = 2, seed: int | None = None, medium: str = "clean"):
    _check(family, level, medium)
    seed = random.randrange(1, 2**31) if seed is None else seed % (2**31)
    with BUSY, tempfile.TemporaryDirectory() as d:
        out, tmp = Path(d) / "item", Path(d) / "rebuild"
        it, gen_s = _one(family, level, seed, medium, out)
        t0 = time.perf_counter()
        fails = check_item(it, out, tmp)
        gate_s = time.perf_counter() - t0
        return {"item": _public(it, out), "gates": _gate_rows(fails), "passed": not fails,
                "timing": {"generate_s": round(gen_s, 3), "gates_s": round(gate_s, 3)},
                "model_calls": 0}


PART3D_FAMILIES = ("count", "match", "mirror", "section", "assembly")


def _make_scene(family: str, level: int, seed: int, out: Path) -> dict:
    """Rebuild a task from its seed and return the cube geometry the generator used."""
    scene: dict = {}
    if family == "mirror":
        mirror.make(seed, level, "same" if seed % 2 == 0 else "mirror", out, 0, scene_out=scene)
    elif family == "match":
        match.make(seed, level, out, 0, scene_out=scene)
    elif family == "count":
        count.make(seed, level, out, 0, "third", scene_out=scene)
    else:
        SIMPLE[family].make(seed, level, out, 0, scene_out=scene)
    return scene


@app.get("/api/part3d")
def part3d(family: str = "count", level: int = 2, seed: int = 1):
    """The 3D cube geometry behind a task: same seed, same part the drawing was made from."""
    if family not in PART3D_FAMILIES:
        raise HTTPException(400, f"family must be one of {', '.join(PART3D_FAMILIES)}")
    if level not in (1, 2, 3, 4):
        raise HTTPException(400, "level must be 1-4")
    seed %= 2**31
    with BUSY, tempfile.TemporaryDirectory() as d:
        scene = _make_scene(family, level, seed, Path(d) / "item")
    sheet = scene.get("sheet") or {}
    return {"family": family, "level": level, "seed": seed, "unit": "cube",
            "objects": [{"label": o["label"], "cells": [list(c) for c in o["cells"]]} for o in scene["objects"]],
            "cut": sheet.get("cut"), "axes": {"x": "right", "y": "away from viewer", "z": "up"}}


@app.get("/api/faults")
def faults(family: str = "boltcircle", level: int = 2, seed: int = 1, medium: str = "clean"):
    """The same three corruptions as gates.fault_injection, applied to this one item."""
    _check(family, level, medium)
    with BUSY, tempfile.TemporaryDirectory() as d:
        out = Path(d) / "item"
        it, _ = _one(family, level, seed % (2**31), medium, out)
        other, _ = _one(family, level, (seed + 1) % (2**31), "clean", Path(d) / "other")
        rows = []
        for kind in ("wrong_answer", "swapped_image", "tampered_certificate"):
            base = Path(d) / kind
            shutil.copytree(out, base)
            bad = copy.deepcopy(it)
            if kind == "wrong_answer":
                old = bad.answer
                bad.answer = gates.corrupt_answer(bad)
                change = f"answer {old!r} -> {bad.answer!r}"
            elif kind == "swapped_image":
                shutil.copy(Path(d) / "other" / other.image, base / bad.image)
                change = f"image replaced with the drawing for seed {other.seed}"
            else:
                key = next(iter(bad.certificate))
                v = bad.certificate[key]
                bad.certificate[key] = (not v) if isinstance(v, bool) else (v + 1 if isinstance(v, int) else "x")
                change = f"certificate[{key!r}] {v!r} -> {bad.certificate[key]!r}"
            fails = check_item(bad, base, Path(d) / f"rb-{kind}")
            rows.append({"kind": kind, "change": change, "caught": bool(fails), "by": fails})
        return {"item_id": it.id, "seed": it.seed, "faults": rows,
                "caught": sum(r["caught"] for r in rows), "total": len(rows)}


def _batch(seed: int, per_level: int, levels: tuple, families: tuple, out: Path) -> dict:
    t0 = time.perf_counter()
    items = build(out, master_seed=seed, per_level={f: per_level for f in families}, levels=levels,
                  families=families, log=lambda *_: None)
    gen_s = time.perf_counter() - t0
    t1 = time.perf_counter()
    per_item = {}
    with tempfile.TemporaryDirectory() as t:
        for it in items:
            per_item[it.id] = check_item(it, out, Path(t))
    gate_s = time.perf_counter() - t1
    ds = balance(items) if per_level >= 2 and len(levels) == 4 else []
    div = diversity(items, out)
    return {"items": items, "per_item": per_item, "dataset_failures": ds, "diversity": div,
            "gen_s": gen_s, "gate_s": gate_s}


def _levels(levels: str) -> tuple:
    try:
        lv = tuple(sorted({int(x) for x in levels.split(",") if x}))
    except ValueError:
        raise HTTPException(400, "levels must be a comma list of 1-4")
    if not lv or any(l not in (1, 2, 3, 4) for l in lv):
        raise HTTPException(400, "levels must be a comma list of 1-4")
    return lv


def _batch_args(seed, per_level, families):
    fams = tuple(f for f in families.split(",") if f) if families else FAMILIES
    bad = [f for f in fams if f not in FAMILIES]
    if bad:
        raise HTTPException(400, f"unknown family {bad[0]}")
    if not 1 <= per_level <= 3:
        raise HTTPException(400, "per_level must be 1-3")
    return (random.randrange(1, 10**6) if seed is None else seed), fams


@app.get("/api/batch")
def batch(seed: int | None = None, per_level: int = 1, families: str = "", levels: str = "1,2,3,4"):
    seed, fams = _batch_args(seed, per_level, families)
    lv = _levels(levels)
    with BUSY, tempfile.TemporaryDirectory() as d:
        out = Path(d) / "set"
        r = _batch(seed, per_level, lv, fams, out)
        items = r["items"]
        thumbs = [{"id": it.id, "family": it.family, "level": it.level, "answer": it.answer, "seed": it.seed,
                   "passed": not r["per_item"][it.id], "fails": r["per_item"][it.id],
                   "image_png_b64": base64.b64encode((out / it.image).read_bytes()).decode()} for it in items]
        n, total_s = len(items), r["gen_s"] + r["gate_s"]
        return {"seed": seed, "per_level": per_level, "levels": lv, "families": fams, "n": n,
                "passed": sum(1 for f in r["per_item"].values() if not f),
                "dataset_failures": r["dataset_failures"],
                "identical_images": r["diversity"]["identical_images"],
                "timing": {"generate_s": round(r["gen_s"], 2), "gates_s": round(r["gate_s"], 2),
                           "items_per_min": round(60 * n / total_s, 1) if total_s else None},
                "model_calls": 0, "items": thumbs}


@app.get("/api/download")
def download(seed: int = Query(...), per_level: int = 1, families: str = "", levels: str = "1,2,3,4"):
    seed, fams = _batch_args(seed, per_level, families)
    lv = _levels(levels)
    with BUSY, tempfile.TemporaryDirectory() as d:
        out = Path(d) / "set"
        build(out, master_seed=seed, per_level={f: per_level for f in fams}, levels=lv, families=fams,
              log=lambda *_: None)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(out.rglob("*")):
                if p.is_file():
                    z.write(p, f"thirdangle-seed{seed}/{p.relative_to(out)}")
        return Response(buf.getvalue(), media_type="application/zip",
                        headers={"content-disposition": f'attachment; filename="thirdangle-seed{seed}.zip"'})


@app.get("/")
def root():
    return {"service": "Third Angle factory API", "ui": "https://thirdangle-study.vercel.app",
            "docs": "/api/docs", "endpoints": ["/api/health", "/api/generate", "/api/faults", "/api/batch",
                                                "/api/download"]}
