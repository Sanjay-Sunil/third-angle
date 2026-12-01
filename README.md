# Third Angle

**A visual task factory for engineering drawings. It draws parts the way a drafting textbook does,
asks the questions a machinist must get right, and proves with a solver that every drawing decides
its answer.**

Innodata AI Hackathon 2026 · Track 2 (Visual Task Factory) · Team KKCA:
Sanjay S, Johnston Purathoor Saji, Abhijith Ambadi, Nevil Mathew Sanish.

Frontier models read clean charts and gauges at 90-100%. Engineering drawings ask for something else:
combining three 2D views into one 3D part, mental rotation, and telling a part from its mirror image.
Errors there mean a wrong part gets made. Third Angle generates these tasks without limit from a seed,
certifies each one without any model, and measures where models break.

## Results

Dataset v2: 172 certified items (plus 28 extra hard mirror items). Full report with charts, calibration
and a failure gallery: [`docs/results/index.html`](docs/results/index.html).

![Accuracy by difficulty](docs/results/accuracy_by_level.png)

| Model (run through its CLI) | Mirror L1-4 | Mirror L5-6 | Match L3-4 | Count L3-4 |
| --- | --- | --- | --- | --- |
| Gemini 4 Hydrogen (`agy`) | 22/22 | 21/23 | 42/52 (81%) | 15/16 |
| GPT-6 Luna (`codex`) | 5/12 | 3/12 (below chance) | 16/52 (31%) | 12/16 |

Pilot (48 items, levels 3-4): Claude Opus 8/8 mirror and 5/8 match; Claude Sonnet and Haiku near chance,
answering "mirror" on almost every mirror item.

What the numbers show:
- **Same certified items, opposite outcomes.** One frontier model is near the ceiling; another is at or
  below chance. Matching three views to a 3D part is the hardest family for every model.
- **Position bias.** Under circular evaluation (each match item asked with all 4 option orders, as in
  MMBench), GPT-6 Luna solved 0 of 12 items.
- **Overconfidence.** GPT-6 Luna stated 80%+ confidence on 17 wrong match answers.
- **Humans.** A live study collects human answers on the same items: https://thirdangle-study.vercel.app

## Quick start

```bash
uv venv .venv -p 3.11 && . .venv/bin/activate
uv pip install -e ".[dev]"
thirdangle generate --out data/demo --per-level 10 --photo-twins 2 --first-angle-mix --circular
python -m thirdangle.gates data/demo        # model-free validation + fault injection
thirdangle eval --data data/demo --models agy:gemini-4-hydrogen-medium --modes image,blind,swap
thirdangle report --runs runs/v2.jsonl
thirdangle harbor --data data/demo --out out/harbor   # export as Harbor tasks
pytest -q                                   # 40 tests
```

Models run through their logged-in command-line tools (`claude`, `codex`, `agy`) in empty temporary
directories; the claude backend sends the image inline with every tool disabled. Models never see the
dataset or its answers. Every response is cached by a hash of model, prompt and image.

## How it works

1. **Generate.** A seed builds a voxel part (Shepard-Metzler arm figures or milled block parts).
2. **Render.** An exact renderer draws three-view sheets (visible lines from depth jumps, hidden lines
   dashed from 3D feature edges, first- or third-angle layout with the ISO symbol) and shaded or
   line-only isometrics.
3. **Ask and certify.** Each family writes a question and proves its answer without any model.
4. **Validate.** Gates rebuild every item byte-for-byte from its seed and check every certificate.
5. **Measure.** Models and humans answer the same frozen items; the report shows accuracy by
   difficulty with 95% Wilson intervals.

### Task families

| Family | Question | Skill | Certificate |
| --- | --- | --- | --- |
| Mirror (6 levels) | Is B the same object rotated, or its mirror image? L6: which of four is the mirror? | Mental rotation, chirality | Part is chiral; two independent solvers agree (canonical form over 24 rotations; signed-permutation search with determinant sign); every cube visible |
| Match (4 levels) | Which isometric (A-D) shows the part in this three-view drawing? | Views to 3D | Every distractor provably draws differently in some view (exact edge comparison), is not the same part rotated, and looks different (raster check) |
| Count (4 levels) | How many cubes make the part? | Combining views | CP-SAT proves min = max cubes over every part that fits the silhouettes |

### Difficulty dials

Complexity (4-18 cubes, 4-5 arms) · rotation (vertical axis, one axis, any of 23) · shading and viewpoint
(L5 line drawing from a new viewpoint) · format (L6 odd one out) · projection convention (third angle, or
first angle as in the Indian standard SP 46) · medium (clean, photocopy, phone photo of a printout; same answer).

### Validity evidence

- 172/172 items pass every gate ([`runs/gates_v2.json`](runs/gates_v2.json)); fault injection catches
  15/15 corrupted items (wrong answer, swapped image, tampered certificate).
- Controls: no image, wrong image, geometry as text, reworded question, circular option order.
- Scores: accuracy with Wilson intervals, PIA (position-bias adjusted), answer bias, calibration (ECE,
  confidently-wrong rate), repeat consistency.
- Harbor export: oracle scores 1.0 and no-op 0.0 on every task (tested).

## Reuse

A family is one module with `make(seed, level, out_dir, idx) -> Item`: sample a scene, render it, ask,
solve independently, record a certificate. See [`thirdangle/families/count.py`](thirdangle/families/count.py).

## Limitations

- Parts are unit-cube solids, not general CAD with curves and holes.
- The count certificate uses silhouettes only, so it is conservative: undecidable counts are dropped.
- The mirror visibility check rules out hidden cubes, not hidden interiors (the Shepard-Metzler assumption).
- Cells at the hardest levels hold 12-26 items; the main run covers two vendors because of CLI quotas.
- Model versions are whatever each CLI served on 1-2 Dec 2026.

## Repository

| Path | Contents |
| --- | --- |
| `thirdangle/` | generator, renderer, certificates, families, gates, eval backends, report, Harbor export |
| `tests/` | 40 tests |
| `data/v2`, `data/v2x`, `data/pilot` | frozen datasets with SHA-256 manifests |
| `runs/` | every model response (JSONL) and the gate report |
| `docs/results/` | HTML report and charts |
| `webstudy/`, `supabase/` | hosted human study (Vercel + Supabase, one response per email) |
| `submission/` | portal text, deck content, video script |

MIT licence.
