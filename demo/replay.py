"""Recorded model answers for the frozen items, from runs/v2|v3|v4.jsonl (headline `image` mode)."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Replay:
    def __init__(self, runs_paths=tuple(ROOT / "runs" / f"{v}.jsonl" for v in ("v2", "v3", "v4"))):
        self._by_item: dict[str, dict[str, dict]] = defaultdict(dict)
        for path in runs_paths:
            for line in Path(path).read_text().splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                if r["mode"] != "image":
                    continue
                row = {"model": r["model"], "pred": r["pred"], "gold": r["gold"], "confidence": r["confidence"],
                       "correct": r["correct"], "seconds": r["seconds"], "error": r.get("error") or "",
                       "tool_use": (r.get("error") or "").startswith("tool_use")}
                old = self._by_item[r["item"]].get(r["model"])
                if old is None or (old["error"] and not row["error"]):
                    self._by_item[r["item"]][r["model"]] = row

    def rows(self, item_id: str) -> list[dict]:
        return list(self._by_item.get(item_id, {}).values())
