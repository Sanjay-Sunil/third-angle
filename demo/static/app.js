import * as THREE from "three";
import { OrbitControls } from "/static/vendor/OrbitControls.js";

const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...kids) => {
  const n = Object.assign(document.createElement(tag), props);
  kids.forEach((k) => n.append(k));
  return n;
};
const STAGES = [["generate", "Generate from the seed"], ["render", "Render the drawings"],
  ["determinism", "Same seed, same bytes"], ["certify", "Certify the answer"],
  ["gates", "Gates G1-G3"], ["faults", "Fault injection"]];

let opts = null, token = null, es = null;

/* ------------------------------------------------------------ 3D viewer */
const viewer = $("viewer");
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(devicePixelRatio);
viewer.prepend(renderer.domElement);
const scene3 = new THREE.Scene();
scene3.background = new THREE.Color(0xfafafa);
const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 200);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.autoRotate = true;
controls.autoRotateSpeed = 1.2;
scene3.add(new THREE.AmbientLight(0xffffff, 0.75));
const sun = new THREE.DirectionalLight(0xffffff, 1.1);
sun.position.set(5, 8, 6);
scene3.add(sun);
let group = null;

function resize() {
  const w = viewer.clientWidth, h = viewer.clientHeight;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(viewer);
(function loop() { controls.update(); renderer.render(scene3, camera); requestAnimationFrame(loop); })();

function showObject(o) {
  if (group) scene3.remove(group);
  group = new THREE.Group();
  const [X, Y, Z] = o.dims;
  const box = new THREE.BoxGeometry(1, 1, 1), edges = new THREE.EdgesGeometry(box);
  const mat = new THREE.MeshStandardMaterial({ color: 0x7c3aed, roughness: 0.55 });
  const line = new THREE.LineBasicMaterial({ color: 0x1a1030 });
  // part coordinates are (x, y=depth, z=up); three.js is y-up
  for (const [x, y, z] of o.cubes) {
    const m = new THREE.Mesh(box, mat);
    m.position.set(x - X / 2 + 0.5, z - Z / 2 + 0.5, -(y - Y / 2 + 0.5));
    m.add(new THREE.LineSegments(edges, line));
    group.add(m);
  }
  scene3.add(group);
  const r = Math.max(X, Y, Z) * 1.9 + 2;
  camera.position.set(r, r * 0.8, r);
  controls.target.set(0, 0, 0);
  controls.update();
}

function setViewer(payload, note) {
  $("tabs").replaceChildren();
  $("viewerNote").style.display = payload ? "none" : "flex";
  $("viewerNote").textContent = payload ? "" : note || "No 3D for this item.";
  if (group) { scene3.remove(group); group = null; }
  if (!payload) return;
  payload.objects.forEach((o, i) => {
    const b = el("button", { type: "button", textContent: o.label });
    b.onclick = () => { [...$("tabs").children].forEach((c) => c.classList.remove("on")); b.classList.add("on"); showObject(o); };
    $("tabs").append(b);
    if (i === 0) b.click();
  });
}

/* ------------------------------------------------------------ stepper */
function resetSteps() {
  $("steps").replaceChildren(...STAGES.map(([id, label]) =>
    el("li", { id: "st-" + id }, el("b", { textContent: "○" }), label)));
  $("determinism").textContent = "";
  $("downloads").replaceChildren();
  $("drawing").replaceChildren();
  $("askResult").replaceChildren();
  $("recorded").replaceChildren();
  token = null;
  updateAsk();
}

function mark(stage, summary, detail, bad) {
  const li = $("st-" + stage);
  if (!li) return;
  li.classList.add(bad ? "bad" : "done");
  li.querySelector("b").textContent = bad ? "✗" : "✓";
  if (summary) li.append(el("div", { textContent: summary }));
  if (detail !== undefined) li.append(el("details", {}, el("summary", { textContent: "raw output" }),
    el("pre", { textContent: JSON.stringify(detail, null, 2) })));
}

function showDrawing(b64, itemToken, hasSvg) {
  $("drawing").replaceChildren(el("img", { src: "data:image/png;base64," + b64, alt: "task drawing" }));
  token = itemToken;
  const a = [el("a", { href: `/api/download?token=${token}&kind=png`, textContent: "Download PNG" })];
  if (hasSvg) a.push(el("a", { href: `/api/download?token=${token}&kind=svg`, textContent: "Download SVG" }));
  $("downloads").replaceChildren(...a);
  updateAsk();
}

function onEvent(e, pending) {
  if (e.stage === "error") {
    const next = STAGES.find(([id]) => !$("st-" + id).classList.contains("done"));
    mark(next ? next[0] : "faults", `Failed (seed ${e.seed}): ${e.message}`, undefined, true);
    return true;
  }
  const t = `${e.ms} ms`;
  if (e.stage === "generate") {
    $("seedUsed").textContent = `Seed used: ${e.seed}`;
    $("seed").value = e.seed;
    mark("generate", `${e.item_id} · sha256 ${e.sha256.slice(0, 12)}… · ${t}`);
  } else if (e.stage === "render") {
    pending.render = e;
    setViewer(e.viewer, e.note);
    $("drawing").replaceChildren(el("img", { src: "data:image/png;base64," + e.png_b64, alt: "task drawing" }));
    mark("render", e.viewer ? `${e.viewer.objects.length} 3D object(s) · PNG${e.has_svg ? " + SVG" : ""} · ${t}` : e.note);
  } else if (e.stage === "determinism") {
    mark("determinism", e.identical ? `identical bytes: yes · ${t}` : "MISMATCH", undefined, !e.identical);
    $("determinism").textContent = `build 1: ${e.sha256_a}\nbuild 2: ${e.sha256_b}`;
    $("determinism").style.whiteSpace = "pre-wrap";
  } else if (e.stage === "certify") {
    showDrawing(pending.render.png_b64, e.token, pending.render.has_svg);
    mark("certify", `answer ${e.answer} · ${t}`, e.certificate);
  } else if (e.stage === "gates") {
    mark("gates", e.rows.map((r) => `${r.gate} ${r.passed ? "✓" : "✗"}`).join("  ") + ` · ${t}`, e.rows, !e.passed);
  } else if (e.stage === "faults") {
    const caught = e.rows.filter((r) => r.caught).length;
    mark("faults", `${caught}/${e.rows.length} corruptions rejected · ${t}`, e.rows, caught !== e.rows.length);
    return true;
  }
  return false;
}

function runPipeline() {
  if (es) es.close();
  resetSteps();
  setViewer(null, "Building…");
  const q = new URLSearchParams({ family: $("family").value, level: $("level").value, medium: $("medium").value });
  if ($("seed").value.trim() !== "") q.set("seed", String(BigInt($("seed").value.trim()) % (2n ** 31n)));
  es = new EventSource("/api/run?" + q);
  const pending = {};
  es.onmessage = (m) => { if (onEvent(JSON.parse(m.data), pending)) es.close(); };
  es.onerror = () => { es.close(); };
  $("run").disabled = true;
  const t = setInterval(() => { if (es.readyState === 2) { $("run").disabled = false; clearInterval(t); } }, 200);
}

async function loadFrozen() {
  if (es) es.close();
  resetSteps();
  const id = $("frozen").value;
  const r = await fetch("/api/frozen?item=" + encodeURIComponent(id));
  if (!r.ok) { mark("generate", "Could not load " + id, undefined, true); return; }
  const d = await r.json();
  $("seedUsed").textContent = `Frozen item ${d.item.id} (seed ${d.item.seed})`;
  mark("generate", `${d.item.id} · stored sha256 ${d.item.image_sha256.slice(0, 12)}…`);
  setViewer(d.viewer, d.viewer ? "" : `No single 3D part for '${d.item.family}': it is a 2D drawing.`);
  showDrawing(d.item.image_png_b64, d.token, d.has_svg);
  mark("render", "stored drawing");
  mark("certify", `answer ${d.item.answer}`, d.item.certificate);
  mark("gates", d.gates.map((g) => `${g.gate} ${g.passed ? "✓" : "✗"}`).join("  "), d.gates, !d.passed);
  renderRecorded(d.recorded);
}

function renderRecorded(rows) {
  if (!rows.length) return;
  const t = el("table", {}, el("tr", {}, ...["model", "answer", "conf", ""].map((h) => el("th", { textContent: h }))));
  rows.forEach((r) => t.append(el("tr", {},
    el("td", { textContent: r.model }),
    el("td", { textContent: r.tool_use ? "tool use" : `${r.pred ?? "—"} (gold ${r.gold})` }),
    el("td", { textContent: r.confidence ?? "—" }),
    el("td", { className: r.correct ? "ok" : "no", textContent: r.tool_use ? "excluded" : r.correct ? "✓" : "✗" }))));
  $("recorded").replaceChildren(el("h2", { textContent: "Recorded answers" }), t);
}

/* ------------------------------------------------------------ model panel */
function provider() { return $("modelName").value.split(":")[0]; }
const KEYVAR = { "claude-api": "ANTHROPIC_API_KEY", "openai-api": "OPENAI_API_KEY", "gemini-api": "GEMINI_API_KEY" };
function updateAsk() {
  if (!opts) return;
  const p = provider(), has = opts.keys[p];
  $("ask").disabled = !token || !has;
  $("askHint").textContent = !(p in KEYVAR) ? "Use <provider>:<model>, e.g. claude-api:claude-opus-5-5"
    : !has ? `Set ${KEYVAR[p]} in .env to enable live calls (replay needs no key).`
    : !token ? "Run the pipeline or load a frozen item first." : "";
}

async function ask() {
  $("ask").disabled = true;
  $("askResult").textContent = "Asking… (can take a while on dense drawings)";
  const t0 = performance.now();
  const r = await fetch("/api/ask", { method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ token, model: $("modelName").value.trim(), mode: $("mode").value }) });
  const d = await r.json();
  if (!r.ok) { $("askResult").textContent = d.detail; updateAsk(); return; }
  $("askResult").replaceChildren(
    el("div", { className: d.error ? "no" : d.correct ? "ok" : "no",
      textContent: d.error ? `Error: ${d.error}` : `${d.correct ? "Correct" : "Wrong"}: answered ${d.pred ?? "—"} (gold ${d.gold}), confidence ${d.confidence ?? "—"}` }),
    el("div", { className: "hint", textContent: `${d.seconds}s round trip (${Math.round((performance.now() - t0) / 100) / 10}s wall)` }),
    el("details", {}, el("summary", { textContent: "model reply" }), el("pre", { textContent: d.response })));
  updateAsk();
}

/* ------------------------------------------------------------ init */
function fillLevels() {
  const n = $("family").value === "mirror" ? 6 : 4;
  $("level").replaceChildren(...Array.from({ length: n }, (_, i) => el("option", { value: i + 1, textContent: "L" + (i + 1) })));
  $("level").value = Math.min(2, n);
}

(async () => {
  opts = await (await fetch("/api/options")).json();
  $("family").replaceChildren(...opts.families.map((f) => el("option", { value: f, textContent: f })));
  $("family").value = "count";
  fillLevels();
  $("medium").replaceChildren(...opts.media.map((m) => el("option", { value: m, textContent: m })));
  const groups = {};
  opts.frozen.forEach((id) => (groups[id.split("-")[0]] ??= []).push(id));
  $("frozen").replaceChildren(...Object.entries(groups).map(([f, ids]) =>
    el("optgroup", { label: f }, ...ids.map((id) => el("option", { value: id, textContent: id })))));
  $("modelName").value = opts.default_model;
  resetSteps();
  updateAsk();
})();
$("family").onchange = fillLevels;
$("dice").onclick = () => { $("seed").value = 1 + Math.floor(Math.random() * (2 ** 31 - 1)); };
$("run").onclick = runPipeline;
$("loadFrozen").onclick = loadFrozen;
$("ask").onclick = ask;
$("modelName").oninput = updateAsk;
