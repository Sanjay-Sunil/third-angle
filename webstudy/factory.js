/* Factory + Failure-gallery tabs. The factory calls the live Third Angle API (a Render web service running
   the repo's own Python pipeline, space/app.py); ?api=http://localhost:7860 points it at a local copy. */
const API = (new URLSearchParams(location.search).get("api") || "https://third-angle-factory.onrender.com").replace(/\/$/, "");
document.getElementById("apidocs").href = API + "/api/docs";

const FAMILIES = {
  boltcircle: ["Bolt circle — count the holes", "Count 61–140 bolt holes on a flange drawing. Proved by the generator's count and an independent recount from the pixels."],
  routing:    ["Pipe routing — trace a pipe", "Follow one pipe through 10–16 crossing pipes. Proved by walking the drawn geometry; every crossing is checked for ambiguity."],
  spot:       ["Spot the drafting error", "One of the three flat views is drawn wrong. Proved by rendering the true part and comparing every view."],
  scale:      ["Scale reading — measure off the drawing", "Measure an unlabelled length on a to-scale drawing; options are only 2–8% apart. Proved by re-measuring the geometry."],
  impossible: ["Impossible figure — could it exist?", "Could this cube arrangement exist in 3D? Proved by searching for a cycle in which cube hides which."],
  mirror:     ["Mirror or rotation", "Is part B the same part turned, or its mirror image? Two independent solvers must agree."],
  match:      ["Match drawing to part", "Pick the 3D part that matches a three-view drawing. Wrong options are proved to look different and not be rotations."],
  count:      ["Count hidden cubes", "How many cubes make up the part shown in three views? A constraint solver proves only one count fits."],
  section:    ["Section view", "Which picture is the slice along line A–A? A constraint solver proves the views force one part, so one slice."],
  assembly:   ["Assembly fit", "Which piece completes the block? Exhaustive search proves exactly one piece fits."],
  depth:      ["Depth order — which post is nearest?", "Posts on a checkered floor where size and floor position disagree. Proved by reading the post bases back from the pixels and converting them to depth."],
  shadow:     ["Shadow match — which shadow is right?", "Which picture shows the shadow a stack of cubes casts (sun 45° up, direction on the arrow)? Proved by two independent shadow solvers and two pixel readers."],
  laser:      ["Laser and mirrors — where does the beam exit?", "Follow a laser bouncing off diagonal mirrors to a lettered port. Proved by three independent traces: grid, exact geometry and a read of the drawn mirrors."],
  rowshift:   ["Row shift — which pictures could result?", "Every row of a pixel picture was slid sideways with wrap-around. Select all pictures that could be the result. Proved by two solvers and a pixel re-read."],
  uniqueshape:["Unique shapes — how many different?", "Count the different shapes on a sheet where copies are only turned, never flipped. Proved by a recount from the pixels by best-rotation overlap."],
};
const CAPTIONS = {
  boltcircle: "What am I looking at? A flange seen from the front. Count the small holes on the ring the question names. Hard for AI: big counts pull models toward round numbers.",
  routing: "What am I looking at? A piping layout. Start at the named inlet on the left and follow that one pipe — crossings don't connect — to its outlet on the right.",
  spot: "What am I looking at? Flat views of a part made of cubes (front, top, side), shown next to a 3D picture or a second copy of the drawing. Exactly one view is drawn wrong. Which one?",
  scale: "What am I looking at? A shaft drawn exactly to scale. One length is given; measure the '?' by proportion.",
  impossible: "What am I looking at? Floating cubes. Where two overlap, the one drawn on top is nearer. Could a real arrangement look like this?",
  mirror: "What am I looking at? Two parts built from cubes. Is B the same part turned around, or its mirror image (like a left and right hand)?",
  match: "What am I looking at? Top: three flat views of a part. Bottom: four 3D pictures. Which picture is that part?",
  count: "What am I looking at? Three flat views (front, top, side) of a part made of cubes. Dashed lines are hidden edges. How many cubes?",
  section: "What am I looking at? Three flat views with a cutting line A–A. Which picture shows the part sliced along that line?",
  assembly: "What am I looking at? A given piece and four candidates. Exactly one joins it to make a solid block.",
  depth: "What am I looking at? Lettered posts standing on a checkered floor. Posts that look big may be tall and far away: use where each post meets the floor.",
  shadow: "What am I looking at? A stack of cubes (scene) and lettered copies with a candidate shadow on the ground. The red arrow gives the direction shadows fall; the sun is 45° above the horizon.",
  laser: "What am I looking at? A top view of an optical bench. A laser enters from the arrow and reflects off diagonal mirrors. Which lettered port does it leave by?",
  rowshift: "What am I looking at? An original pixel picture and lettered candidates. A candidate is possible if every row is the original row slid left or right with wrap-around. Select every possible one.",
  uniqueshape: "What am I looking at? A sheet of outlined blobs. Some are the same shape turned to another angle. No shape has been flipped over. How many different shapes?",
};
const CERT_WHY = {
  generator_count: "count the generator placed", pixel_recount: "independent recount from the rendered pixels",
  cpsat_min: "fewest cubes any matching part can have (CP-SAT)", cpsat_max: "most cubes any matching part can have (CP-SAT)",
  forced: "min = max, so the drawing forces one answer", chiral: "the part differs from its mirror image",
  solver_canonical: "solver 1: canonical-form comparison", solver_determinant: "solver 2: orientation-determinant test",
  all_cubes_visible: "no cube is fully hidden in the picture", distractors_draw_differently: "every wrong option draws differently",
  distractors_not_rotations: "no wrong option is a rotation of the answer", options_visually_distinct: "options are visibly different",
  min_raster_diff_px: "smallest pixel difference between options", section_forced_cpsat: "CP-SAT proves the section is forced by the views",
  distractors_distinct: "wrong sections are all different", answer_fits_exhaustive: "exhaustive search: the answer piece fits",
  distractors_cannot_fit: "exhaustive search: no wrong piece fits", geometry_unambiguous: "no crossing or near-touch is ambiguous",
  walk_outlet: "outlet reached by walking the pipe geometry", differing_views: "views that differ after rendering both parts",
  generator_mm: "length the generator drew", remeasured_mm: "length recomputed from the generator's coordinates", option_mm: "length of the answer option",
  min_distractor_gap: "smallest relative gap to a wrong option", occlusion_cycle: "cubes that hide each other in a cycle",
  depth_order_exists: "a consistent front-to-back order exists",
  generator_answer: "answer the generator built the scene for", pixel_answer: "answer re-read from the rendered pixels",
  size_cue_answer: "what \"bigger means closer\" would answer", size_cue_conflicts: "the size cue gives a different answer",
  pixel_depth_error_max: "largest depth error when re-read from pixels", pixel_order_matches: "pixel depth order equals the true order",
  min_depth_ratio: "smallest ratio between neighbouring depths", ask: "what was asked",
  pixel_answer_raymarch: "pixel reader 1: expected shadow by ray-march", pixel_answer_hull: "pixel reader 2: expected shadow by swept hulls",
  ground_solver_mismatch: "share of the shadow where the two solvers disagree", correct_iou: "overlap of the right panel with the true shadow",
  best_distractor_iou: "overlap of the closest wrong panel with the true shadow", min_visible_diff_px: "fewest pixels by which a wrong panel differs",
  distractor_kinds: "how each wrong panel was made",
  grid_exit: "port from the grid trace", geometric_exit: "port from the exact geometric trace", pixel_exit: "port read from the drawn mirrors",
  mirror_hits: "mirror bounces (grid trace)", geometric_hits: "mirror bounces (geometric trace)", straight_across_port: "port straight across, which is never the answer",
  decoys_off_path: "decoy mirrors are all off the beam path",
  valid_set: "pictures the generator made as valid", valid_set_pixels: "valid pictures found by re-reading the pixels",
  distractors_invalid_both_solvers: "both solvers reject every wrong picture", all_options_distinct: "all pictures are different", min_changed_rows: "fewest rows a wrong picture changes",
  generator_classes: "different shapes the generator drew", pixel_classes: "different shapes recounted from the pixels", shapes_drawn: "outlines drawn",
  shapes_found: "outlines found in the pixels", min_between_class_gap: "closest two different shapes", max_within_class_gap: "most a copy differs from its shape",
  no_mirror_pairs: "no shape is the mirror image of another",
};
function proofLine(fam, c){
  const v = k => esc(JSON.stringify(c[k]));
  switch(fam){
    case "boltcircle": return `the generator placed <b>${v("generator_count")}</b> holes · an independent pixel recount found <b>${v("pixel_recount")}</b> · they agree ✓`;
    case "count": return `CP-SAT: fewest possible cubes <b>${v("cpsat_min")}</b>, most possible <b>${v("cpsat_max")}</b> → only one count fits ✓`;
    case "routing": return `walking the drawn pipe geometry ends at outlet <b>${esc(c.walk_outlet)}</b>; no crossing is ambiguous ✓`;
    case "spot": return `rendering both parts, only the <b>${esc((c.differing_views || []).join(", "))}</b> view differs ✓`;
    case "scale": return `drawn <b>${v("generator_mm")} mm</b> · re-measured <b>${v("remeasured_mm")} mm</b> · nearest wrong option ${Math.round((c.min_distractor_gap || 0) * 100)}% away ✓`;
    case "impossible": return c.depth_order_exists ? "a consistent front-to-back order exists, so a real arrangement can look like this ✓"
      : `cubes ${esc(JSON.stringify(c.occlusion_cycle))} hide each other in a cycle, so no real arrangement can look like this ✓`;
    case "mirror": return `solver 1 (canonical form) says <b>${esc(String(c.solver_canonical))}</b> · solver 2 (determinant) says <b>${esc(String(c.solver_determinant))}</b> · they agree ✓`;
    case "match": return "every wrong picture draws differently and none is a rotation of the answer ✓";
    case "section": return "CP-SAT proves the three views force one part, so exactly one slice ✓";
    case "assembly": return "exhaustive search: the answer piece fits and no other piece can ✓";
    case "depth": return `generator <b>${esc(c.generator_answer)}</b> · re-read from the floor in the pixels <b>${esc(c.pixel_answer)}</b> · "bigger is closer" would say <b>${esc(c.size_cue_answer)}</b>, which is wrong ✓`;
    case "shadow": return `two shadow solvers agree · both pixel readers pick <b>${esc(c.pixel_answer_raymarch)}</b> · the right panel overlaps the true shadow ${Math.round((c.correct_iou || 0) * 100)}%, the closest wrong one ${Math.round((c.best_distractor_iou || 0) * 100)}% ✓`;
    case "laser": return `grid trace <b>${esc(c.grid_exit)}</b> · exact geometry <b>${esc(c.geometric_exit)}</b> · read from the drawn mirrors <b>${esc(c.pixel_exit)}</b> · ${v("mirror_hits")} bounces ✓`;
    case "rowshift": return `solvers and pixel re-read agree: the possible pictures are <b>${esc((c.valid_set || []).join(", "))}</b>; every other one is impossible under both ✓`;
    case "uniqueshape": return `the generator drew <b>${v("generator_classes")}</b> different shapes · a recount from the pixels found <b>${v("pixel_classes")}</b> · they agree ✓`;
  }
  return "";
}
const TAKEAWAY = {
  boltcircle: "Models tend to answer a round number here. The proof doesn't guess.",
  routing: "Long paths with many crossings: most models lose the pipe partway.",
  spot: "Vendors differ sharply here — see the bars below.",
  scale: "Options are close together; reading proportion precisely is the whole task.",
  impossible: "Near coin-flip for every model we tested.",
  depth: "New type: certified, but not yet run against any AI model.",
  shadow: "New type: certified, but not yet run against any AI model.",
  laser: "New type: certified, but not yet run against any AI model.",
  rowshift: "New type: certified, but not yet run against any AI model.",
  uniqueshape: "New type: certified, but not yet run against any AI model.",
};
const GLOSSARY = {
  seed: ["Seed", "A number that fixes every random choice. Same seed → exactly the same drawing and answer, byte for byte. That's how anyone can re-check our work."],
  level: ["Difficulty level", "L1 is easiest. Higher levels add more holes, pipes, cubes or finer differences — the dial we use to find where a model breaks."],
  medium: ["Image quality", "The same drawing as a clean CAD export, a photocopy, or a phone photo. Models get worse as the image degrades; the answer and its proof don't change."],
  certificate: ["Proof (certificate)", "Two independent ways of getting the answer that must agree — e.g. the count the generator drew vs a recount from the pixels, or a constraint solver (CP-SAT, Google OR-Tools) proving no other answer fits. No AI model is used."],
  gates: ["Validity gates", "Automatic checks every task must pass before it can be used. G1: the image is exactly the one recorded. G2: rebuilding from the seed gives the identical image and answer. G3: the proof holds and agrees with the answer."],
  faults: ["Fault injection", "We deliberately corrupt copies of a task — wrong answer key, swapped image, tampered proof — and check the gates reject every one. On the frozen 200-item set: 15 of 15 caught."],
};
const TIPS = [
  "<b>Why a seed?</b> Same seed → the identical drawing and answer, byte for byte. Anyone can rebuild and re-check any task.",
  "<b>Where does the answer come from?</b> From the geometry that drew the picture — then a second, independent method re-derives it. No AI model is ever asked.",
  "<b>What are gates?</b> Every task must pass three automatic checks or it's thrown out: right image, identical rebuild, proof holds.",
  "<b>Why engineering drawings?</b> Counting, mental rotation and mirror images are where vision AI still breaks — and a misread drawing means a wrong part gets made.",
  "<b>What did we find?</b> On bolt circles Gemini 4 Hydrogen was right 1 time in 40 and GPT-6 Luna 3 in 40 — often while saying they were 80%+ sure.",
  "<b>Image quality dial:</b> GPT-6 Luna drops from 45% (clean) to 15% (phone photo) on the same tasks. The answers don't change; only the picture does.",
];
const STAGE_NOTE = [
  "Seed: one number fixes every random choice, so this exact task can be rebuilt by anyone.",
  "Building the geometry: the part, flange or pipe layout the question is about.",
  "Rendering the drawing: same renderer and font every time, so the image is reproducible byte for byte.",
  "Proving the answer: a second, independent method re-derives it — solver, pixel recount or geometry walk.",
  "Running the gates: right image, identical rebuild from the seed, proof holds. Fail any one and the task is discarded.",
  "Certified. No AI model was involved at any step.",
];
const MODEL_HEX = { "claude:opus": "#d97757", "agy:gemini-4-hydrogen-medium": "#1a73e8", "codex:gpt-6-luna": "#10a37f" };
const $ = id => document.getElementById(id);
const rnd = () => Math.floor(Math.random() * 1e6) + 1;
const sleep = ms => new Promise(r => setTimeout(r, ms));
let FAMSTATS = null, current = null, apiUp = false, premadeShown = false;

/* ---------- expected time on the free server (measured 8 Dec) ---------- */
function expectedMs(fam, level, medium){
  let ms = 1500;
  if (level === 4 && fam === "spot") ms = 18000;
  else if (level === 4 && fam === "assembly") ms = 16000;
  else if (level === 3 && (fam === "spot" || fam === "assembly")) ms = 6000;
  else if (fam === "shadow") ms = level === 4 ? 8000 : 3000;
  if (medium !== "clean") ms += 2500;
  return ms;
}
const SLOW_WHY = {
  spot: "renders the true part and the faulty one and compares every view to prove exactly one differs",
  assembly: "tries every rotation of every piece to prove exactly one fits",
  shadow: "computes the shadow two independent ways and checks every panel pixel by pixel",
};
function updateExpect(){
  const ms = expectedMs(famSel.value, level, $("f-medium").value);
  let el = $("f-expect");
  if (!el){ el = document.createElement("div"); el.id = "f-expect"; el.className = "expect"; $("f-gen").after(el); }
  el.textContent = ms >= 5000 ? `This one takes about ${Math.round(ms / 1000)} s on the free server — it ${SLOW_WHY[famSel.value] || "re-photographs the drawing with blur, skew and noise"}.` : "";
}

/* ---------- guide ---------- */
const doneSteps = new Set();
function markStep(n){
  if (n) doneSteps.add(n);
  const next = [1, 2, 3].find(x => !doneSteps.has(x));
  document.querySelectorAll(".gstep").forEach(b => {
    const s = +b.dataset.step;
    b.classList.toggle("done", doneSteps.has(s));
    b.classList.toggle("next", s === next);
  });
  if (doneSteps.size === 3) $("gdone").style.display = "block";
}
document.querySelectorAll(".gstep").forEach(b => b.onclick = () => {
  const t = $(b.dataset.target);
  const target = (t && t.style.display !== "none") ? t : $("f-gencard");
  target.scrollIntoView({ behavior: "smooth", block: "start" });
  target.classList.remove("pulse"); void target.offsetWidth; target.classList.add("pulse");
});
document.querySelectorAll("[data-go]").forEach(a => a.onclick = e => { e.preventDefault(); showView(a.dataset.go); history.replaceState(null, "", "#" + a.dataset.go); window.scrollTo(0, 0); });
markStep(0);

/* ---------- glossary ---------- */
document.addEventListener("click", e => {
  const q = e.target.closest && e.target.closest("a.qm");
  if (!q) return;
  e.preventDefault();
  const [t, body] = GLOSSARY[q.dataset.term] || ["", ""];
  $("gtext").innerHTML = `<h3>${esc(t)}</h3><p style="margin:0">${esc(body)}</p>`;
  $("glossary").style.display = "flex";
});
$("glossary").onclick = e => { if (e.target.id === "glossary" || e.target.id === "gclose") $("glossary").style.display = "none"; };

/* ---------- lightbox ---------- */
const lb = $("lightbox");
document.addEventListener("click", e => {
  if (e.target.classList && e.target.classList.contains("zoomable")) { lb.querySelector("img").src = e.target.src; lb.style.display = "flex"; }
});
lb.onclick = () => { lb.style.display = "none"; };

/* ---------- pipeline animation (client-side estimate; snaps to the real result) ---------- */
const STAGES = [...document.querySelectorAll("#pipeline .stage")];
const SPLIT = [0.04, 0.3, 0.3, 0.2, 0.16];
function pipelineStart(ms){
  let alive = true;
  STAGES.forEach(s => s.className = "stage");
  (async () => {
    for (let i = 0; i < 5 && alive; i++){
      STAGES[i].className = "stage run";
      $("stagenote").textContent = STAGE_NOTE[i];
      await sleep(Math.max(150, ms * SPLIT[i]));
      if (!alive) return;
      if (i < 4) STAGES[i].className = "stage ok";   // the last running stage waits for the real answer
    }
  })();
  return {
    done(ok, note){
      alive = false;
      STAGES.forEach((s, i) => s.className = "stage " + (ok || i < 4 ? "ok" : (i === 4 ? "bad" : "")));
      $("stagenote").innerHTML = note || (ok ? STAGE_NOTE[5] : "A gate failed — this task would be discarded.");
    },
    fail(msg){ alive = false; STAGES.forEach(s => s.className = "stage"); $("stagenote").textContent = msg; },
  };
}

/* ---------- API with wake-up handling (free hosting sleeps when idle) ---------- */
async function api(path, params, timeoutMs = 120000){
  const ctl = new AbortController(); const t = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const r = await fetch(`${API}${path}?${new URLSearchParams(params)}`, { signal: ctl.signal });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.detail || `The server answered ${r.status}.`);
    return j;
  } catch(e){
    if (e.name === "AbortError") throw new Error("The server took too long (free hosting can be slow).");
    if (e instanceof TypeError) throw new Error("Couldn't reach the factory server.");
    throw e;
  } finally { clearTimeout(t); }
}
const WAKE_EST = 60;
/* site-wide server status: a pill in the top bar + a banner on every tab while the server wakes */
function setSvc(state, secs){
  const bar = $("svcbar"), pill = $("svcpill"), txt = $("svctext");
  pill.className = "svcpill " + state;
  pill.querySelector("b").textContent = { checking: "Checking…", waking: "Server waking", online: "Server live", down: "Server offline" }[state];
  if (state === "checking") return;
  bar.className = "svcbar " + state;
  if (state === "waking"){
    bar.hidden = false;
    txt.innerHTML = `<b>The live factory server is waking up — please wait (${secs}s).</b> Nothing is broken: our free hosting
      sleeps when nobody has used it for 15 minutes, and starting it again takes about a minute. The gallery, leaderboard and
      run-a-model tabs already work; the Factory starts by itself when the server is ready.`;
    $("svcprog").style.width = Math.min(95, 100 * secs / WAKE_EST) + "%";
  } else if (state === "online"){
    if (bar.hidden) return;              // was already awake: no need to announce it
    txt.innerHTML = "<b>The factory server is live.</b> Everything on this page works now.";
    setTimeout(() => { bar.hidden = true; }, 4000);
  } else {
    bar.hidden = false;
    txt.innerHTML = `<b>The live factory server isn't answering.</b> The gallery, leaderboard and run-a-model tabs still work.
      <button id="svcretry">Try again</button>`;
    $("svcretry").onclick = () => wake();
  }
}
let waking = null;
function wake(){ return waking || (waking = doWake().finally(() => { waking = null; })); }
async function doWake(){
  const st = $("apistatus"); const t0 = Date.now();
  setSvc("checking");
  try { await api("/api/health", {}, 4000); return online(); } catch(e){}
  setSvc("waking", Math.round((Date.now() - t0) / 1000));
  $("wake").style.display = "block";
  let tip = 0;
  const showTip = () => { $("tipcard").innerHTML = TIPS[tip++ % TIPS.length]; };
  showTip();
  const tipTimer = setInterval(showTip, 6000);
  if (!current) loadPremade();
  try {
    for (let i = 0; i < 60; i++){
      const s = Math.round((Date.now() - t0) / 1000);
      $("wakebar").style.width = Math.min(95, 100 * s / WAKE_EST) + "%";
      $("wakemsg").textContent = `Waking the free server — usually under a minute (${s}s). Meanwhile, try the ready-made certified task below.`;
      st.innerHTML = `<span class="spin"></span>Server waking… ${s}s`;
      setSvc("waking", s);
      try { await api("/api/health", {}, 8000); return online(); } catch(e){ await sleep(2500); }
    }
    st.innerHTML = `<span class="err">Factory server unreachable.</span>`;
    setSvc("down");
    $("wakemsg").innerHTML = `The live server isn't answering right now. Everything else on this site works; the same pipeline runs offline with <code>docker run --rm thirdangle</code>. <button class="retry" id="wakeretry">Retry</button>`;
    $("wakeretry").onclick = () => wake();
    return false;
  } finally { clearInterval(tipTimer); }
}
function online(){
  apiUp = true;
  setSvc("online");
  $("wakebar").style.width = "100%";
  setTimeout(() => { $("wake").style.display = "none"; }, 600);
  $("apistatus").innerHTML = `<span style="color:var(--good)">●</span> Factory online`;
  if (premadeShown){
    $("f-premade").innerHTML = `The factory is online. This is still the ready-made task — <button class="retry" id="genown">Generate your own →</button>`;
    $("genown").onclick = () => generate();
  }
  return true;
}

/* ---------- controls ---------- */
const famSel = $("f-family");
famSel.innerHTML = Object.entries(FAMILIES).map(([k, v]) => `<option value="${k}">${v[0]}</option>`).join("");
// picture tiles: one square per puzzle type, single select (the hidden <select> stays the source of truth)
const SHORT = { boltcircle: "Bolt circle", routing: "Pipe routing", spot: "Spot the error", scale: "Scale reading",
  impossible: "Impossible figure", mirror: "Mirror or rotation", match: "Match drawing to part", count: "Count hidden cubes",
  section: "Section view", assembly: "Assembly fit", depth: "Depth order", shadow: "Shadow match", laser: "Laser and mirrors",
  rowshift: "Row shift", uniqueshape: "Unique shapes" };
$("f-tiles").innerHTML = Object.keys(FAMILIES).map(k => `<button type="button" class="tile" role="radio" aria-checked="false" data-f="${k}"
  title="${esc(FAMILIES[k][0])}"><img src="factory_data/tiles/${k}.png" alt="" loading="lazy"><span>${SHORT[k]}</span></button>`).join("");
const tileEls = [...document.querySelectorAll("#f-tiles .tile")];
tileEls.forEach((b, i) => {
  b.onclick = () => { famSel.value = b.dataset.f; setDesc(); };
  b.onkeydown = e => {   // arrow keys move the selection, like a radio group
    const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!d) return;
    e.preventDefault(); const n = tileEls[(i + d + tileEls.length) % tileEls.length]; n.click(); n.focus();
  };
});
const setDesc = () => {
  $("f-desc").textContent = FAMILIES[famSel.value][1]; updateExpect();
  tileEls.forEach(b => { const on = b.dataset.f === famSel.value; b.setAttribute("aria-checked", on); b.tabIndex = on ? 0 : -1; });
};
famSel.onchange = setDesc;
$("f-medium").onchange = updateExpect;
let level = 2, batchLevels = "2";
document.querySelectorAll("#f-level button").forEach(b => b.onclick = () => {
  level = +b.dataset.l; document.querySelectorAll("#f-level button").forEach(x => x.classList.toggle("sel", x === b)); updateExpect(); });
document.querySelectorAll("#b-per button").forEach(b => b.onclick = () => {
  batchLevels = b.dataset.lv; document.querySelectorAll("#b-per button").forEach(x => x.classList.toggle("sel", x === b)); });
$("f-dice").onclick = () => { $("f-seed").value = rnd(); };
$("b-dice").onclick = () => { $("b-seed").value = rnd(); };

// deep link: #factory?family=routing&level=3&seed=42&medium=photo
const hashQ = new URLSearchParams((location.hash.split("?")[1]) || "");
if (FAMILIES[hashQ.get("family")]) famSel.value = hashQ.get("family");
if (["1","2","3","4"].includes(hashQ.get("level"))) document.querySelector(`#f-level button[data-l="${hashQ.get("level")}"]`).click();
if (["clean","photocopy","photo"].includes(hashQ.get("medium"))) $("f-medium").value = hashQ.get("medium");
if (hashQ.get("seed") || hashQ.get("level") || hashQ.get("medium")) $("f-more").open = true;
$("f-seed").value = /^\d+$/.test(hashQ.get("seed") || "") ? hashQ.get("seed") : rnd();
$("b-seed").value = rnd();
setDesc();

/* ---------- ready-made item while the server wakes ---------- */
async function loadPremade(){
  try {
    const g = await (await fetch("factory_data/gallery.json")).json();
    if (current) return;
    const x = g[Math.floor(Math.random() * Math.min(5, g.length))];
    premadeShown = true;
    const item = { id: x.id, family: x.family, level: x.level, seed: x.seed, question: x.question, options: x.options,
                   answer: x.answer, certificate: x.certificate, dials: { medium: "clean" }, image_sha256: "", imageUrl: x.image };
    current = { item, gates: null, params: { family: x.family, level: x.level, medium: "clean" }, premade: true };
    renderItem({ item, gates: null }, null, true);
    $("f-premade").style.display = "block";
    $("f-premade").innerHTML = apiUp
      ? `A ready-made certified task from the frozen v4 set. <button class="retry" id="genown">Generate your own →</button>`
      : "While the server wakes: a ready-made certified task from the frozen v4 set. Guess, then reveal — you can generate your own in a moment.";
    const g2 = $("genown"); if (g2) g2.onclick = () => generate();
  } catch(e){}
}

/* ---------- 01 generate ---------- */
$("f-gen").onclick = () => generate();
async function generate(){
  const btn = $("f-gen"), st = $("f-status");
  if (!/^\d+$/.test($("f-seed").value)) $("f-seed").value = rnd();
  const params = { family: famSel.value, level, seed: $("f-seed").value, medium: $("f-medium").value };
  btn.disabled = true; st.innerHTML = "";
  let pipe = null;
  try {
    if (!apiUp){ st.innerHTML = `<span class="spin"></span>Waiting for the server to wake…`; if (!(await wake())) throw new Error("Couldn't reach the factory server."); }
    const ms = expectedMs(params.family, params.level, params.medium);
    st.innerHTML = `<span class="spin"></span>Making the task live${ms >= 5000 ? ` — about ${Math.round(ms / 1000)} s for this one` : ""}…`;
    pipe = pipelineStart(ms);
    const t0 = performance.now();
    const d = await api("/api/generate", params);
    pipe.done(d.passed, d.passed ? `Certified in ${(d.timing.generate_s + d.timing.gates_s).toFixed(2)} s on the server. No AI model was involved at any step.` : null);
    current = { ...d, params };
    premadeShown = false; $("f-premade").style.display = "none";
    renderItem(d, Math.round(performance.now() - t0), false);
    st.textContent = "";
    $("f-faults").innerHTML = "";
    markStep(1);
  } catch(e){
    if (pipe) pipe.fail("The request didn't finish — nothing was certified.");
    st.innerHTML = `<span class="err">${esc(e.message)}</span><button class="retry" id="f-retry">Retry</button>`;
    $("f-retry").onclick = () => { apiUp = false; generate(); };
  }
  btn.disabled = false;
}

function renderItem(d, ms, premade){
  const it = d.item;
  $("f-out").style.display = "block";
  $("f-3d").style.display = "none";
  $("f-faultcard").style.display = premade ? "none" : "block";
  $("f-img").src = it.imageUrl || ("data:image/png;base64," + it.image_png_b64);
  $("f-img").alt = `Engineering drawing: ${FAMILIES[it.family][0]}, level ${it.level}`;
  $("f-caption").textContent = CAPTIONS[it.family] || "";
  $("f-meta").innerHTML = `${esc(it.id)} · seed ${it.seed} · ${esc(it.dials.medium || "clean")}${it.image_sha256 ? `<br>sha256 ${it.image_sha256}` : ""}`;
  $("f-q").textContent = it.question;
  const opts = $("f-opts"); opts.innerHTML = ""; $("f-ans").style.display = "none"; $("f-int").value = "";
  let pick = null;
  const multi = it.answer_type === "multi", picks = new Set();
  const choice = it.options && it.options.length;
  $("f-intwrap").style.display = choice ? "none" : "block";
  (it.options || []).forEach(o => {
    const b = document.createElement("button"); b.textContent = o;
    b.onclick = multi
      ? () => { picks.has(o) ? picks.delete(o) : picks.add(o); b.classList.toggle("pick", picks.has(o)); }
      : () => { pick = o; opts.querySelectorAll("button").forEach(x => x.classList.toggle("pick", x === b)); };
    opts.appendChild(b);
  });
  $("f-reveal").onclick = () => reveal(it, multi ? ([...picks].sort().join(",") || null) : choice ? pick : ($("f-int").value.trim() || null));
  if (d.gates){
    $("f-gates").innerHTML = d.gates.map(g => `<li><span class="tick ${g.passed ? "ok" : "no"}">${g.passed ? "✓ PASS" : "✗ FAIL"}</span>
      <span><b>${g.gate}</b> ${esc(g.what)}${g.detail ? `<br><span class="err">${esc(g.detail)}</span>` : ""}</span></li>`).join("");
    $("f-timing").innerHTML = `Generated in ${d.timing.generate_s}s, gates in ${d.timing.gates_s}s. <b>AI model calls: 0.</b>`;
  } else {
    $("f-gates").innerHTML = `<li><span class="tick ok">✓ PASS</span><span>All three gates passed in the frozen v4 gate run (200 / 200 tasks, <code>runs/gates_v4.json</code>). Generate your own to watch them run live.</span></li>`;
    $("f-timing").innerHTML = "";
  }
  $("f-cert").classList.add("hidden");
  $("f-cert").innerHTML = `<p class="muted certnote">Hidden until you reveal the answer — it gives it away.</p><table class="cert"><tbody>${Object.entries(it.certificate).map(([k, v]) =>
    `<tr><td>${esc(k)}</td><td>${esc(JSON.stringify(v))}</td></tr><tr><td colspan="2" class="why">${esc(CERT_WHY[k] || "")}</td></tr>`).join("")}</tbody></table>`;
  renderModelBars(it.family);
}

function reveal(it, yours){
  const opts = $("f-opts");
  opts.querySelectorAll("button").forEach(x => {
    const right = it.answer.split(",");                          // select-all answers look like "A,C"
    const mine = yours === null || yours === undefined ? [] : String(yours).split(",");
    x.classList.toggle("gold", right.includes(x.textContent));
    x.classList.toggle("wrongpick", mine.includes(x.textContent) && !right.includes(x.textContent));
  });
  let you = "";
  if (yours !== null && yours !== undefined){
    const right = String(yours) === it.answer;
    const off = (!right && /^-?\d+$/.test(String(yours)) && /^\d+$/.test(it.answer)) ? ` (off by ${Math.abs(+yours - +it.answer)})` : "";
    you = `<div class="vline" style="color:${right ? "var(--good)" : "var(--bad)"};font-weight:600">You said ${esc(yours)} ${right ? "✓ right" : "✗" + off}</div>`;
  }
  const rows = (FAMSTATS && FAMSTATS[it.family]) || [];
  const models = rows.length ? `<div class="vline"><b>AI models on tasks like this:</b> ${rows.map(r => `${esc(r.label)} ${r.correct}/${r.n}`).join(" · ")}</div>` : "";
  $("f-ans").innerHTML = `<div class="muted">Certified answer</div><div class="answer">${esc(it.answer)}</div>${you}
    <div class="vline"><b>Proof:</b> ${proofLine(it.family, it.certificate)}</div>${models}
    ${TAKEAWAY[it.family] ? `<div class="take">${esc(TAKEAWAY[it.family])}</div>` : ""}`;
  $("f-ans").style.display = "block";
  $("f-cert").classList.remove("hidden");
  if (apiUp && window.Part3D && window.Part3D.families.includes(it.family)) window.Part3D.show(it, API);
  markStep(1); markStep(2);
}

async function renderModelBars(fam){
  const el = $("f-models");
  try { FAMSTATS = FAMSTATS || await (await fetch("factory_data/family_stats.json")).json(); } catch(e){ el.textContent = "—"; return; }
  const rows = FAMSTATS[fam] || [];
  if (!rows.length){ el.innerHTML = `<p class="muted">No recorded runs for this puzzle type.</p>`; return; }
  el.innerHTML = rows.map(r => { const p = r.correct / r.n;
    return `<div class="mbar"><span>${esc(r.label)}</span><span class="t"><i style="width:${(p*100).toFixed(1)}%;background:${MODEL_HEX[r.model]}"></i></span>
      <span class="v">${r.correct}/${r.n}</span></div>`; }).join("") +
    `<p class="muted" style="margin-top:6px">Frozen ${esc(rows[0].set)} set, certified tasks like this one, every call checked for tool use (no Python, no image tools).${
      rows[0].set !== "v4" ? " Gemini's runs on this type predate that check and are left out." : ""}</p>`;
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
  const { image_png_b64, imageUrl, ...rest } = current.item;
  const blob = new Blob([JSON.stringify({ ...rest, gates: current.gates }, null, 1)], { type: "application/json" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `${rest.id}-seed${rest.seed}.json`; a.click();
};

/* ---------- 02 faults ---------- */
const KIND = { wrong_answer: ["Wrong answer key", "G2 rebuilds the task from its seed and gets a different answer."],
               swapped_image: ["Swapped image", "G1 checks the image's fingerprint (SHA-256) against the record."],
               tampered_certificate: ["Tampered proof", "G3 recomputes the proof and it no longer matches."] };
$("f-fault").onclick = async () => {
  if (!current || current.premade) return;
  const btn = $("f-fault"); btn.disabled = true;
  $("f-faults").innerHTML = `<p class="statusline"><span class="spin"></span>Making three corrupted copies and running the gates on each…</p>`;
  try {
    const p = current.params;
    const d = await api("/api/faults", { family: p.family, level: p.level, seed: current.item.seed, medium: p.medium });
    $("f-faults").innerHTML = `<div class="banner ${d.caught === d.total ? "good" : "bad"}">${d.caught} / ${d.total} corrupted copies rejected — a bad task can't sneak into the dataset</div>
      <table><thead><tr><th>Corruption</th><th>What we changed</th><th>Result</th></tr></thead><tbody>${d.faults.map(f =>
      `<tr><td class="name">${KIND[f.kind][0]}</td><td>${esc(f.change)}</td><td class="${f.caught ? "ok" : "bad"}">${f.caught
        ? "REJECTED by " + esc(f.by[0].split(":")[0]) : "NOT caught"}<br><span class="muted" style="font-family:'IBM Plex Sans',sans-serif">${f.caught ? esc(KIND[f.kind][1]) : ""}</span></td></tr>`).join("")}</tbody></table>
      <p class="muted" style="margin-top:8px">Across the frozen 200-task v4 set the same check catches 594 / 594 injected faults (9 kinds) (<code>runs/gates_v4.json</code>).</p>`;
    markStep(3);
  } catch(e){
    $("f-faults").innerHTML = `<p class="err">${esc(e.message)} <button class="retry" id="fault-retry">Retry</button></p>`;
    $("fault-retry").onclick = () => $("f-fault").click();
  }
  btn.disabled = false;
};

/* ---------- 03 batch ---------- */
$("b-run").onclick = async () => {
  const btn = $("b-run"), st = $("b-status");
  if (!/^\d+$/.test($("b-seed").value)) $("b-seed").value = rnd();
  const seed = $("b-seed").value, nlev = batchLevels.split(",").length, n = 10 * nlev;
  const estS = nlev > 1 ? 75 : 15;
  btn.disabled = true; $("b-out").style.display = "none";
  const t0 = Date.now();
  const tick = setInterval(() => {
    const s = (Date.now() - t0) / 1000, k = Math.min(n - 1, Math.floor(n * s / estS));
    st.innerHTML = `<span class="spin"></span>Building and gating item ~${k + 1} / ${n} (about ${estS} s in total on the free server). Every item is generated and checked — none skipped.${nlev > 1 ? " You can explore other tabs meanwhile." : ""}`;
  }, 500);
  try {
    if (!apiUp && !(await wake())) throw new Error("Couldn't reach the factory server.");
    const d = await api("/api/batch", { seed, per_level: 1, levels: batchLevels }, 300000);
    clearInterval(tick); st.textContent = "";
    $("b-stats").innerHTML = [
      [`${d.passed}/${d.n}`, "Items passed G1–G3"], [d.identical_images, "Duplicate images"],
      [d.timing.items_per_min, "Items / minute (free server)"], ["0 · $0", "AI model calls · cost"],
    ].map(([b, l]) => `<div class="stattile"><div class="big">${b}</div><div class="lbl">${l}</div></div>`).join("");
    $("b-dsfail").innerHTML = d.dataset_failures.length
      ? `<div class="banner bad">Dataset gates: ${d.dataset_failures.map(esc).join("; ")}</div>`
      : `<div class="banner good">No duplicate images. Master seed ${d.seed} rebuilds this exact set, byte for byte.</div>`;
    $("b-zip").href = `${API}/api/download?${new URLSearchParams({ seed: d.seed, per_level: 1, levels: batchLevels })}`;
    $("b-thumbs").innerHTML = d.items.map(t => `<div class="thumb" title="${esc(t.id)} — answer ${esc(t.answer)}">
      <img class="zoomable" src="data:image/png;base64,${t.image_png_b64}" alt="${esc(t.id)}"><span class="${t.passed ? "ok" : "no"}">${t.passed ? "✓" : "✗"}</span>
      <div class="cap">${esc(t.family)} L${t.level} · ${esc(t.answer)}</div></div>`).join("");
    $("b-out").style.display = "block";
  } catch(e){
    clearInterval(tick);
    st.innerHTML = `<span class="err">${esc(e.message)}</span><button class="retry" id="b-retry">Retry</button>`;
    $("b-retry").onclick = () => { apiUp = false; $("b-run").click(); };
  }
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
      <table><thead><tr><th>Who</th><th>Said</th><th>Confidence</th></tr></thead><tbody>
        <tr><td class="name"><b>Certified answer</b></td><td class="ok">${esc(x.answer)}</td><td>proved</td></tr>
        ${x.models.map(m => `<tr><td class="name">${esc(m.label)}</td><td class="${m.correct ? "ok" : "bad"}">${esc(m.pred ?? "—")}</td>
          <td class="${!m.correct && m.confidence >= 80 ? "conf-hi" : ""}">${m.confidence ?? "–"}%</td></tr>`).join("")}
      </tbody></table>
      <p class="meta"><b>Proof:</b> ${proofLine(x.family, x.certificate)}</p>
      <p style="margin-top:6px;font-size:.85em"><a href="#factory?family=${x.family}&level=${x.level}" class="regen" data-f="${x.family}" data-l="${x.level}">Generate a fresh one of these in the live factory →</a></p>
    </div></div>`).join("");
  el.querySelectorAll("a.regen").forEach(a => a.onclick = e => {
    e.preventDefault(); famSel.value = a.dataset.f; setDesc();
    document.querySelector(`#f-level button[data-l="${a.dataset.l}"]`).click(); $("f-seed").value = rnd();
    showView("factory"); history.replaceState(null, "", "#factory"); window.scrollTo(0, 0); generate();
  });
}

/* ---------- top navigation (keeps the tab state in sync) ---------- */
// the sliding highlight behind the selected tab
const tabInd = document.querySelector(".tabind");
function moveInd(){
  const t = document.querySelector(".tabbar .tab.sel");
  if (!t || !tabInd) return;
  tabInd.style.width = t.offsetWidth + "px";
  tabInd.style.transform = `translateX(${t.offsetLeft}px)`;
}
function goView(v){
  showView(v); history.replaceState(null, "", "#" + v); moveInd();
  const bar = document.querySelector(".tabbar");
  window.scrollTo({ top: bar.getBoundingClientRect().top + window.scrollY - 57, behavior: "smooth" });
}
document.querySelectorAll("[data-go2]").forEach(a => a.onclick = e => { e.preventDefault(); goView(a.dataset.go2); });
document.querySelectorAll(".tab").forEach(t => t.addEventListener("click", () => requestAnimationFrame(moveInd)));
window.addEventListener("resize", moveInd);
document.fonts && document.fonts.ready.then(moveInd);

/* ---------- headline charts: vertical bars, value inside the bar ---------- */
const MODEL_LABEL = { "claude:opus": "Claude Opus 5.5", "agy:gemini-4-hydrogen-medium": "Gemini 4 Hydrogen", "codex:gpt-6-luna": "GPT-6 Luna" };
function vBars(svg, rows, fmt, max){
  const W = 360, H = 220, padT = 14, padB = 44, bw = 64;
  const plotH = H - padT - padB, gap = (W - rows.length * bw) / (rows.length + 1);
  const NS = "http://www.w3.org/2000/svg";
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.innerHTML = "";
  [0.25, 0.5, 0.75, 1].forEach(g => { const l = document.createElementNS(NS, "line");
    l.setAttribute("x1", 0); l.setAttribute("x2", W); l.setAttribute("y1", padT + plotH * (1 - g)); l.setAttribute("y2", padT + plotH * (1 - g));
    l.setAttribute("class", "vb-grid"); svg.appendChild(l); });
  rows.forEach((r, i) => {
    const x = gap + i * (bw + gap), h = Math.max(2, plotH * r.value / max), y = padT + plotH - h;
    const rect = document.createElementNS(NS, "rect");
    rect.setAttribute("x", x); rect.setAttribute("y", y); rect.setAttribute("width", bw); rect.setAttribute("height", h);
    rect.setAttribute("fill", r.color); rect.setAttribute("rx", 2); svg.appendChild(rect);
    const inside = h > 26, t = document.createElementNS(NS, "text");
    t.setAttribute("x", x + bw / 2); t.setAttribute("y", inside ? y + 18 : y - 6); t.setAttribute("text-anchor", "middle");
    t.setAttribute("class", "vb-val" + (inside ? "" : " out")); t.textContent = fmt(r); svg.appendChild(t);
    r.label.split(" ").reduce((acc, w) => { const last = acc[acc.length - 1];
      if (last && (last + " " + w).length <= 12) acc[acc.length - 1] = last + " " + w; else acc.push(w); return acc; }, [])
      .forEach((line, k) => { const lt = document.createElementNS(NS, "text");
        lt.setAttribute("x", x + bw / 2); lt.setAttribute("y", padT + plotH + 16 + k * 13); lt.setAttribute("text-anchor", "middle");
        lt.setAttribute("class", "vb-lab"); lt.textContent = line; svg.appendChild(lt); });
  });
}
(async () => {
  try {
    const d = await (await fetch("factory_data/headline.json")).json();
    const ids = Object.keys(d);
    const rows = key => ids.map(m => ({ label: MODEL_LABEL[m] || m, color: MODEL_HEX[m], ...d[m], value: key(d[m]) }));
    const byDesc = a => a.sort((x, y) => y.value - x.value);
    vBars($("hl-acc"), byDesc(rows(v => v.correct / v.n)), r => Math.round(100 * r.value) + "%", 1);
    vBars($("hl-bolt"), byDesc(rows(v => v.bolt_correct / v.bolt_n)), r => `${r.bolt_correct}/${r.bolt_n}`, 1);
    vBars($("hl-cw"), rows(v => v.confident_wrong80).sort((x, y) => x.value - y.value), r => String(r.value),
          Math.max(...ids.map(m => d[m].confident_wrong80)) * 1.1);
  } catch(e){ $("hlcards").style.display = "none"; }
})();

/* ---------- boot ---------- */
const startView = location.hash.slice(1).split("?")[0];
showView(startView || "factory");
requestAnimationFrame(moveInd);
wake().then(ok => { if (ok && (startView === "factory" || !startView) && !premadeShown) generate(); });
