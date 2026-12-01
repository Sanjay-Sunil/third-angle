# Deck content (paste into the mandatory Hack2Skill template)

Eleven slides, one idea each. Numbers come from `docs/results/` (update from the latest report before
submitting). `[HUMAN]` marks a number we fill in once the human study comes back.

## 1. Title
**Third Angle**: proof-carrying engineering-drawing tasks for multimodal AI.
Team KKCA (Sanjay S, Johnston Purathoor Saji, Abhijith Ambadi, Nevil Mathew Sanish) · Track 2, Visual Task Factory · Innodata AI Hackathon 2026.

## 2. Problem
- Frontier models read clean charts and gauges at 90-100%, as other teams have shown.
- Engineering drawings run manufacturing. Reading them needs mental rotation, telling a part from its
  mirror image, and combining three 2D views into one 3D object.
- Reconstructing a legacy drawing takes engineers 4-40 h (AI Review survey, 2026); companies such as
  Werk24 sell drawing reading. A model that misreads a mirror-image part makes the wrong part.

## 3. What we built (one line + diagram)
A factory: seed → voxel part → exact line drawing → question → **solver proof** → frozen set → models
and humans → report. Use the pipeline diagram from the plan doc.

## 4. Task families (variation, 20%)
| Family | Skill | Answer |
| --- | --- | --- |
| Mirror or rotation (6 levels incl. odd one out) | mental rotation, chirality | same/mirror, A-D |
| Views to isometric | three views → 3D | A-D |
| Count from three views | combining views | integer |
Dials: complexity, rotation type, shading and viewpoint, first-angle (Indian SP 46) or third-angle
projection, photocopy or phone-photo medium.

## 5. Validity (25%): every item carries a proof
- Mirror: two independent solvers (canonical form over 24 rotations; signed-permutation determinant).
- Count: CP-SAT proves min = max cubes over every part that fits the drawing.
- Match: every distractor provably draws differently in some view, and looks different.
- Gates rebuild every item byte-for-byte from its seed: 172/172 pass; fault injection 15/15 caught.

## 6. Evaluation design (beyond accuracy)
Circular evaluation (MMBench), position-bias-adjusted accuracy (PIA), no-image and wrong-image controls,
geometry-as-text control (seeing vs reasoning), reworded-question agreement, stated-confidence
calibration (ECE, confidently-wrong rate), human baseline. Models run through logged-in CLIs in empty
sandboxes: they cannot see the answers.

## 7. Headline result
Put `docs/results/accuracy_by_level.png` here.
- Gemini 4 Hydrogen: 22/22 mirror L1-4, 21/23 mirror L5-6, 81% match L3-4, 15/16 count L3-4.
- GPT-6 Luna: mirror 33%, match 31%; **0 of 12** match items correct under all four option orders.
- Same certified items: one frontier model near the ceiling, another at chance.

## 8. Failure analysis
- Overconfidence: GPT-6 Luna claimed 80%+ confidence on 17 wrong match answers.
- Answer bias: Claude Sonnet and Haiku answered "mirror" on almost every mirror item.
- Show 2 gallery items from the report where models fail and humans succeed.

## 9. Humans vs models
`[HUMAN]` accuracy and median seconds per family, next to the best model.

## 10. Impact and reuse (15%)
- Drawing QA, quoting and drawing-to-CAD depend on exactly these skills.
- One command makes hundreds of fresh certified items in seconds, so the set cannot be memorised.
- A new family is one module (sample, render, question, solve, certify). Items also export as Harbor tasks.

## 11. Limitations and next steps
Voxel parts only (no curves or holes); count certificate is conservative (silhouettes); small samples at
the hardest levels; two vendors in the main run. Next: curved CAD parts, section views, larger human study.
