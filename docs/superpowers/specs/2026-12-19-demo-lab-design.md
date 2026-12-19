# Third Angle Demo Lab: design

Status: draft for approval. Date: 2026-12-19.

## Intent

A local, live walkthrough of the whole Third Angle pipeline, for demos and juries.
Pick or type a seed, watch the part appear in 3D with its drawings, run a model on it, watch the gates
and fault injection, and see the verdict. The point is to make three claims visible instead of stated:

1. **Same seed, same task, byte for byte.** Generate twice, show the identical SHA-256.
2. **Answers are proven, not model-labelled.** The solver certificate and gates G1-G3 run live on the item.
3. **Models break where we say they break.** Recorded results for the frozen items; a live API call for any seed.

The hosted site (`webstudy/`, `space/app.py`) already has a Factory tab and a bring-your-own-key tab.
The Demo Lab does not replace them. It is a local app that adds interactive 3D, a live pipeline view,
a replay mode and key-in-`.env` live calls.

## Goals

- Seed entry: a random button (dice) and a manual seed box. Family, level and medium (clean / photocopy / photo) selectors.
- A 3D, orbit-able model of the generated part for the voxel families (mirror, match, count, section, assembly),
  next to the exact drawings the pipeline produced, with SVG and PNG download.
- A live stage stepper. Each stage lights up as it finishes, showing its real output:
  generate (seed, SHA-256, time) -> render (images) -> certify (certificate) -> gates G1-G3 -> fault injection (3 corruptions) -> model -> score.
- **Frozen mode:** pick any of the 200 frozen v4 items. The recorded Claude Opus 5.5, Gemini 4 Hydrogen and GPT-6 Luna answers
  replay with prediction, confidence, correct/wrong and the tool-use flag, from `runs/v4.jsonl`.
- **Any-seed mode:** a fresh item, answered live by one API model chosen in the UI (default Claude Opus), scored by the same parser as the report.
- Runs offline except for the live model call. Replay and everything else need no network.

## Non-goals

- No deployment. It is local only. Nothing here is added to `webstudy/`, `space/app.py`, Vercel or Render.
- No new task families, no change to certificates, gates or scoring.
- No 3D for bolt circle, pipe routing, spot-the-error, scale or impossible figure. They are 2D drawings with no single part.
  Their page shows the drawing and certificate and a note saying why there is no 3D panel.
- No accounts, no stored history, no multi-user use.
- No batch evaluation or report generation. `thirdangle eval` and `thirdangle report` stay the tools for that.

## Anti-goals (a failure even if it runs)

- Any change to a frozen item's image bytes, answer or certificate. `data/v2`, `v3`, `v4` manifests and 420/420 gates must stay green.
- An API key reaching the browser, a log line, a URL or a committed file.
- A demo that fakes a stage: every stage shows output of the real function, never a canned animation.
- A model answer that counts as "live" but came from the cache. Live calls bypass the response cache.

## Constraints

- Reuse `thirdangle/` as-is: `generate`/family `make()`, `gates.check_item`, `eval.backends.make_backend`, `eval.run.build_prompt`, `eval.score`.
- Match the stack: Python 3.11, FastAPI (already used by `space/app.py`), no JS build step.
- Three.js is vendored as one static file in `demo/static/vendor/`, so the demo works offline.
- Keys come from `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY` in the environment or `.env` (already gitignored), read by the existing `_env_key`.
- The server binds `127.0.0.1` only.

## Approaches considered

**3D and SVG source.**
1. *Capture the scene from the real `make()`* (chosen). Each voxel family's `make()` gets an optional `scene_out` dict and fills it
   with the final cells (and, for match/assembly, the option parts) it already built. No sampler code moves and no RNG call is added or reordered,
   so frozen items stay identical. The demo gets item, cells and drawings from one code path.
2. Store cells in each item's JSON. Rejected: changes frozen data and manifests.
3. A separate re-sampler for the demo. Rejected: it can drift from what the pipeline draws, which defeats the demo.

Note on the earlier wording "a `scene_for` accessor": the sampler loops interleave RNG draws with solver checks and retries
(`count.make`, `mirror.make`, `match.make`), so splitting them into a separate function risks changing the draw order.
Capturing from inside `make()` gives the same result with less risk. This is my call.

**App shape.**
- A. New `demo/` FastAPI app serving one static page, streaming stages over SSE (chosen).
- B. Extend `space/app.py` and `webstudy/`. Rejected: key-in-`.env` calls and local files do not belong on a public server.
- C. Gradio or Streamlit. Rejected: no orbit-able 3D, no stage stepper.

## Design

### Layout

```
demo/
  server.py            FastAPI app: routes below, binds 127.0.0.1
  stages.py            runs the pipeline stage by stage, yields one event per stage
  replay.py            index runs/v4.jsonl by item id -> recorded answers
  scene.py             cells -> JSON for the viewer; cells -> SVG for download
  static/index.html    the page
  static/app.js        stepper, 3D viewer, replay and live panels
  static/vendor/three.module.min.js
tests/test_demo.py
scripts/demo_lab.sh    one command: starts the server and prints the URL
```

Entry point: `python -m demo` (default port 8765), wrapped by `scripts/demo_lab.sh`.

### Routes

| Route | Purpose |
| --- | --- |
| `GET /` | the page |
| `GET /api/options` | families, levels, media, the 200 frozen item ids, which API keys are present (booleans only) and default models |
| `GET /api/run?family&level&seed&medium` | SSE stream of stage events for a fresh item (below) |
| `GET /api/frozen?item=<id>` | the frozen item, its stored image, its gates and its recorded model answers |
| `POST /api/ask` | `{item_ref, model}` -> live API call, returns prediction, confidence, correctness, seconds, cost |
| `GET /api/download?kind=svg\|png` | the drawing for the current item |

Stage events, in order: `generate`, `render`, `certify`, `gates`, `faults`. The model stage is a separate call (the user presses "Ask model"),
so the presenter controls when money is spent. Each event carries the real output: seed, item id, SHA-256, the certificate, the gate rows, the fault rows, timings.
Item-level `/api/run` keeps the fresh item in a per-session temp dir that `/api/ask` and `/api/download` read by token.

### 3D scene

`scene_out` is filled by `count`, `match`, `section`, `mirror` (A and B; L6 four objects), `assembly` (given piece and options).
`scene.py` turns cells into `{cubes: [[x,y,z],...], dims}` for Three.js, drawn as unit cubes with edges, orbit and zoom controls.
For two-object tasks (mirror, assembly) the viewer shows each object, and for match the answer part plus a toggle to see each option.
SVG download: `render.three_view_sheet(cells).svg()` for count, match and section; isometric `Canvas.svg()` per object for mirror and assembly.
PNG download is the pipeline's own file. Non-voxel families get PNG only; adding SVG for them is left out unless their renderer already exposes a `Canvas`.

### Determinism badge

After `generate`, the server builds the item a second time into a new temp dir and compares SHA-256. The page shows
"same seed -> identical bytes: yes" with both hashes. This is the same property gate G2 checks, shown as its own line so it reads at a glance.

### Replay

`replay.py` loads `runs/v4.jsonl` (mode `image`, the headline condition) and indexes by item id and model.
Frozen mode shows one row per model: prediction, gold, confidence, correct, tool-use excluded or not, and seconds.
Recorded runs exist only for frozen items; the page says so on any-seed mode instead of showing empty rows.

### Live calls

`POST /api/ask` builds the prompt with `eval.run.build_prompt(item, mode)`, calls `make_backend("claude-api:<model>")` (or `openai-api`, `gemini-api`)
with `use_cache=False`, parses with the same parser the report uses, and returns the result. The default is `claude-api:claude-opus-5-5`
(editable in the UI; my call, since the README example uses opus-4-5). Two answer modes: **Direct** (default, one line, fast) and **Think first**
(the report's prompt). `ClaudeAPI` hard-codes `max_tokens=1024`; Think-first needs about 3500 (the hosted site raised it to 3500 after Opus ran out at 2000).
So `Backend` gets an optional `max_tokens` argument, defaulting to the current value so existing runs are unchanged.
If no key is present, the Ask button is disabled and says which variable to set. Errors are shown inline, never swallowed.

### Fault injection

Reuse the three corruptions from `space/app.py`'s `/api/faults` (wrong answer, swapped image, tampered certificate) rather than copy them.
The demo imports that module by path; if importing it pulls in more than it should, the logic moves to a small shared helper that both call. Builder's choice, noted below.

## Testing

- `tests/test_demo.py`: `scene_out` cells reproduce the item (cube count equals `item.answer` for count items), and the same `(family, level, seed)` gives identical bytes twice.
- A regression test that `make()` with and without `scene_out` returns identical `Item` objects for every voxel family.
- `replay` returns the right rows for a known frozen id, and none for an unknown one.
- `/api/ask` with a stub backend: key never appears in any response; cache is bypassed; error paths return an error body.
- Run the existing suite (`pytest -q`, 62 tests) and `python -m thirdangle.gates data/v4` to prove frozen items are unchanged.
- A manual pass in the browser: random seed, typed seed, frozen item, live call.

## Risks

- **Touching the family modules.** Even optional parameters on `make()` sit near frozen-data code. Mitigation: the with/without-`scene_out` equality test plus the v4 gates run.
- **Live call latency and cost.** Opus on a dense sheet can take tens of seconds. Mitigation: explicit Ask button, Direct mode default, visible timer, replay as the fallback on stage.
- **Three.js vendoring.** The file needs to be downloaded once into the repo. I will ask before downloading it.

## Left to the builder

- Exact visual styling of the page (follow `webstudy/` colours and the Third Angle logo in `docs/assets/`).
- Whether fault injection is imported from `space/app.py` or lifted into a shared helper.
- Event payload field names, within the stage list above.
- How the 3D viewer lays out four-object tasks (mirror L6, match options).

## Calls I made (check these)

- Capture scene from inside `make()` instead of a separate `scene_for` function.
- Default model `claude-opus-5-5`; Direct answer mode by default.
- Model call is a separate button, not part of the automatic stage run.
- No 3D and no SVG for the five non-voxel families.
- Port 8765, localhost only, no deployment.
