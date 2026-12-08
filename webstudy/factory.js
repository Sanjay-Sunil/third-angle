/* Factory + Failure-gallery tabs. The factory calls the live Third Angle API (a Render web service running
   the repo's own Python pipeline); ?api=http://localhost:7860 points it at a local copy instead. */
const API = (new URLSearchParams(location.search).get("api") || "https://third-angle-factory.onrender.com").replace(/\/$/, "");
document.getElementById("apidocs").href = API + "/api/docs";

const FAMILIES = {
  boltcircle: ["Bolt circle — count the holes", "Count 61–140 bolt holes or gear teeth on a flange drawing. Certified by the generator's count and an independent pixel recount."],
  routing:    ["Pipe routing — trace a pipe", "Follow one pipe through a dense layout of 10–16 crossing pipes. Certified by walking the generated geometry, and every crossing is checked for ambiguity."],
  spot:       ["Spot the drafting error", "Two three-view drawings; one view was mis-copied. Certified by rendering both parts and diffing the views."],
  scale:      ["Scale reading — measure off the drawing", "Read an undimensioned length from a to-scale drawing; options are only 2–8% apart. Certified by re-measuring the rendered geometry."],
  impossible: ["Impossible figure", "Could this cube arrangement exist in 3D? Certified by searching for an occlusion cycle / a valid depth order."],
  mirror:     ["Mirror or rotation", "Is part B the same part turned, or its mirror image? Two independent solvers (canonical form and determinant) must agree."],
  match:      ["Match drawing to part", "Pick the isometric part that matches a third-angle drawing. Distractors are proven to draw differently and not to be rotations."],
  count:      ["Count hidden cubes", "How many cubes are in the part shown in three views? CP-SAT proves the minimum and maximum consistent count are equal."],
  section:    ["Section view", "Which drawing is the section A–A? CP-SAT proves the part, and so the section, is forced by the views."],
  assembly:   ["Assembly fit", "Which piece completes the block? Exhaustive search proves exactly one option fits."],
};
const CERT_WHY = {
  generator_count: "count the generator placed", pixel_recount: "independent recount from the rendered pixels",
  cpsat_min: "fewest cubes any part matching the views can have (CP-SAT)", cpsat_max: "most cubes any matching part can have (CP-SAT)",
  forced: "min = max, so the drawing forces one answer", chiral: "the part differs from its mirror image",
  solver_canonical: "solver 1: canonical-form comparison", solver_determinant: "solver 2: orientation-determinant test",
  all_cubes_visible: "no cube is fully hidden in the picture", distractors_draw_differently: "every wrong option draws differently",
  distractors_not_rotations: "no wrong option is a rotation of the answer", options_visually_distinct: "options are visibly different",
  min_raster_diff_px: "smallest pixel difference between options", section_forced_cpsat: "CP-SAT proves the section is forced by the views",
  distractors_distinct: "wrong sections are all different", answer_fits_exhaustive: "exhaustive search: the answer piece fits",
  distractors_cannot_fit: "exhaustive search: no wrong piece fits", geometry_unambiguous: "no crossing or near-touch is ambiguous",
  walk_outlet: "outlet reached by walking the pipe geometry", differing_views: "views that differ after rendering both parts",
  generator_mm: "length the generator drew", remeasured_mm: "length re-measured from the geometry", option_mm: "length of the answer option",
  min_distractor_gap: "smallest relative gap to a wrong option", occlusion_cycle: "cubes that occlude each other in a cycle",
  depth_order_exists: "a consistent front-to-back order exists",
};
const MODEL_HEX = { "claude:opus": "#1899D6", "agy:gemini-4-hydrogen-medium": "#46A302", "codex:gpt-6-luna": "#A259E6" };
const $ = id => document.getElementById(id);
const rnd = () => Math.floor(Math.random() * 1e6) + 1;
let FAMSTATS = null, current = null, apiUp = false;

/* ---------- lightbox ---------- */
const lb = $("lightbox");
document.addEventListener("click", e => {
  if (e.target.classList && e.target.classList.contains("zoomable")) { lb.querySelector("img").src = e.target.src; lb.style.display = "flex"; }
});
lb.onclick = () => { lb.style.display = "none"; };

/* ---------- API with wake-up handling (free Spaces sleep when idle) ---------- */
async function api(path, params, timeoutMs = 120000){
  const ctl = new AbortController(); const t = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const r = await fetch(`${API}${path}?${new URLSearchParams(params)}`, { signal: ctl.signal });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.detail || `HTTP ${r.status}`);
    return j;
  } finally { clearTimeout(t); }
}
async function wake(){
  const st = $("apistatus"); const t0 = Date.now();
  for (let i = 0; i < 40; i++){
    try { await api("/api/health", {}, 8000); apiUp = true;
      st.innerHTML = `<span style="color:var(--good)">●</span> Factory online — ${API.replace("https://", "")}`; return true;
    } catch(e){
      const s = Math.round((Date.now() - t0) / 1000);
      st.innerHTML = `<span class="spin"></span>Waking the factory server (free hosting sleeps when idle; usually under a minute)… ${s}s`;
      await new Promise(r => setTimeout(r, 3000));
    }
  }
  st.innerHTML = `<span class="err">Factory server unreachable right now.</span> The gallery, leaderboard and run-a-model tabs still work; the same pipeline runs locally with <code>docker run --rm thirdangle</code>.`;
  return false;
}

/* ---------- controls ---------- */
const famSel = $("f-family");
famSel.innerHTML = Object.entries(FAMILIES).map(([k, v]) => `<option value="${k}">${v[0]}</option>`).join("");
const setDesc = () => { $("f-desc").textContent = FAMILIES[famSel.value][1]; };
famSel.onchange = setDesc;
let level = 2, batchLevels = "2";
document.querySelectorAll("#f-level button").forEach(b => b.onclick = () => {
  level = +b.dataset.l; document.querySelectorAll("#f-level button").forEach(x => x.classList.toggle("sel", x === b)); });
document.querySelectorAll("#b-per button").forEach(b => b.onclick = () => {
  batchLevels = b.dataset.lv; document.querySelectorAll("#b-per button").forEach(x => x.classList.toggle("sel", x === b)); });
$("f-dice").onclick = () => { $("f-seed").value = rnd(); };
$("b-dice").onclick = () => { $("b-seed").value = rnd(); };

// deep link: #factory?family=routing&level=3&seed=42&medium=photo
const hashQ = new URLSearchParams((location.hash.split("?")[1]) || "");
if (FAMILIES[hashQ.get("family")]) famSel.value = hashQ.get("family");
if (["1","2","3","4"].includes(hashQ.get("level"))) document.querySelector(`#f-level button[data-l="${hashQ.get("level")}"]`).click();
if (["clean","photocopy","photo"].includes(hashQ.get("medium"))) $("f-medium").value = hashQ.get("medium");
$("f-seed").value = /^\d+$/.test(hashQ.get("seed") || "") ? hashQ.get("seed") : rnd();
$("b-seed").value = rnd();
setDesc();

/* ---------- 01 generate ---------- */
$("f-gen").onclick = generate;
async function generate(){
  const btn = $("f-gen"), st = $("f-status");
  if (!/^\d+$/.test($("f-seed").value)) $("f-seed").value = rnd();
  const params = { family: famSel.value, level, seed: $("f-seed").value, medium: $("f-medium").value };
  btn.disabled = true; st.innerHTML = `<span class="spin"></span>${apiUp ? "Generating, rendering and certifying…" : "Waiting for the factory server…"}`;
  try {
    if (!apiUp && !(await wake())) throw new Error("factory server unreachable");
    const t0 = performance.now();
    const d = await api("/api/generate", params);
    current = { ...d, params };
    renderItem(d, Math.round(performance.now() - t0));
    st.textContent = "";
    $("f-faults").innerHTML = "";
  } catch(e){ st.innerHTML = `<span class="err">${esc(e.message)}</span>`; }
  btn.disabled = false;
}

function renderItem(d, ms){
  const it = d.item;
  $("f-out").style.display = "block"; $("f-faultcard").style.display = "block";
  $("f-img").src = "data:image/png;base64," + it.image_png_b64;
  $("f-meta").innerHTML = `${esc(it.id)} · seed ${it.seed} · ${esc(it.dials.medium || "clean")}<br>sha256 ${it.image_sha256}`;
  $("f-q").textContent = it.question;
  const opts = $("f-opts"); opts.innerHTML = ""; $("f-ans").style.display = "none"; $("f-int").value = "";
  let pick = null;
  const choice = it.options && it.options.length;
  $("f-intwrap").style.display = choice ? "none" : "block";
  (it.options || []).forEach(o => {
    const b = document.createElement("button"); b.textContent = o;
    b.onclick = () => { pick = o; opts.querySelectorAll("button").forEach(x => x.classList.toggle("pick", x === b)); };
    opts.appendChild(b);
  });
  $("f-reveal").onclick = () => {
    const yours = choice ? pick : ($("f-int").value.trim() || null);
    opts.querySelectorAll("button").forEach(x => {
      x.classList.toggle("gold", x.textContent === it.answer);
      x.classList.toggle("wrongpick", x.textContent === yours && yours !== it.answer);
    });
    const verdict = yours === null ? "" : (String(yours) === it.answer
      ? `<div style="color:var(--good);font-weight:600">You got it right.</div>`
      : `<div style="color:var(--bad);font-weight:600">You said ${esc(yours)} — not quite.</div>`);
    $("f-ans").innerHTML = `<div class="muted">Certified answer</div><div class="answer">${esc(it.answer)}</div>${verdict}
      <div class="muted" style="margin-top:4px">Computed from the geometry that drew the picture, then re-derived independently (see the certificate below). No model was asked.</div>`;
    $("f-ans").style.display = "block";
    $("f-cert").classList.remove("hidden");
  };
  $("f-gates").innerHTML = d.gates.map(g => `<li><span class="tick ${g.passed ? "ok" : "no"}">${g.passed ? "✓ PASS" : "✗ FAIL"}</span>
    <span><b>${g.gate}</b> ${esc(g.what)}${g.detail ? `<br><span class="err">${esc(g.detail)}</span>` : ""}</span></li>`).join("");
  $("f-timing").innerHTML = `Generated in ${d.timing.generate_s}s, gates in ${d.timing.gates_s}s (round trip ${ms} ms). <b>Model calls: 0.</b>`;
  $("f-cert").classList.add("hidden");
  $("f-cert").innerHTML = `<p class="muted certnote">Hidden until you reveal the answer — it gives it away.</p><table class="cert"><tbody>${Object.entries(it.certificate).map(([k, v]) =>
    `<tr><td>${esc(k)}</td><td>${esc(JSON.stringify(v))}</td></tr><tr><td colspan="2" class="why">${esc(CERT_WHY[k] || "")}</td></tr>`).join("")}</tbody></table>`;
  renderModelBars(it.family);
}

async function renderModelBars(fam){
  const el = $("f-models");
  try { FAMSTATS = FAMSTATS || await (await fetch("factory_data/family_stats.json")).json(); } catch(e){ el.textContent = "—"; return; }
  const rows = FAMSTATS[fam] || [];
  if (!rows.length){ el.innerHTML = `<p class="muted">No recorded runs for this family.</p>`; return; }
  el.innerHTML = rows.map(r => { const p = r.correct / r.n;
    return `<div class="mbar"><span>${esc(r.label)}</span><span class="t"><i style="width:${(p*100).toFixed(1)}%;background:${MODEL_HEX[r.model]}"></i></span>
      <span class="v">${r.correct}/${r.n}</span></div>`; }).join("") +
    `<p class="muted" style="margin-top:6px">Frozen ${esc(rows[0].set)} set, certified items like this one, every call tool-use-checked.${
      rows[0].set !== "v4" ? " Gemini's runs on this family predate the tool-use check and are left out." : ""}</p>`;
}

$("f-link").onclick = async () => {
  if (!current) return;
  const p = current.params;
  const url = `${location.origin}${location.pathname}#factory?family=${p.family}&level=${p.level}&seed=${current.item.seed}&medium=${p.medium}`;
  try { await navigator.clipboard.writeText(url); $("f-link").textContent = "Link copied ✓"; }
  catch(e){ $("f-link").textContent = "Copy failed — use the address bar"; history.replaceState(null, "", url); }
  setTimeout(() => { $("f-link").textContent = "Copy link to this exact task"; }, 2500);
};
$("f-json").onclick = () => {
  if (!current) return;
  const { image_png_b64, ...rest } = current.item;
  const blob = new Blob([JSON.stringify({ ...rest, gates: current.gates }, null, 1)], { type: "application/json" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${rest.id}-seed${rest.seed}.json`; a.click();
};

/* ---------- 02 faults ---------- */
const KIND = { wrong_answer: "Wrong answer key", swapped_image: "Swapped image", tampered_certificate: "Tampered certificate" };
$("f-fault").onclick = async () => {
  if (!current) return;
  const btn = $("f-fault"); btn.disabled = true;
  $("f-faults").innerHTML = `<p class="statusline"><span class="spin"></span>Corrupting three copies and re-running the gates…</p>`;
  try {
    const p = current.params;
    const d = await api("/api/faults", { family: p.family, level: p.level, seed: current.item.seed, medium: p.medium });
    $("f-faults").innerHTML = `<div class="banner ${d.caught === d.total ? "good" : "bad"}">${d.caught} / ${d.total} corrupted copies rejected by the gates</div>
      <table><thead><tr><th>Corruption</th><th>What changed</th><th>Result</th></tr></thead><tbody>${d.faults.map(f =>
      `<tr><td class="name">${KIND[f.kind]}</td><td>${esc(f.change)}</td><td class="${f.caught ? "ok" : "bad"}">${f.caught
        ? "Rejected — " + esc(f.by[0]) : "NOT caught"}</td></tr>`).join("")}</tbody></table>
      <p class="muted" style="margin-top:8px">Across the frozen v4 set the same check catches 15 / 15 injected faults (<code>runs/gates_v4.json</code>).</p>`;
  } catch(e){ $("f-faults").innerHTML = `<p class="err">${esc(e.message)}</p>`; }
  btn.disabled = false;
};

/* ---------- 03 batch ---------- */
$("b-run").onclick = async () => {
  const btn = $("b-run"), st = $("b-status");
  if (!/^\d+$/.test($("b-seed").value)) $("b-seed").value = rnd();
  const seed = $("b-seed").value, nlev = batchLevels.split(",").length, n = 10 * nlev;
  btn.disabled = true; $("b-out").style.display = "none";
  const t0 = Date.now();
  const tick = setInterval(() => { st.innerHTML = `<span class="spin"></span>Building ${n} items across 10 families × ${nlev} level${nlev > 1 ? "s" : ""}, then gating every one… ${Math.round((Date.now()-t0)/1000)}s`; }, 500);
  try {
    if (!apiUp && !(await wake())) throw new Error("factory server unreachable");
    const d = await api("/api/batch", { seed, per_level: 1, levels: batchLevels }, 300000);
    clearInterval(tick); st.textContent = "";
    $("b-stats").innerHTML = [
      [`${d.passed}/${d.n}`, "Items passed G1–G3"], [d.identical_images, "Duplicate images"],
      [d.timing.items_per_min, "Items / minute (free tier)"], ["0 · $0", "Model calls · cost"],
    ].map(([b, l]) => `<div class="stattile"><div class="big">${b}</div><div class="lbl">${l}</div></div>`).join("");
    $("b-dsfail").innerHTML = d.dataset_failures.length
      ? `<div class="banner bad">Dataset gates: ${d.dataset_failures.map(esc).join("; ")}</div>`
      : `<div class="banner good">Dataset gates passed: no duplicate images (answer balance is checked on full-size sets, e.g. the frozen v4). Master seed ${d.seed} rebuilds this exact set.</div>`;
    $("b-zip").href = `${API}/api/download?${new URLSearchParams({ seed: d.seed, per_level: 1, levels: batchLevels })}`;
    $("b-thumbs").innerHTML = d.items.map(t => `<div class="thumb" title="${esc(t.id)} — answer ${esc(t.answer)}">
      <img class="zoomable" src="data:image/png;base64,${t.image_png_b64}" alt="${esc(t.id)}"><span class="${t.passed ? "ok" : "no"}">${t.passed ? "✓" : "✗"}</span>
      <div class="cap">${esc(t.family)} L${t.level} · ${esc(t.answer)}</div></div>`).join("");
    $("b-out").style.display = "block";
  } catch(e){ clearInterval(tick); st.innerHTML = `<span class="err">${esc(e.message)}</span>`; }
  btn.disabled = false;
};

/* ---------- failure gallery ---------- */
let galleryLoaded = false;
async function loadGallery(){
  if (galleryLoaded) return; galleryLoaded = true;
  const el = $("g-list");
  let g;
  try { g = await (await fetch("factory_data/gallery.json")).json(); } catch(e){ el.innerHTML = `<p class="err">Could not load the gallery.</p>`; return; }
  el.innerHTML = g.map(x => `<div class="gcard">
    <div class="drawing"><img class="zoomable" src="${x.image}" alt="${esc(x.id)}" loading="lazy"></div>
    <div>
      <div><span class="pill">${esc(FAMILIES[x.family] ? FAMILIES[x.family][0].split(" — ")[0] : x.family)}</span><span class="pill">L${x.level}</span><span class="pill">seed ${x.seed}</span></div>
      <p class="q" style="margin-top:8px">${esc(x.question)}</p>
      <table><thead><tr><th>Model</th><th>Said</th><th>Confidence</th></tr></thead><tbody>
        <tr><td class="name"><b>Certified answer</b></td><td class="ok">${esc(x.answer)}</td><td>proof ↓</td></tr>
        ${x.models.map(m => `<tr><td class="name">${esc(m.label)}</td><td class="${m.correct ? "ok" : "bad"}">${esc(m.pred ?? "—")}</td>
          <td class="${!m.correct && m.confidence >= 80 ? "conf-hi" : ""}">${m.confidence ?? "–"}%</td></tr>`).join("")}
      </tbody></table>
      <p class="meta">certificate ${esc(JSON.stringify(x.certificate))}</p>
      <p style="margin-top:6px;font-size:.85em"><a href="#factory?family=${x.family}&level=${x.level}" class="regen" data-f="${x.family}" data-l="${x.level}">Generate a fresh one of these in the live factory →</a></p>
    </div></div>`).join("");
  el.querySelectorAll("a.regen").forEach(a => a.onclick = e => {
    e.preventDefault(); famSel.value = a.dataset.f; setDesc();
    document.querySelector(`#f-level button[data-l="${a.dataset.l}"]`).click(); $("f-seed").value = rnd();
    showView("factory"); history.replaceState(null, "", "#factory"); window.scrollTo(0, 0); generate();
  });
}

/* ---------- boot ---------- */
const startView = location.hash.slice(1).split("?")[0];
showView(startView || "factory");
wake().then(ok => { if (ok && (startView === "factory" || !startView)) generate(); });
