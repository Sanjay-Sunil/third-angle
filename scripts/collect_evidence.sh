#!/usr/bin/env bash
# One command that saves the proof: test log, gate results on every frozen set, fault injection,
# cause labels and timings, all into docs/evidence/.
# No model calls. Takes about 10 minutes.   Usage: scripts/collect_evidence.sh [outdir]
set -euo pipefail
OUT=${1:-docs/evidence}
PY=${PYTHON:-python}
mkdir -p "$OUT"
stamp() { date -u +%Y-%m-%dT%H:%M:%SZ; }
t0=$(date +%s)
{
  echo "collected: $(stamp)"
  echo "git: $(git rev-parse --short HEAD 2>/dev/null || echo none) $(git status --porcelain 2>/dev/null | wc -l) uncommitted paths"
  echo "python: $($PY --version 2>&1)"
  echo "host: $(uname -srm)"
} > "$OUT/environment.txt"

echo "== 1. unit tests"
s=$(date +%s)
$PY -m pytest -q 2>&1 | tee "$OUT/pytest.log" | tail -3
echo "pytest_seconds $(( $(date +%s) - s ))" >> "$OUT/environment.txt"

echo "== 2. gates + fault injection on every frozen set"
for d in v2 v3 v4 v4m v5; do
  [ -d "data/$d" ] || continue
  s=$(date +%s)
  $PY -m thirdangle.gates "data/$d" > "$OUT/gates_$d.json"
  echo "gates_${d}_seconds $(( $(date +%s) - s ))" >> "$OUT/environment.txt"
  $PY - "$d" "$OUT" <<'PY'
import json, sys
d, out = sys.argv[1:]
j = json.load(open(f"{out}/gates_{d}.json"))
g, fi = j["gates"], j["fault_injection"]
caught = sum(v["caught"] for v in fi.values()); total = sum(v["total"] for v in fi.values())
print(f"{d}: gates {g['passed']}/{g['items']} (byte-identical {g['byte_identical']}, drift-only {g['render_drift_only']}); "
      f"faults {caught}/{total}; dataset failures {len(g['dataset_failures'])}")
PY
done

echo "== 3. bigger fault-injection run on v4 (66 items per kind)"
$PY - "$OUT" <<'PY'
import json, sys
from pathlib import Path
from thirdangle.gates import fault_injection
out = fault_injection(Path("data/v4"), n_per_kind=66)
Path(sys.argv[1], "fault_injection_v4_big.json").write_text(json.dumps(out, indent=1))
for k, v in out.items():
    print(f"{k:22s} caught {v['caught']}/{v['total']}  by the intended gate {v['caught_by_expected_gate']}/{v['total']}")
PY

echo "== 4. cause labels on recorded v4 answers"
$PY -m thirdangle.eval.attribution data/v4 runs/v4.jsonl --json "$OUT/cause_labels_v4.json" > "$OUT/cause_labels_v4.md"
cat "$OUT/cause_labels_v4.md"

echo "== 5. model spend"
$PY scripts/cost_summary.py --json "$OUT/cost.json"

echo "total_seconds $(( $(date +%s) - t0 ))" >> "$OUT/environment.txt"
echo "evidence saved in $OUT"
