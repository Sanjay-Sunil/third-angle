"""Third Angle Demo Lab: local only. Keys stay in this process; the browser never sees them."""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from thirdangle import degrade
from thirdangle.eval.backends import _env_key_optional, make_backend
from thirdangle.eval.run import build_prompt, parse
from thirdangle.generate import FAMILIES

from . import scene as scene_mod
from . import stages
from .replay import Replay

STATIC = Path(__file__).resolve().parent / "static"
KEY_ENV = {"claude-api": "ANTHROPIC_API_KEY", "openai-api": "OPENAI_API_KEY", "gemini-api": "GEMINI_API_KEY"}
DEFAULT_MODEL = "claude-api:claude-opus-5-5"
THINK_TOKENS = 3500

app = FastAPI(title="Third Angle Demo Lab", docs_url=None, redoc_url=None, openapi_url=None)
_replay = Replay()


_KEYLIKE = re.compile(r"(sk-|AIza)[A-Za-z0-9_\-\*\.]{3,}")


def _redact(text: str) -> str:
    """Providers sometimes echo (part of) the key in an error body; never pass that to the browser."""
    for env in KEY_ENV.values():
        k = _env_key_optional(env)
        if k:
            text = text.replace(k, "[key]")
    return _KEYLIKE.sub("[key]", text)


def _has_key(env: str) -> bool:
    return bool(_env_key_optional(env))


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/options")
def options():
    return {"families": list(FAMILIES), "levels": [1, 2, 3, 4], "mirror_levels": [1, 2, 3, 4, 5, 6],
            "media": list(degrade.MEDIA), "frozen": stages.frozen_ids(),
            "keys": {p: _has_key(env) for p, env in KEY_ENV.items()}, "default_model": DEFAULT_MODEL}


@app.get("/api/run")
def run(family: str, level: int, seed: int | None = None, medium: str = "clean"):
    if family not in FAMILIES:
        raise HTTPException(400, f"family must be one of {', '.join(FAMILIES)}")
    if level not in (range(1, 7) if family == "mirror" else range(1, 5)):
        raise HTTPException(400, "level out of range for this family")
    if medium not in degrade.MEDIA:
        raise HTTPException(400, f"medium must be one of {', '.join(degrade.MEDIA)}")
    seed = random.randrange(1, 2**31) if seed is None else seed

    def stream():
        for e in stages.run_fresh(family, level, seed, medium):
            yield f"data: {json.dumps(e)}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/api/frozen")
def frozen(item: str):
    try:
        out = stages.load_frozen(item)
    except KeyError:
        raise HTTPException(404, "unknown item") from None
    return {**out, "recorded": _replay.rows(item)}


class AskBody(BaseModel):
    token: str
    model: str
    mode: str = "direct"


@app.post("/api/ask")
def ask(body: AskBody):
    try:
        run_ = stages.get(body.token)
    except KeyError:
        raise HTTPException(404, "unknown run") from None
    provider = body.model.partition(":")[0]
    if provider not in KEY_ENV:
        raise HTTPException(400, f"provider must be one of {', '.join(KEY_ENV)}")
    if not _has_key(KEY_ENV[provider]):
        raise HTTPException(400, f"{KEY_ENV[provider]} is not set (add it to .env)")
    item = run_.item
    prompt, _ = build_prompt(item, "direct" if body.mode == "direct" else "image")
    be = make_backend(body.model)
    if body.mode != "direct":
        be.max_tokens = THINK_TOKENS
    resp = be.ask(prompt, run_.base / item.image, use_cache=False)
    pred, conf = parse(resp.text, item)
    return {"pred": pred, "confidence": conf, "correct": pred is not None and pred == item.answer,
            "gold": item.answer, "seconds": resp.seconds, "error": _redact(resp.error),
            "response": _redact(resp.text[-1500:])}


@app.get("/api/download")
def download(token: str, kind: str = Query(pattern="^(svg|png)$")):
    try:
        run_ = stages.get(token)
    except KeyError:
        raise HTTPException(404, "unknown run") from None
    if kind == "png":
        path = run_.base / run_.item.image
        return Response(path.read_bytes(), media_type="image/png",
                        headers={"Content-Disposition": f'attachment; filename="{run_.item.id}.png"'})
    svg = scene_mod.svg_for(run_.scene)
    if svg is None:
        raise HTTPException(404, "no SVG for this family")
    return Response(svg, media_type="image/svg+xml",
                    headers={"Content-Disposition": f'attachment; filename="{run_.item.id}.svg"'})


app.mount("/static", StaticFiles(directory=STATIC), name="static")
