// Interactive 3D view of the part a task was drawn from. The cube geometry comes from the live factory API
// (/api/part3d), which rebuilds the task from its seed with the same generator code that drew the picture.
import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js";

const COLORS = ["#7c3aed", "#0ea5e9", "#f59e0b", "#10b981", "#ef4444"];
const wrap = id => document.getElementById(id);

let renderer, scene, camera, group, raf, current, shown, key = "";
let yaw = 0.5, pitch = 0.55, dist = 12, target = new THREE.Vector3(), auto = true, drag = null;

function init(canvas){
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(40, 1, 0.1, 200);
  scene.add(new THREE.AmbientLight(0xffffff, 0.75));
  const sun = new THREE.DirectionalLight(0xffffff, 1.1); sun.position.set(6, 10, 8); scene.add(sun);
  group = new THREE.Group(); scene.add(group);
  canvas.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY }; auto = false; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", e => {
    if (!drag) return;
    yaw -= (e.clientX - drag.x) * 0.01; pitch = Math.max(-1.4, Math.min(1.4, pitch + (e.clientY - drag.y) * 0.01));
    drag = { x: e.clientX, y: e.clientY };
  });
  const end = () => { drag = null; };
  canvas.addEventListener("pointerup", end); canvas.addEventListener("pointercancel", end);
  canvas.addEventListener("wheel", e => { e.preventDefault(); dist = Math.max(4, Math.min(60, dist * (1 + Math.sign(e.deltaY) * 0.08))); }, { passive: false });
  new ResizeObserver(resize).observe(canvas.parentElement);
}

function resize(){
  const c = renderer.domElement, w = c.parentElement.clientWidth, h = Math.round(w * 0.72);
  if (!w) return;
  renderer.setSize(w, h, false); c.style.height = h + "px"; camera.aspect = w / h; camera.updateProjectionMatrix();
}

function label(text, color){
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d"); g.fillStyle = color; g.beginPath(); g.arc(64, 64, 52, 0, 7); g.fill();
  g.fillStyle = "#fff"; g.font = "700 56px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
  g.fillText(text.length > 2 ? "\u2605" : text, 64, 68);
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), depthTest: false }));
  s.scale.set(0.9, 0.9, 1); return s;
}

// Build one object's cubes. Input axes: x right, y away from viewer, z up. Three.js is y-up, so map (x,y,z) -> (x,z,-y).
function build(cells, color){
  const g = new THREE.Group();
  const geo = new THREE.BoxGeometry(1, 1, 1), edges = new THREE.EdgesGeometry(geo);
  const mat = new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.05 });
  const lm = new THREE.LineBasicMaterial({ color: 0x18181b });
  for (const [x, y, z] of cells){
    const m = new THREE.Mesh(geo, mat); m.position.set(x + 0.5, z + 0.5, -(y + 0.5)); g.add(m);
    const l = new THREE.LineSegments(edges, lm); l.position.copy(m.position); g.add(l);
  }
  const box = new THREE.Box3().setFromObject(g); const size = box.getSize(new THREE.Vector3());
  g.userData = { box, size }; return g;
}

function layout(names){
  group.clear();
  const pick = current.objects.map((o, i) => ({ o, i })).filter(({ o }) => names === "all" || o.label === names);
  const built = pick.map(({ o, i }) => ({ g: build(o.cells, COLORS[i % COLORS.length]), o, i }));
  const cols = built.length > 2 ? 3 : built.length, rows = Math.ceil(built.length / cols);
  const cw = Math.max(...built.map(b => b.g.userData.size.x)) + 1.8, cd = Math.max(...built.map(b => b.g.userData.size.z)) + 1.8;
  const maxH = Math.max(...built.map(b => b.g.userData.size.y));
  built.forEach(({ g, o, i }, n) => {
    const { box, size } = g.userData, col = n % cols, row = Math.floor(n / cols);
    g.position.set(col * cw + (cw - 1.8 - size.x) / 2 - box.min.x, -box.min.y, row * cd - (box.min.z + box.max.z) / 2);
    group.add(g);
    if (built.length > 1){
      const lab = label(o.label, COLORS[i % COLORS.length]);
      lab.position.set(col * cw + (cw - 1.8) / 2, size.y + 0.9, row * cd); group.add(lab);
    }
  });
  const w = cols * cw - 1.8, d = rows * cd - 1.8;
  target.set(w / 2, maxH / 2, (rows - 1) * cd / 2);
  dist = Math.max(7, w * 1.15 + maxH * 0.9, d * 1.3 + maxH);
}

function loop(){
  if (auto) yaw += 0.006;
  camera.position.set(target.x + dist * Math.sin(yaw) * Math.cos(pitch), target.y + dist * Math.sin(pitch), target.z + dist * Math.cos(yaw) * Math.cos(pitch));
  camera.lookAt(target); renderer.render(scene, camera);
  raf = requestAnimationFrame(loop);
}

function tabs(){
  const el = wrap("p3d-tabs"), many = current.objects.length > 1;
  el.innerHTML = many ? ["all", ...current.objects.map(o => o.label)].map(n =>
    `<button type="button" class="retry p3d-tab${n === shown ? " on" : ""}" data-n="${n}">${n === "all" ? "All" : n}</button>`).join("") : "";
  el.querySelectorAll("button").forEach(b => b.onclick = () => { shown = b.dataset.n; layout(shown); tabs(); });
}

async function show(it, api){
  const card = wrap("f-3d"); if (!card) return;
  const k = `${it.family}|${it.level}|${it.seed}`;
  card.style.display = "block";
  const status = wrap("p3d-status");
  if (k === key) return;
  key = k; status.textContent = "Building the 3D part…";
  try {
    const r = await fetch(`${api}/api/part3d?${new URLSearchParams({ family: it.family, level: it.level, seed: it.seed })}`);
    if (!r.ok) throw new Error(r.status === 400 ? "No 3D view for this puzzle type." : `Server answered ${r.status}`);
    current = await r.json();
    if (k !== key) return;
    if (!renderer){ if (!(window.WebGLRenderingContext)) throw new Error("This browser has no WebGL."); init(wrap("p3d-canvas")); loop(); }
    resize(); auto = true; shown = current.objects.length > 1 ? "all" : current.objects[0].label;
    layout(shown); tabs();
    const n = current.objects.map(o => `${o.label}: ${o.cells.length} cubes`).join(" · ");
    status.textContent = `${n}. Drag to rotate, scroll to zoom.`;
  } catch (e){ key = ""; status.textContent = e.message || "Couldn't load the 3D view."; }
}

window.Part3D = { show, families: ["count", "match", "mirror", "section", "assembly"] };
