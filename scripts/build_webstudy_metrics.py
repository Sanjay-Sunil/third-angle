"""Rebuild webstudy/metrics_data/summary.json (the live leaderboard tab's data file) from
runs/v4.jsonl. Run this after any v4 eval changes, same as scripts/build_deck.py.

    python scripts/build_webstudy_metrics.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from thirdangle.eval.score import load, summarize  # noqa: E402

MODEL_META = {
    "agy:gemini-4-hydrogen-medium": {"label": "Gemini 4 Hydrogen", "provider": "Google"},
    "claude:opus": {"label": "Claude Opus", "provider": "Anthropic"},
    "codex:gpt-6-luna": {"label": "GPT-6 Luna", "provider": "OpenAI"},
}
FAMILIES = ["boltcircle", "impossible", "routing", "scale", "spot"]
LEVELS = [1, 2, 3, 4]
NUMERIC_ONLY = ("model", "n", "correct", "acc", "ci_lo", "ci_hi")
OVERALL_KEYS = NUMERIC_ONLY + ("cost_usd", "ece", "confident_wrong")


def _strip(rows, keys=NUMERIC_ONLY):
    return [{k: r[k] for k in keys} for r in rows]


def main(runs_path: str = "runs/v4.jsonl", out_path: str = "webstudy/metrics_data/summary.json") -> Path:
    records = load(ROOT / runs_path)
    img = [r for r in records if r["mode"] == "image" and not r.get("error")]

    out = {
        "generated_from": "runs/v4.jsonl",
        "models": [{"id": m, **MODEL_META[m]} for m in MODEL_META if m in {r["model"] for r in img}],
        "families": FAMILIES,
        "levels": LEVELS,
        "overall": _strip(summarize(img, ("model",)), OVERALL_KEYS),
        "by_family": _strip(summarize(img, ("model", "family")), NUMERIC_ONLY + ("family",)),
        "by_level": _strip(summarize(img, ("model", "level")), NUMERIC_ONLY + ("level",)),
        "by_mode": _strip(summarize(records, ("model", "mode")), NUMERIC_ONLY + ("mode",)),
    }
    path = ROOT / out_path
    path.write_text(json.dumps(out, indent=1))
    return path


if __name__ == "__main__":
    print("wrote", main())
