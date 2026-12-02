"""Hosted human study: a gamified static page that writes one response per person to Supabase.

The page holds no answers -- the ITEMS payload sent to the browser never includes a
correct answer. Scoring happens in Postgres (a trigger computes correct/total against a
private answer-key table at insert time) and the page only ever learns its own aggregate
score and a public leaderboard, both via security-definer RPCs (see supabase/thirdangle_study.sql).
Row-level security still allows insert only, and a unique index on lower(email) plus a
browser lock make each person play once; replaying the same email on another browser still
recovers that person's own score through thirdangle_score_submission.
"""
from __future__ import annotations

import json
import random
import shutil
from pathlib import Path

from .items import read_dataset

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Third Angle: the drawing game</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@600;700;800;900&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#f7f7f2;--card:#ffffff;--fg:#3c3c3c;--muted:#8a8f99;--line:#e5e5e5;
  --primary:#58cc02;--primary-dk:#46a302;--primary-ink:#ffffff;
  --blue:#1cb0f6;--blue-dk:#1899d6;--gold:#ffc800;--gold-dk:#e6a800;--bad:#ff4b4b;--bad-dk:#ea2b2b;
  --shadow:0 4px 0 var(--line);
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 Nunito,system-ui,sans-serif}
main{max-width:480px;margin:0 auto;padding:16px;min-height:100vh;display:flex;flex-direction:column}
.card{background:var(--card);border:2px solid var(--line);border-radius:20px;padding:24px;flex:1;display:flex;flex-direction:column;box-shadow:0 2px 0 var(--line)}
h1{font-size:1.5rem;font-weight:900;margin:0 0 4px;letter-spacing:-.02em}
h2{font-size:1.3rem;font-weight:800;margin:0 0 8px}
p{margin:0 0 12px}
.center{text-align:center}
.muted{color:var(--muted);font-size:.9em}
.err{color:var(--bad-dk);font-weight:700}
img.puzzle{max-width:100%;background:#fff;border:2px solid var(--line);border-radius:14px;display:block;margin:4px auto 14px;animation:pop .35s ease}
input,select{font:inherit;font-weight:700;width:100%;padding:12px 14px;margin:6px 0 14px;border-radius:14px;border:2px solid var(--line);background:#fff;color:var(--fg)}
input:focus,select:focus{outline:none;border-color:var(--blue)}
label{font-weight:800;font-size:.85em;text-transform:uppercase;letter-spacing:.03em;color:var(--muted)}
button{font:inherit;font-weight:800;cursor:pointer;border:none;border-radius:16px;padding:14px 20px;width:100%;
  transition:transform .05s;-webkit-tap-highlight-color:transparent}
button:disabled{opacity:.5;cursor:default}
button.primary{background:var(--primary);color:var(--primary-ink);box-shadow:0 4px 0 var(--primary-dk)}
button.primary:active:not(:disabled){transform:translateY(4px);box-shadow:0 0 0 var(--primary-dk)}
button.ghost{background:transparent;color:var(--blue);box-shadow:none;margin-top:4px}
button.opt{background:#fff;color:var(--fg);border:2px solid var(--line);box-shadow:0 3px 0 var(--line);text-align:left;margin-bottom:10px}
button.opt:active{transform:translateY(3px);box-shadow:none}
.spacer{flex:1}
.bar{height:16px;background:var(--line);border-radius:10px;margin:2px 0 18px;overflow:hidden}
.bar>i{display:block;height:100%;background:var(--primary);border-radius:10px;transition:width .4s ease}
.toprow{display:flex;align-items:center;gap:10px;margin-bottom:4px}
.streak{display:flex;align-items:center;gap:4px;font-weight:900;color:var(--gold-dk);font-size:1.05em}
.streak .flame{display:inline-block;animation:pop .3s ease}
.puzno{color:var(--muted);font-weight:800;font-size:.85em}
.ring{width:150px;height:150px;border-radius:50%;margin:8px auto 10px;display:flex;align-items:center;justify-content:center;
  background:conic-gradient(var(--primary) calc(var(--pct,0) * 1%), var(--line) 0);animation:ringin 1s ease}
.ring>div{width:118px;height:118px;border-radius:50%;background:var(--card);display:flex;flex-direction:column;align-items:center;justify-content:center}
.ring .num{font-size:2.1rem;font-weight:900}
.ring .den{color:var(--muted);font-weight:700;font-size:.85em}
.badge{display:inline-block;padding:4px 12px;border-radius:999px;font-weight:800;font-size:.8em;background:#fff6da;color:var(--gold-dk);margin:0 auto 10px}
.lbrow{display:flex;align-items:center;gap:10px;padding:10px 8px;border-radius:12px;border-bottom:1px solid var(--line)}
.lbrow.me{background:#eef9e4;border:2px solid var(--primary);border-radius:14px}
.lbrank{width:28px;text-align:center;font-weight:900;color:var(--muted)}
.lbname{flex:1;font-weight:800;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.lbscore{font-weight:900;color:var(--primary-dk)}
.spin{width:38px;height:38px;border-radius:50%;border:5px solid var(--line);border-top-color:var(--primary);
  margin:20px auto;animation:spin .8s linear infinite}
.confetti{position:fixed;top:-10px;width:8px;height:14px;border-radius:2px;animation:fall linear forwards;z-index:50}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes pop{0%{transform:scale(.6);opacity:0}70%{transform:scale(1.12)}100%{transform:scale(1);opacity:1}}
@keyframes ringin{0%{opacity:0;transform:scale(.8)}100%{opacity:1;transform:scale(1)}}
@keyframes fall{to{transform:translateY(100vh) rotate(360deg);opacity:0}}
@keyframes slidein{0%{opacity:0;transform:translateY(10px)}100%{opacity:1;transform:translateY(0)}}
#screen{animation:slidein .25s ease}
.emoji{font-size:2.6rem;text-align:center;margin-bottom:6px}
</style></head><body><main>
<div class="card"><div id="screen"></div></div>
</main>
<script>
const ITEMS = __ITEMS__;
const SB_URL = "__SB_URL__", SB_KEY = "__SB_KEY__";
const KEY = "thirdangle-webstudy-v2";
const BG_OPTS = ["Engineering student", "Other student", "Working engineer", "Other"];
let st = {};
try { st = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch(e) {}
st.screen = st.screen || "landing";
st.answers = st.answers || {}; st.i = st.i || 0; st.streak = st.streak || 0;
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch(e) {} };
const screenEl = document.getElementById("screen");
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const H = {apikey: SB_KEY, Authorization: "Bearer " + SB_KEY, "Content-Type": "application/json"};
const emailOk = e => /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(e);

async function rpc(name, body){
  const r = await fetch(SB_URL + "/rest/v1/rpc/" + name, {method:"POST", headers:H, body: JSON.stringify(body)});
  if(!r.ok) throw new Error("HTTP " + r.status);
  return await r.json();
}
function setScreen(s){ st.screen = s; save(); render(); }
function confetti(){
  const colors = ["#58cc02","#1cb0f6","#ffc800","#ff4b4b","#ce82ff"];
  for(let i = 0; i < 26; i++){
    const d = document.createElement("div");
    d.className = "confetti";
    d.style.left = Math.random() * 100 + "vw";
    d.style.background = colors[i % colors.length];
    d.style.animationDuration = (1.4 + Math.random() * 1.1) + "s";
    d.style.transform = "rotate(" + (Math.random() * 360) + "deg)";
    document.body.appendChild(d);
    setTimeout(() => d.remove(), 2800);
  }
}
function countUp(el, to, ms){
  const t0 = performance.now();
  function step(now){
    const p = Math.min(1, (now - t0) / ms);
    el.textContent = Math.round(p * to);
    if(p < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

const startedMidQuiz = (st.screen === "quiz" || st.screen === "submitting");
let resumeShown = false;
let t0 = 0;

function render(){
  if(st.screen === "landing") return renderLanding();
  if(st.screen === "email") return renderEmail();
  if(st.screen === "name") return renderName();
  if(startedMidQuiz && !resumeShown && (st.screen === "quiz" || st.screen === "submitting")){
    resumeShown = true; return renderWelcomeBack();
  }
  if(st.screen === "quiz") return renderQuiz();
  if(st.screen === "submitting") return doSubmit();
  if(st.screen === "results") return renderResults();
  if(st.screen === "leaderboard") return renderLeaderboard();
  renderLanding();
}

function renderLanding(){
  screenEl.innerHTML = `
    <div class="emoji">📏</div>
    <h1 class="center">Third Angle</h1>
    <p class="center muted">Can you out-read an AI? ${ITEMS.length} quick cube-drawing puzzles. About 15 minutes.
      No tools, just your eyes.</p>
    <div class="spacer"></div>
    <button class="primary" id="go">Let's play 🚀</button>
    <p class="muted center" style="margin-top:14px">We only store your name, email, answers and time per puzzle,
      for a hackathon study on how well AI reads engineering drawings. One play per email.</p>`;
  document.getElementById("go").onclick = () => setScreen("email");
}

function renderEmail(){
  screenEl.innerHTML = `
    <h2>What's your email?</h2>
    <p class="muted">So we can make sure everyone only plays once -- and so you can find your score again later.</p>
    <label for="em">Email</label><input id="em" type="email" autocomplete="email" placeholder="you@example.com">
    <p class="err" id="msg"></p>
    <div class="spacer"></div>
    <button class="primary" id="go">Continue</button>`;
  const em = document.getElementById("em"), msg = document.getElementById("msg"), go = document.getElementById("go");
  em.focus();
  go.onclick = async () => {
    const email = em.value.trim().toLowerCase();
    if(!emailOk(email)){ msg.textContent = "Please enter a valid email."; return; }
    go.disabled = true; msg.textContent = "Checking...";
    try {
      const already = await rpc("thirdangle_has_submitted", {p_email: email});
      if(already){
        st.email = email; st.screen = "results"; st.score = null; save();
        msg.textContent = ""; render(); return;
      }
    } catch(e){ msg.textContent = "Could not reach the server. Check your connection and try again."; go.disabled = false; return; }
    st.email = email; setScreen("name");
  };
  em.onkeydown = e => { if(e.key === "Enter") go.onclick(); };
}

function renderName(){
  screenEl.innerHTML = `
    <h2>Nice! What should we call you?</h2>
    <p class="muted">Your name appears on the leaderboard.</p>
    <label for="nm">Name</label><input id="nm" autocomplete="name" placeholder="Your name">
    <label for="bg">Background (optional)</label>
    <select id="bg"><option value="">Choose one</option>${BG_OPTS.map(o => `<option>${o}</option>`).join("")}</select>
    <p class="err" id="msg"></p>
    <div class="spacer"></div>
    <button class="primary" id="go">Start the puzzles 🎮</button>`;
  const nm = document.getElementById("nm"), bg = document.getElementById("bg"), msg = document.getElementById("msg");
  nm.focus();
  document.getElementById("go").onclick = () => {
    const name = nm.value.trim();
    if(!name){ msg.textContent = "Please enter a name."; return; }
    st.name = name; st.background = bg.value || null;
    st.i = 0; st.answers = {}; st.streak = 0; st.started = new Date().toISOString();
    setScreen("quiz");
  };
}

function renderWelcomeBack(){
  screenEl.innerHTML = `
    <div class="emoji">👋</div>
    <h2 class="center">Welcome back!</h2>
    <p class="center muted">You were on puzzle ${Math.min(st.i + 1, ITEMS.length)} of ${ITEMS.length}. Pick up right where you left off.</p>
    <div class="spacer"></div>
    <button class="primary" id="go">Continue</button>`;
  document.getElementById("go").onclick = () => render();
}

function renderQuiz(){
  if(st.i >= ITEMS.length){ setScreen("submitting"); return; }
  const it = ITEMS[st.i];
  const opts = it.answer_type === "int"
    ? `<input id="num" type="number" min="1" inputmode="numeric"><button class="primary" id="ok">Next</button>`
    : it.options.map(o => `<button class="opt" data-v="${esc(o)}">${esc(o)}</button>`).join("");
  screenEl.innerHTML = `
    <div class="bar"><i style="width:${Math.round(100 * st.i / ITEMS.length)}%"></i></div>
    <div class="toprow"><span class="puzno">Puzzle ${st.i + 1} / ${ITEMS.length}</span>
      <span class="spacer"></span>
      <span class="streak"><span class="flame">🔥</span>${st.streak}</span></div>
    <img class="puzzle" src="${it.image}" alt="drawing for puzzle ${st.i + 1}">
    <p>${esc(it.question)}</p><div>${opts}</div>`;
  t0 = performance.now();
  const record = v => {
    const seconds = Math.round((performance.now() - t0) / 100) / 10;
    st.answers[it.id] = {answer: String(v), seconds};
    st.streak = seconds < 20 ? st.streak + 1 : 1;
    st.i++; save(); render();
  };
  screenEl.querySelectorAll(".opt").forEach(b => b.onclick = () => record(b.dataset.v));
  const ok = document.getElementById("ok");
  if(ok){ const n = document.getElementById("num"); ok.onclick = () => { if(n.value) record(n.value); }; n.focus();
    n.onkeydown = e => { if(e.key === "Enter" && n.value) record(n.value); }; }
}

async function doSubmit(){
  screenEl.innerHTML = `<div class="spin"></div><p class="center muted">Crunching your results...</p>`;
  const row = {name: st.name, email: st.email, background: st.background || null, answers: st.answers,
               meta: {started: st.started, finished: new Date().toISOString(), ua: navigator.userAgent, items: ITEMS.length}};
  try {
    const r = await fetch(SB_URL + "/rest/v1/thirdangle_responses", {method:"POST", headers: {...H, Prefer: "return=minimal"}, body: JSON.stringify(row)});
    if(!r.ok && r.status !== 409) throw new Error("HTTP " + r.status);
    const score = await rpc("thirdangle_score_submission", {p_email: st.email});
    st.score = score; st.screen = "results"; save(); render();
  } catch(e){
    screenEl.innerHTML = `<p class="err">Could not save (${esc(e.message)}). Your answers are kept in this browser.</p>
      <button class="primary" id="retry">Try again</button>`;
    document.getElementById("retry").onclick = () => render();
  }
}

async function renderResults(){
  if(!st.score){
    screenEl.innerHTML = `<div class="spin"></div><p class="center muted">Fetching your score...</p>`;
    try { st.score = await rpc("thirdangle_score_submission", {p_email: st.email}); save(); }
    catch(e){ screenEl.innerHTML = `<p class="err">Could not load your score. ${esc(e.message)}</p>
      <button class="primary" id="retry">Retry</button>`; document.getElementById("retry").onclick = renderResults; return; }
  }
  const sc = st.score || {correct: 0, total: ITEMS.length};
  const pct = sc.total ? Math.round(100 * sc.correct / sc.total) : 0;
  const tier = pct >= 85 ? ["🏆 Outstanding!", "You read drawings better than most AI models we've tested."]
    : pct >= 60 ? ["🎉 Nice work!", "Solid spatial reasoning -- you beat plenty of frontier models on this."]
    : pct >= 35 ? ["👍 Good effort!", "These puzzles are hard even for AI. Thanks for playing."]
    : ["✨ Thanks for playing!", "Every response helps us understand how AI compares to people."];
  screenEl.innerHTML = `
    <h2 class="center">Your score</h2>
    <div class="ring" style="--pct:${pct}"><div><span class="num" id="n">0</span><span class="den">/ ${sc.total}</span></div></div>
    <p class="badge center" style="display:block;width:fit-content">${pct}% correct</p>
    <h2 class="center" style="margin-top:4px">${tier[0]}</h2>
    <p class="center muted">${tier[1]}</p>
    <div class="spacer"></div>
    <button class="primary" id="lb">See the leaderboard 🏅</button>`;
  countUp(document.getElementById("n"), sc.correct, 900);
  if(pct >= 35) confetti();
  document.getElementById("lb").onclick = () => setScreen("leaderboard");
}

async function renderLeaderboard(){
  screenEl.innerHTML = `<div class="spin"></div><p class="center muted">Loading leaderboard...</p>`;
  let rows = [];
  try { rows = await rpc("thirdangle_leaderboard", {p_email: st.email, p_limit: 20}); }
  catch(e){ screenEl.innerHTML = `<p class="err">Could not load the leaderboard. ${esc(e.message)}</p>
    <button class="primary" id="retry">Retry</button>`; document.getElementById("retry").onclick = renderLeaderboard; return; }
  const medal = i => i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : (i + 1);
  const list = rows.map((r, i) => `<div class="lbrow${r.is_me ? " me" : ""}">
      <span class="lbrank">${medal(i)}</span><span class="lbname">${esc(r.name)}${r.is_me ? " (you)" : ""}</span>
      <span class="lbscore">${r.correct}/${r.total}</span></div>`).join("");
  screenEl.innerHTML = `
    <h2 class="center">Leaderboard 🏅</h2>
    <div style="overflow:auto;flex:1">${list || '<p class="muted center">No scores yet -- you might be first!</p>'}</div>
    <div class="spacer"></div>
    <p class="muted center">Thanks for playing! Each person plays once, so this is where you'll stay.</p>`;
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
