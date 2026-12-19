"""Load space/app.py (the hosted factory API) by path so the demo reuses its helpers, not a copy."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "space" / "app.py"
_spec = importlib.util.spec_from_file_location("space_app", _PATH)
space_app = importlib.util.module_from_spec(_spec)
sys.modules["space_app"] = space_app
_spec.loader.exec_module(space_app)


def _check(family: str, level: int, medium: str) -> None:
    """space/app.py only accepts levels 1-4; mirror also has L5 (line drawing) and L6 (odd one out)."""
    from fastapi import HTTPException

    if family not in space_app.FAMILIES:
        raise HTTPException(400, "unknown family")
    if level not in (range(1, 7) if family == "mirror" else range(1, 5)):
        raise HTTPException(400, "level out of range")
    if medium not in space_app.degrade.MEDIA:
        raise HTTPException(400, "unknown medium")


space_app._check = _check
