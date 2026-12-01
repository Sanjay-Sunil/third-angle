# Third Angle

**A visual task factory that draws engineering parts the way a drafting textbook does, asks the questions a
machinist must get right, and proves with a solver that each drawing decides its answer.**
Built for the Innodata AI Hackathon 2026, Track 2 (Visual Task Factory).

Frontier models read clean charts and gauges at 90-100% (other teams' results). Engineering drawings are
different: reading them needs mental rotation, telling a part from its mirror image, and combining three
2D views into one 3D object. Third Angle generates those tasks without limit, from a seed, and measures
where models break.

## Results so far (v2 dataset, 172 certified items; full report: `docs/results/index.html`)

![Accuracy by difficulty](docs/results/accuracy_by_level.png)

| Model (via CLI) | Mirror | Match (views to isometric) | Count |
| --- | --- | --- | --- |
| Gemini 4 Hydrogen (`agy`) | 93% overall: 100% on L1-L4, 80% on L5, 67% on L6 | 88% (L1 100%, L3 81%) | 94% (L4 88%) |
| GPT-6 Luna (`codex`, levels 3+) | 33% (L6 17%, below chance) | 31%; 0/12 under circular eval | 75% |
| Claude Opus (pilot, levels 3-4) | 8/8 | 5/8 | - |
| Claude Sonnet / Haiku (pilot) | about chance, answers "mirror" almost always | 1/8, 3/10 | - |

- Difficulty dials bite even on the strongest model: Gemini 4 Hydrogen falls from 100% (mirror L1-L4) to 80% (L5, line drawing from a new viewpoint) and 67% (L6, odd one out); small samples (n=3-6), so treat as a trend.
- The task separates frontier models sharply: one model is near the ceiling while another is below chance on the same certified items.
- Overconfidence: GPT-6 Luna said 80%+ confidence on 17 wrong match answers.
- Position bias: under MMBench-style circular evaluation (each match item asked with all 4 option orders), GPT-6 Luna solved 0 of 12.

## Quick start

```bash
uv venv .venv -p 3.11 && . .venv/bin/activate
uv pip install -e ".[dev]"
thirdangle generate --out data/demo --per-level 10 --photo-twins 2   # certified items in seconds
python -m thirdangle.gates data/demo                               # model-free validation + fault injection
thirdangle eval --data data/demo --models claude:haiku,claude:sonnet --modes image,text,blind
thirdangle report --runs runs/pilot.jsonl
thirdangle study --data data/demo --out out/study                  # human-baseline page (open index.html)
pytest -q
```

Models are driven through their logged-in command-line tools (`claude`, `codex`, `gemini`); no API keys.
Each call runs in an empty temp directory. The claude backend sends the image inline with all tools
disabled, so the model cannot read the dataset or its answers.

## Task families

| Family | Question | Skill | Answer | Certificate (model-free) |
| --- | --- | --- | --- | --- |
| Mirror (F3) | Is B the same object as A rotated, or its mirror image? | Mental rotation, chirality | same / mirror (50:50) | Part is chiral; two independent solvers agree (canonical form over 24 rotations; signed-permutation search with determinant sign); every cube visible in both pictures |
| Match (F2) | Which isometric (A-D) shows the part in this three-view drawing? | View-to-3D correspondence | letter | Each distractor provably draws differently in at least one view (exact visible-edge comparison), is not the same part rotated, and looks different (raster diff) |
| Count (F1) | How many cubes make the part? | Combining three views | integer | CP-SAT proves min = max cubes over every part that fits the three silhouettes, and equals the generator's count |

## Difficulty dials

| Dial | Range |
| --- | --- |
| Complexity | 4 to 18 cubes; 4 or 5 arms for mirror figures |
| Rotation (mirror) | about the vertical axis, about one axis, any of the 23 rotations |
| Distractors (match) | mirror image and one-cube-moved near misses |
| Projection convention | third angle (US) or first angle (ISO, Indian SP 46), with the ISO symbol |
| Medium | clean vector, photocopy, phone photo of a printout (paired twins, same answer) |

## Validity evidence

- **Gates** (`thirdangle/gates.py`): image hash, rebuild-from-seed byte identity, certificate checks,
  answer balance.
- **Fault injection**: wrong answers, swapped images and tampered certificates must all be caught.
- **Controls**: no image (blind), geometry as text (separates seeing from reasoning), answer bias,
  repeat consistency, verbalised-confidence calibration (ECE, confidently-wrong rate).
- **Human baseline**: the same items through an offline study page (`thirdangle study`).

## Reuse: add a family

A family is one module with a `make(seed, level, out_dir, idx) -> Item` function that samples a scene,
renders it, writes the question, solves it independently and records a certificate. See
`thirdangle/families/count.py` (about 60 lines).

## Limitations

- Parts are unit-cube (voxel) solids, not general CAD geometry with curves and holes.
- The count certificate uses silhouettes only (conservative): items whose count needs hidden-line
  information are dropped rather than labelled.
- The mirror visibility certificate checks that every cube shows a face; it does not rule out a
  differently shaped hidden interior (the classic Shepard-Metzler assumption).
- Model access is through CLI subscriptions, so model versions follow what each CLI serves that day.

## Repository map

`thirdangle/voxel.py` geometry · `render.py` exact line drawings · `certify.py` CP-SAT and solvers ·
`families/` tasks · `degrade.py` medium dial · `gates.py` validation · `eval/` backends, runner, scores ·
`study.py` human baseline · `report.py` charts · `docs/PROGRESS.md` build log.
