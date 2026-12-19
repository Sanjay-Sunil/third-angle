#!/usr/bin/env bash
# End-to-end run with no model calls: build a fresh certified set, validate it, run the tests,
# re-check the frozen v4 set, and rebuild the results report from the recorded model answers.
set -euo pipefail
OUT=${OUT:-out/demo}
FAMS=mirror,match,count,section,assembly,boltcircle,routing,spot,scale,impossible,depth,shadow,laser,rowshift,uniqueshape

echo "== 1. generate: 2 items per level for all 15 families (seed 99)"
thirdangle generate --out "$OUT" --seed 99 --per-level 2 --families "$FAMS"

echo "== 2. gates + fault injection on the fresh set"
python -m thirdangle.gates "$OUT" | tee "$OUT/gates.json" | python -c \
  "import json,sys;d=json.load(sys.stdin);g=d['gates'];print('passed',g['passed'],'/',g['items'],'| faults caught',{k:f\"{v['caught']}/{v['total']}\" for k,v in d['fault_injection'].items()})"

echo "== 3. unit tests"
pytest -q

echo "== 4. frozen v4 set: rebuild every item from its seed and re-check its certificate"
python -m thirdangle.gates data/v4 | python -c \
  "import json,sys;d=json.load(sys.stdin);g=d['gates'];print('v4 passed',g['passed'],'/',g['items'],'| byte-identical',g['byte_identical'],'| renderer drift only',g['render_drift_only'],'(max',g['max_drift'],') | failed',list(g['failed'])[:3])"

echo "== 5. report from recorded model answers (runs/v4.jsonl)"
python -c "from pathlib import Path; from thirdangle.report import build; print(build(Path('data/v4'), [Path('runs/v4.jsonl')], Path('$OUT/report')))"
echo "done: $OUT"
