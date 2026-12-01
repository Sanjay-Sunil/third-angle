"""Hosted human study: a static page that writes one response per person to Supabase.

The page holds no answers. It inserts a single row at the end (name, email, answers, timings)
with the project's public anon key; row-level security allows insert only, and a unique
index on lower(email) plus a browser lock make each person submit once.
"""
from __future__ import annotations

import json
import random
import shutil
from pathlib import Path

from .items import read_dataset

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Third Angle drawing study</title>
<style>
:root{--bg:#f9f9f7;--card:#fff;--fg:#111;--muted:#666;--line:#ddd;--accent:#2457d6;--bad:#c62828}
@media (prefers-color-scheme:dark){:root{--bg:#121212;--card:#1c1c1c;--fg:#eee;--muted:#aaa;--line:#333;--accent:#7aa2ff;--bad:#ff8a80}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif}
main{max-width:860px;margin:0 auto;padding:16px}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px}
img{max-width:100%;background:#fff;border:1px solid var(--line);border-radius:8px;display:block;margin:8px auto}
button{font:inherit;padding:10px 18px;margin:6px 6px 0 0;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--fg);cursor:pointer}
button.primary{background:var(--accent);border-color:var(--accent);color:#fff}button:disabled{opacity:.5;cursor:default}
input,select{font:inherit;width:100%;max-width:420px;padding:9px;margin:4px 0 12px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--fg)}
label{font-weight:600}.muted{color:var(--muted)}.err{color:var(--bad)}.bar{height:6px;background:var(--line);border-radius:3px;margin-bottom:8px}
.bar>i{display:block;height:100%;background:var(--accent);border-radius:3px}
</style></head><body><main><h1>Third Angle: engineering drawing study</h1><div class="card" id="app"></div>
<p class="muted">Part of a hackathon project measuring how well AI reads engineering drawings. We store only your name, email, answers and time per item.</p></main>
<script>
const ITEMS = __ITEMS__;
const SB_URL = "__SB_URL__", SB_KEY = "__SB_KEY__";
const KEY = "thirdangle-webstudy-v1";
let st = {};
try { st = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch(e) {}
st.answers = st.answers || {}; st.i = st.i || 0;
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch(e) {} };
const app = document.getElementById("app");
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const H = {apikey: SB_KEY, Authorization: "Bearer " + SB_KEY, "Content-Type": "application/json"};
async function hasSubmitted(email){
  const r = await fetch(SB_URL + "/rest/v1/rpc/thirdangle_has_submitted", {method:"POST", headers:H, body: JSON.stringify({p_email: email})});
  if(!r.ok) throw new Error("check failed");
  return (await r.json()) === true;
}
let t0 = 0;
function render(){
  if(st.done){ app.innerHTML = "<h2>Thank you!</h2><p>Your answers were recorded. Each person can take part once.</p>"; return; }
  if(!st.email){
    app.innerHTML = `<p>You will see <b>${ITEMS.length}</b> short drawing puzzles (about 15 minutes). Answer as accurately as you can,
      without tools or help. You can take part <b>once</b>.</p>
      <label for="nm">Name</label><input id="nm" autocomplete="name">
      <label for="em">Email</label><input id="em" type="email" autocomplete="email">
      <label for="bg">Background</label><select id="bg"><option value="">Choose one</option><option>Engineering student</option>
      <option>Other student</option><option>Working engineer</option><option>Other</option></select>
      <div><button class="primary" id="go">Start</button></div><p class="err" id="msg"></p>`;
    document.getElementById("go").onclick = async () => {
      const name = document.getElementById("nm").value.trim(), email = document.getElementById("em").value.trim().toLowerCase(),
            bg = document.getElementById("bg").value, msg = document.getElementById("msg"), go = document.getElementById("go");
      if(!name || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)){ msg.textContent = "Please enter your name and a valid email."; return; }
      go.disabled = true; msg.textContent = "Checking...";
      try { if(await hasSubmitted(email)){ msg.textContent = "This email has already taken part. Thank you!"; go.disabled = false; return; } }
      catch(e){ msg.textContent = "Could not reach the server. Check your connection and try again."; go.disabled = false; return; }
      st = {name, email, background: bg, i: 0, answers: {}, started: new Date().toISOString()}; save(); render();
    };
    return;
  }
  if(st.i >= ITEMS.length){ submit(); return; }
  const it = ITEMS[st.i];
  const opts = it.answer_type === "int"
    ? `<input id="num" type="number" min="1" inputmode="numeric" style="max-width:140px"><div><button class="primary" id="ok">Next</button></div>`
    : it.options.map(o => `<button class="opt" data-v="${esc(o)}">${esc(o)}</button>`).join("");
  app.innerHTML = `<div class="bar"><i style="width:${Math.round(100 * st.i / ITEMS.length)}%"></i></div>
    <p class="muted">Puzzle ${st.i + 1} of ${ITEMS.length}</p><img src="${it.image}" alt="drawing for puzzle ${st.i + 1}">
    <p>${esc(it.question)}</p><div>${opts}</div>`;
  t0 = performance.now();
  const record = v => { st.answers[it.id] = {answer: String(v), seconds: Math.round((performance.now() - t0) / 100) / 10}; st.i++; save(); render(); };
  app.querySelectorAll(".opt").forEach(b => b.onclick = () => record(b.dataset.v));
  const ok = document.getElementById("ok");
  if(ok){ const n = document.getElementById("num"); ok.onclick = () => { if(n.value) record(n.value); }; n.focus(); }
}
async function submit(){
  app.innerHTML = "<p>Saving your answers...</p>";
  const row = {name: st.name, email: st.email, background: st.background || null, answers: st.answers,
               meta: {started: st.started, finished: new Date().toISOString(), ua: navigator.userAgent, items: ITEMS.length}};
  try {
    const r = await fetch(SB_URL + "/rest/v1/thirdangle_responses", {method:"POST", headers: {...H, Prefer: "return=minimal"}, body: JSON.stringify(row)});
    if(r.ok || r.status === 409){ st.done = true; save(); render(); return; }
    throw new Error("HTTP " + r.status);
  } catch(e){
    app.innerHTML = `<p class="err">Could not save (${esc(e.message)}). Your answers are kept in this browser.</p><button class="primary" id="retry">Try again</button>`;
    document.getElementById("retry").onclick = submit;
  }
}
render();
</script></body></html>"""


def build(dataset: Path, out_dir: Path, sb_url: str, sb_key: str, seed: int = 3) -> Path:
    dataset, out_dir = Path(dataset), Path(out_dir)
    items = read_dataset(dataset)
    random.Random(seed).shuffle(items)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "images").mkdir(parents=True)
    payload = []
    for it in items:
        shutil.copy(dataset / it.image, out_dir / it.image)
        payload.append({"id": it.id, "image": it.image, "question": it.question,
                        "answer_type": it.answer_type, "options": it.options})
    page = PAGE.replace("__ITEMS__", json.dumps(payload)).replace("__SB_URL__", sb_url).replace("__SB_KEY__", sb_key)
    (out_dir / "index.html").write_text(page)
    return out_dir / "index.html"
