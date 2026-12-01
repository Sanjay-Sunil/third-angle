"""Human baseline: a self-contained HTML study page and a scorer for its exports.

`build_study` writes out/study/index.html plus the item images. Open the page in a
browser (no server needed), enter a name, answer each item; answers and timings
stay in the browser and are exported as JSON with one click.
`score_study` reads one or more exports and reports human accuracy per family/level.
"""
from __future__ import annotations

import json
import random
import shutil
from collections import defaultdict
from pathlib import Path

from .eval.score import wilson
from .items import read_dataset

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Third Angle human study</title>
<style>
:root{--bg:#fff;--fg:#111;--muted:#666;--line:#ddd;--accent:#2457d6}
@media (prefers-color-scheme:dark){:root{--bg:#141414;--fg:#eee;--muted:#aaa;--line:#333;--accent:#7aa2ff}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.45 system-ui,sans-serif}
main{max-width:860px;margin:0 auto;padding:16px}
img{max-width:100%;background:#fff;border:1px solid var(--line);border-radius:8px}
button{font:inherit;padding:10px 18px;margin:6px 6px 0 0;border-radius:8px;border:1px solid var(--line);
background:transparent;color:var(--fg);cursor:pointer}button:hover{border-color:var(--accent)}
input{font:inherit;padding:8px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--fg)}
.q{margin:12px 0}.muted{color:var(--muted)}.bar{height:6px;background:var(--line);border-radius:3px}
.bar>i{display:block;height:100%;background:var(--accent);border-radius:3px}
</style></head><body><main>
<h1>Third Angle: engineering drawing study</h1>
<div id="app"></div></main>
<script>
const ITEMS = __ITEMS__;
const KEY = "thirdangle-study-v1";
let st = JSON.parse(localStorage.getItem(KEY) || "null") || {name:"", i:0, answers:{}};
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch(e){} };
let t0 = 0;
function render(){
  const app = document.getElementById("app");
  if(!st.name){
    app.innerHTML = `<p>You will see ${ITEMS.length} short drawing puzzles. Answer each as accurately as you can;
      take your time but don't use any tools. Your answers stay in this browser until you export them.</p>
      <p><input id="nm" placeholder="Your name or initials"> <button id="go">Start</button></p>`;
    document.getElementById("go").onclick = () => { const v = document.getElementById("nm").value.trim();
      if(v){ st.name = v; save(); render(); } };
    return;
  }
  if(st.i >= ITEMS.length){
    const blob = JSON.stringify({participant: st.name, answers: st.answers}, null, 1);
    app.innerHTML = `<p>Done, thank you ${st.name}! Please export your answers and send the file to the team.</p>
      <button id="ex">Download answers (JSON)</button> <button id="rs">Start over</button>`;
    document.getElementById("ex").onclick = () => { const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([blob], {type:"application/json"}));
      a.download = `thirdangle-human-${st.name.replace(/\W+/g,"_")}.json`; a.click(); };
    document.getElementById("rs").onclick = () => { if(confirmReset()){ st = {name:"", i:0, answers:{}}; save(); render(); } };
    return;
  }
  const it = ITEMS[st.i];
  const pct = Math.round(100 * st.i / ITEMS.length);
  let opts = "";
  if(it.answer_type === "int"){
    opts = `<input id="num" type="number" min="1" style="width:120px"> <button id="ok">Submit</button>`;
  } else {
    opts = it.options.map(o => `<button class="opt" data-v="${o}">${o}</button>`).join("");
  }
  app.innerHTML = `<div class="bar"><i style="width:${pct}%"></i></div>
    <p class="muted">Item ${st.i + 1} of ${ITEMS.length}</p>
    <img src="${it.image}" alt="drawing for item ${st.i + 1}">
    <p class="q">${it.question}</p><div>${opts}</div>`;
  t0 = performance.now();
  const record = v => { st.answers[it.id] = {answer: String(v), seconds: Math.round((performance.now() - t0) / 100) / 10};
    st.i += 1; save(); render(); };
  document.querySelectorAll(".opt").forEach(b => b.onclick = () => record(b.dataset.v));
  const ok = document.getElementById("ok");
  if(ok){ ok.onclick = () => { const v = document.getElementById("num").value; if(v) record(v); }; }
}
function confirmReset(){ return true; }
render();
</script></body></html>"""


def build_study(dataset: Path, out_dir: Path, n: int | None = None, seed: int = 0) -> Path:
    dataset, out_dir = Path(dataset), Path(out_dir)
    items = read_dataset(dataset)
    rng = random.Random(seed)
    rng.shuffle(items)
    if n:
        items = items[:n]
    (out_dir / "images").mkdir(parents=True, exist_ok=True)
    payload = []
    for it in items:
        shutil.copy(dataset / it.image, out_dir / it.image)
        q = it.question
        payload.append({"id": it.id, "image": it.image, "question": q, "answer_type": it.answer_type,
                        "options": it.options})
    page = PAGE.replace("__ITEMS__", json.dumps(payload))
    path = out_dir / "index.html"
    path.write_text(page)
    return path


def score_study(dataset: Path, exports: list[Path]) -> list[dict]:
    items = {i.id: i for i in read_dataset(dataset)}
    groups = defaultdict(list)
    secs = defaultdict(list)
    for ex in exports:
        d = json.loads(Path(ex).read_text())
        for iid, a in d["answers"].items():
            it = items.get(iid)
            if not it:
                continue
            ok = a["answer"].strip().lower() == it.answer.lower()
            groups[(it.family, it.level)].append(ok)
            groups[(it.family, "all")].append(ok)
            secs[(it.family, it.level)].append(a.get("seconds", 0))
    rows = []
    for (fam, lvl), oks in sorted(groups.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        lo, hi = wilson(sum(oks), len(oks))
        s = secs.get((fam, lvl), [])
        rows.append({"model": "human", "mode": "image", "family": fam, "level": lvl, "n": len(oks),
                     "acc": sum(oks) / len(oks), "ci_lo": lo, "ci_hi": hi,
                     "median_seconds": sorted(s)[len(s) // 2] if s else None})
    return rows
