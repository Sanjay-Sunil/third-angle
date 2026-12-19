"""Total model spend and uncached calls over the run files behind the reported numbers.

    python scripts/cost_summary.py [--json out.json]

MAIN: the v2/v3/v4/v4m evaluations, the coaching experiment and the trial runs. EXTRA: the two count-diagnosis
runs (Haiku/Sonnet/Opus through the API), which add to the spend but are not part of the headline total.
Other run files (the 'full' sweeps, breakdowns, chains) carry no dollar cost.
"""
import json
import sys
from pathlib import Path

MAIN = ["v2", "v3", "v4", "v4m", "teach_boltcircle", "trial", "trial2", "trial2_tooluse", "trial3"]
EXTRA = ["count_decompose", "count_text"]


def _sum(root: Path, names: list[str]) -> dict:
    spend, records, uncached = 0.0, 0, 0
    for name in names:
        for line in (root / f"{name}.jsonl").read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                records += 1
                spend += r.get("cost_usd") or 0
                uncached += 0 if r.get("cached") else 1
    return {"records": records, "uncached_calls": uncached, "spend_usd": round(spend, 2)}


def summarize(root: Path = Path("runs")) -> dict:
    return {"main": {"files": MAIN, **_sum(root, MAIN)}, "extra_count_diagnosis": {"files": EXTRA, **_sum(root, EXTRA)}}


if __name__ == "__main__":
    out = summarize()
    print(json.dumps(out))
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(out, indent=1))
