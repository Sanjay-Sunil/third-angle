# Model failure explainability

Accuracy numbers say *that* a model failed. This pipeline says *where*, with each stage checked
against the generator's own ground truth, not just read from the model's narration of itself.

Live demo: the **Why it failed** tab on [thirdangle-study.vercel.app](https://thirdangle-study.vercel.app),
built by [`scripts/build_explain_data.py`](../scripts/build_explain_data.py) from the run files
listed in each section below.

## The pipeline

For any item a model got wrong, run it through these stages in order. Stop early when a stage says
the next one wouldn't tell you anything new.

### 1. Blank-image gate — is it using the image at all?

Same question, real drawing replaced by a plain white image the same size
([`thirdangle/eval/run.py`](../thirdangle/eval/run.py), `mode="blank"`). If accuracy barely drops,
the model is answering from the question text regardless of what's drawn — a family in that state
isn't worth decomposing further; a chain diagnosis there would measure guesswork, not perception.
`thirdangle.eval.diagnose.blank_gate(real_acc, blank_acc)` makes this call mechanically (default
threshold: a 5-point drop).

Cheap, runs on all 10 families. Current data: `runs/full_blank.jsonl` (Haiku, Sonnet).

### 2. Certificate / chain grading — which step broke?

Every family's generator already proves its own answer; the idea here is to make that proof
*legible as an intermediate the model must also produce*, then diff the model's intermediate
against the generator's, cell by cell. A wrong final answer then splits into:

- **perception failure** — one or more intermediate steps don't match the true value
- **combination failure** — every step is right, the final answer is wrong anyway (it can see the
  geometry, it can't integrate it)
- **unparsed** — it never produced a parseable intermediate

This needs one thing per family that doesn't come for free: a `text_only` field on the `Item` that
states the generator's true intermediate value(s) in a fixed, parseable format (it already exists
for every family as the causal-fix control text — see stage 3 — so adding structure to it is the
only new work).

| Family | Chain | Steps | Status |
| --- | --- | --- | --- |
| `count` | FRONT/TOP/RIGHT silhouette grids | 3 | **Done.** [`thirdangle/eval/certify_grade.py`](../thirdangle/eval/certify_grade.py), data in `runs/count_decompose.jsonl` |
| `boltcircle` | quadrant hole/tooth counts (3→6→9→12 o'clock) | 4 | **Chain built + unit-tested** ([`thirdangle/families/boltcircle.py`](../thirdangle/families/boltcircle.py)'s `quadrant_counts`, [`thirdangle/eval/diagnose.py`](../thirdangle/eval/diagnose.py)'s `BOLTCIRCLE_CHAIN`), no model run yet |
| `scale` | the one measured length ratio | 1 | **Chain built + unit-tested** (`SCALE_CHAIN`, 3% tolerance since it's a measurement, not a count), no model run yet |
| other 7 | — | — | not designed yet; see "What's open" below |

`count`'s chain predates the generic framework and keeps its own regex parser
(`thirdangle/eval/certify_grade.py`); `boltcircle` and `scale` are the first two built on the
generalized `thirdangle.eval.diagnose.Chain` interface, which any new family can register with
(an ordered list of step names, a regex to pull each step's true value out of `text_only`, and a
regex to pull the model's own transcription of each step out of a `decompose`-mode response —
`thirdangle.eval.run.DECOMPOSE_PROMPTS` has the per-family prompt that asks for it).

To actually populate the `boltcircle`/`scale` rows, run eval in `decompose` mode over those
families and grade with `thirdangle.eval.diagnose.grade_record`/`summarize_chain` — this needs new
model calls (not free, unlike everything else in this doc) and hasn't been run yet; see "What's
open."

### 3. Causal fix — prove the diagnosis, don't just assert it

Hand the model its own `text_only` field — the correct intermediate(s), as plain text, no image —
and see if it now gets the final answer right (`mode="text"` in `thirdangle/eval/run.py`). This is
a controlled intervention with a measured before/after, not a guess: if perception really was the
bottleneck, accuracy should jump; if it doesn't, the real bottleneck is downstream (combination),
and stage 2's "combination failure" share should already have said so.

Current evidence (`count` only): Haiku 0% → 81.25%, Sonnet 25% → 100%, Opus 100% → 100% (already
maxed) — `runs/count_text.jsonl` vs `runs/count_decompose.jsonl`.

### 4. Self-breakdown — cheap, family-agnostic, but a self-report

Every item a model got wrong is sent back once more with one instruction: break your own
reasoning into explicit sub-questions, answer each, then combine them
(`mode="breakdown"` in `thirdangle/eval/run.py`; the prompt itself,
[`BREAKDOWN`](../thirdangle/eval/run.py), is family-agnostic, so this needs no per-family chain and
already covers all 10 families). `thirdangle.eval.diagnose.breakdown_summary` reports how many of
those wrong answers the model corrected on its own just by being made to show its work.

This is *not* checked against a certificate — it's the model's own narration of its reasoning,
which may not reflect what actually happened the first time. Read a high self-correction rate as
"more structure might have helped," never as proof of the original cause; stage 2 is the stage
that proves it.

Already run, all 10 families, Haiku + Sonnet: `runs/breakdown_haiku.jsonl` (1208 records),
`runs/breakdown_sonnet.jsonl` (596 records), collected by
[`scripts/cot_breakdown.py`](../scripts/cot_breakdown.py). Summarized into
`webstudy/explain_data/summary.json`'s `breakdown_self_correction` table by
`scripts/build_explain_data.py`, shown on the live site.

### 5. Mechanistic cross-check — open-weight models only

Claude/GPT/Gemini give no internals over an API; this stage runs on Qwen2.5-VL-3B-Instruct, where
the weights are local:

- **Attention rollout**: average attention from every generated answer token back onto the image's
  patch grid, bucketed by which drawn view (front/top/right) each patch falls under
  ([`scripts/qwen_attention_case_study.py`](../scripts/qwen_attention_case_study.py)).
- **Logit lens**: decode every layer's hidden state through the model's own final norm + unembedding
  to see which layer first commits to a (wrong) digit
  ([`scripts/qwen_logit_lens.py`](../scripts/qwen_logit_lens.py)).

This corroborates stage 2's behavioral "perception failure" finding with an internal signal, on the
one model where that's possible. It doesn't generalize to the closed models being benchmarked —
it's independent evidence of the same failure mode, not a replacement for stages 1-4.

## What's open

- **`boltcircle`/`scale` decompose + causal-fix runs.** The chains exist and are unit-tested
  against hand-written mock responses (`tests/test_diagnose.py`), but populating the actual
  `webstudy/explain_data/summary.json` rows needs a real `decompose`-mode + `text`-mode eval run
  over those two families (`thirdangle eval --data <dir> --models <...> --modes decompose,text`).
  That's new model spend, not covered by any data already collected — get budget sign-off before
  running it (current project budget: $50 total, ~$25+ already spent as of the last full-coverage
  sweep).
- **Chains for the other 7 families** (`routing`, `section`, `assembly`, `match`, `mirror`, `spot`,
  `impossible`) aren't designed. Each has a natural decomposition (routing: junction-by-junction
  trace; section: which edges the cutting plane crosses; assembly: candidate piece orientation;
  match/mirror: already have view-based `text_only`, closest to `count`'s chain; spot: per-candidate
  description; impossible: per-joint local consistency), but each needs its own `text_only` format
  and regex pair, the same shape of work just done for `boltcircle`/`scale`. Lowest-effort next:
  `match`/`mirror`, since their `text_only` is already view-structured like `count`'s.
- **Opus breakdown data** doesn't exist (`runs/breakdown_opus.jsonl` was never run) — Opus is
  already strong enough on most families that self-correction data is lower priority there.
