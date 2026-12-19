"""The pipeline, one stage at a time. Every payload is real output of thirdangle/, never canned."""
from __future__ import annotations

import atexit
import base64
import json
import shutil
import tempfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from thirdangle import gates
from thirdangle.families import assembly, count, match, mirror, section
from thirdangle.generate import make_twin
from thirdangle.items import Item, read_dataset

from . import scene as scene_mod
from ._space import space_app

ROOT = Path(__file__).resolve().parents[1]
FROZEN_DIRS = [ROOT / "data" / v for v in ("v2", "v3", "v4")]
VOXEL = ("mirror", "match", "count", "section", "assembly")


@dataclass
class Run:
    token: str
    dir: Path
    item: Item
    scene: dict
    frozen: bool
    base: Path


RUNS: dict[str, Run] = {}
_DIRS: list[Path] = []


def _tmp() -> Path:
    d = Path(tempfile.mkdtemp(prefix="tademo-"))
    _DIRS.append(d)
    return d


atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _DIRS])


def get(token: str) -> Run:
    return RUNS[token]


def _register(d: Path, item: Item, scene: dict, frozen: bool, base: Path) -> str:
    token = uuid.uuid4().hex
    RUNS[token] = Run(token, d, item, scene, frozen, base)
    return token


def _build(family: str, level: int, seed: int, medium: str, out: Path, scene: dict) -> Item:
    if family == "mirror":
        it = mirror.make(seed, level, "same" if seed % 2 == 0 else "mirror", out, 0, scene_out=scene)
    elif family == "match":
        it = match.make(seed, level, out, 0, scene_out=scene)
    elif family == "count":
        it = count.make(seed, level, out, 0, "third", scene_out=scene)
    elif family == "section":
        it = section.make(seed, level, out, 0, scene_out=scene)
    elif family == "assembly":
        it = assembly.make(seed, level, out, 0, scene_out=scene)
    else:
        it = space_app._make(family, level, seed, out)
    if medium != "clean":
        it = make_twin(it, out, medium)
    return it


def _b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def run_fresh(family: str, level: int, seed: int, medium: str) -> Iterator[dict]:
    seed %= 2**31
    t = time.perf_counter()

    def ev(stage: str, **kw) -> dict:
        nonlocal t
        now = time.perf_counter()
        out = {"stage": stage, "ms": round((now - t) * 1000, 1), **kw}
        t = now
        return out

    try:
        d = _tmp()
        out, scene = d / "item", {}
        it = _build(family, level, seed, medium, out, scene)
        yield ev("generate", seed=seed, item_id=it.id, question=it.question, options=it.options,
                 sha256=it.image_sha256)
        viewer = scene_mod.viewer_payload(scene)
        has_svg = scene_mod.svg_for(scene) is not None
        yield ev("render", png_b64=_b64(out / it.image), viewer=viewer, has_svg=has_svg,
                 note="" if viewer else f"No single 3D part for '{family}': it is a 2D drawing, "
                                       "so only the PNG and certificate are shown.")
        again = _build(family, level, seed, medium, d / "again", {})
        yield ev("determinism", sha256_a=it.image_sha256, sha256_b=again.image_sha256,
                 identical=it.image_sha256 == again.image_sha256)
        token = _register(d, it, scene, False, out)
        yield ev("certify", certificate=it.certificate, answer=it.answer, token=token)
        fails = gates.check_item(it, out, d / "rebuild")
        yield ev("gates", rows=space_app._gate_rows(fails), passed=not fails)
        f = space_app.faults(family, level, seed, medium)
        yield ev("faults", rows=f["faults"])
    except Exception as e:  # noqa: BLE001 - any failure is shown to the presenter, not raised
        yield {"stage": "error", "message": f"{type(e).__name__}: {e}", "seed": seed}


_FROZEN: dict[str, tuple[Item, Path]] = {}


def _frozen() -> dict[str, tuple[Item, Path]]:
    if not _FROZEN:
        for d in FROZEN_DIRS:
            for i in read_dataset(d):
                _FROZEN[i.id] = (i, d)
    return _FROZEN


def frozen_ids() -> list[str]:
    return list(_frozen())


def load_frozen(item_id: str) -> dict:
    if item_id not in _frozen():
        raise KeyError(item_id)
    item, base = _frozen()[item_id]
    d, scene = _tmp(), {}
    gates.rebuild(item, d / "rebuild", scene_out=scene)
    fails = gates.check_item(item, base, d / "check")
    token = _register(d, item, scene, True, base)
    return {"item": space_app._public(item, base), "viewer": scene_mod.viewer_payload(scene),
            "has_svg": scene_mod.svg_for(scene) is not None,
            "gates": space_app._gate_rows(fails), "passed": not fails, "token": token}
