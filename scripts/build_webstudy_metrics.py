"""Rebuild webstudy/metrics_data/summary.json (the live leaderboard tab's data file).

Base source is runs/v4.jsonl (the frozen, certified v4 report: Gemini 4 Hydrogen, Claude Opus 5.5,
GPT-6 Luna). EXTRA_SOURCES adds later models that were also run over the same 5 v4 families
(boltcircle/impossible/routing/scale/spot), from whichever run file has them -- restricted to those
families and mode="image" so every model on this leaderboard is compared on the identical task set.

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
    "codex:gpt-6-sol": {"label": "GPT-6 Sol", "provider": "OpenAI"},
    "codex:gpt-6-astra": {"label": "GPT-6 Astra", "provider": "OpenAI"},
    "nvidia-api:nvidia/nemotron-3.5-super-vl-120b-a12b": {"label": "Nemotron 3.5 Super VL", "provider": "NVIDIA"},
    "claude-api:claude-haiku-4-5-20251001": {"label": "Claude Haiku 4.5", "provider": "Anthropic"},
    "claude-api:claude-sonnet-5": {"label": "Claude Sonnet 5", "provider": "Anthropic"},
}
# Extra run files to pull v4-family rows from, beyond the frozen runs/v4.jsonl. A model may have
# more than one source (resumed/retried runs) -- all get merged, then deduped by score.load().
EXTRA_SOURCES = {
    "codex:gpt-6-sol": ["runs/full_gpt_gpt_6_sol.jsonl"],
    "codex:gpt-6-astra": ["runs/full_gpt.jsonl", "runs/full_gpt_astra_fill.jsonl"],
    "nvidia-api:nvidia/nemotron-3.5-super-vl-120b-a12b": ["runs/full_nemotron.jsonl"],
    "claude-api:claude-haiku-4-5-20251001": ["runs/full_haiku.jsonl"],
    "claude-api:claude-sonnet-5": ["runs/full_sonnet.jsonl"],
}
FAMILIES = ["boltcircle", "impossible", "routing", "scale", "spot"]
LEVELS = [1, 2, 3, 4]
NUMERIC_ONLY = ("model", "n", "correct", "acc", "ci_lo", "ci_hi")
OVERALL_KEYS = NUMERIC_ONLY + ("cost_usd", "ece", "confident_wrong")


def _strip(rows, keys=NUMERIC_ONLY):
    return [{k: r[k] for k in keys} for r in rows]


def _load_all(runs_path: str) -> list[dict]:
    records = load(ROOT / runs_path)
    img = [r for r in records if r["mode"] == "image" and not r.get("error") and r["family"] in FAMILIES]
    for model, paths in EXTRA_SOURCES.items():
        for p in paths:
            if not (ROOT / p).exists():
                continue
            img += [r for r in load(ROOT / p)
                    if r["model"] == model and r["mode"] == "image" and not r.get("error")
                    and r["family"] in FAMILIES]
    return img


def main(runs_path: str = "runs/v4.jsonl", out_path: str = "webstudy/metrics_data/summary.json") -> Path:
    records = load(ROOT / runs_path)
    img = _load_all(runs_path)

    out = {
        "generated_from": "runs/v4.jsonl + EXTRA_SOURCES (see scripts/build_webstudy_metrics.py)",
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
