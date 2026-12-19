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
| `boltcircle` | quadrant hole/tooth counts (3→6→9→12 o'clock) | 4 | **Done.** `runs/chains_decompose.jsonl`, graded by [`thirdangle/eval/diagnose.py`](../thirdangle/eval/diagnose.py)'s `BOLTCIRCLE_CHAIN` |
| `scale` | the one measured length ratio | 1 | **Done.** `runs/chains_decompose.jsonl`, `SCALE_CHAIN` (3% tolerance since it's a measurement, not a count) |
| other 7 | — | — | not designed yet; see "What's open" below |

`count`'s chain predates the generic framework and keeps its own regex parser
(`thirdangle/eval/certify_grade.py`); `boltcircle` and `scale` are the first two built on the
generalized `thirdangle.eval.diagnose.Chain` interface, which any new family can register with
(an ordered list of step names, a regex to pull each step's true value out of `text_only`, and a
regex to pull the model's own transcription of each step out of a `decompose`-mode response —
`thirdangle.eval.run.DECOMPOSE_PROMPTS` has the per-family prompt that asks for it).

`text_only` for these two didn't exist on the frozen `data/v4` (it was added to the generator
after that set was certified), so [`scripts/patch_text_only.py`](../scripts/patch_text_only.py)
rebuilds both families from their stored per-item seeds into `data/v4_chains` — verified
byte-identical images for all 80 items (0 mismatches) — and only adds the new field, without
touching the frozen dataset. Ran `decompose` and `text` mode over `data/v4_chains`, Haiku/Sonnet/
Opus (`runs/chains_decompose.jsonl`, `runs/chains_text.jsonl`):

| Family | Model | Final acc | Perception failure | Combination failure | Unparsed |
| --- | --- | --- | --- | --- | --- |
| boltcircle | Haiku | 0% | **92.5%** | 0% | 7.5% |
| boltcircle | Sonnet | 0% | **97.5%** | 0% | 2.5% |
| boltcircle | Opus | 5% | **95.0%** | 0% | 0% |
| scale | Haiku | 20% | 62.5% | 17.5% | 0% |
| scale | Sonnet | 47.5% | 52.5% | 0% | 0% |
| scale | Opus | 17.5% | 70.0% | 12.5% | 0% |

Boltcircle is the cleanest result in the whole pipeline: 92.5-97.5% perception failure across
*all three tiers, including Opus*, essentially zero combination failures. Scaling up tiers doesn't
fix it, because it was never a reasoning problem. The causal fix confirms it:

| Family | Model | Own perception (image) | Given correct steps (text) |
| --- | --- | --- | --- |
| boltcircle | Haiku | 0% | **100%** |
| boltcircle | Sonnet | 0% | **92.3%** |
| scale | Haiku | 28.6% | **100%** |
| scale | Sonnet | 38.5% | **100%** |

Handing back the quadrant counts (or the one ratio) as plain text takes every tier to ~100%. Same
proof as `count`'s causal fix, now on a family where the model doesn't even get the final answer
right by chance (`boltcircle`'s answer space is 61-140, so 0% isn't surprising — but 0%
*explained*, with a measured and reversible cause, is the point).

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

Already run, all 10 families, Haiku + Sonnet: `runs/breakdown_haiku.jsonl` (302 records, one per
wrong item), `runs/breakdown_sonnet.jsonl` (298 records), collected by
[`scripts/cot_breakdown.py`](../scripts/cot_breakdown.py). Summarized into
`webstudy/explain_data/summary.json`'s `breakdown_self_correction` table by
`scripts/build_explain_data.py`, shown on the live site.

One finding from this stage that stage 2 later confirmed: across all 64 `boltcircle` breakdowns
that produced a parseable number (Haiku: 24, Sonnet: 40), **zero overcounted** — every miss was a
undercount, mean ratio to the true count ~0.50 (Haiku) / ~0.73 (Sonnet). That's a one-sided bug,
not noisy guessing, and it's the same mechanism stage 2's verified grading later pinned down: the
model counts one visible arc and doesn't correctly extrapolate it around the full circle.

### 5. Mechanistic cross-check — open-weight models only

Claude/GPT/Gemini give no internals over an API; this stage runs on Qwen2.5-VL-3B-Instruct, where
the weights are local:

- **Blank-image control** (stage 1, but worth restating here): on `count`, Qwen answers the exact
  same literal digit, instantly, whether shown the real drawing or a plain white image — 13 of 16
  wrong answers were the literal constant "10," regardless of the true count. Not a perception
  error; it never attempted the task.
- **Attention rollout**: average attention from every generated answer token back onto the image's
  patch grid, bucketed by which drawn view (front/top/right) each patch falls under
  ([`scripts/qwen_attention_case_study.py`](../scripts/qwen_attention_case_study.py)). Attention
  *does* shift per image (so the visual signal reaches the network) — it's ignored at generation.
- **Logit lens**: decode every layer's hidden state through the model's own final norm + unembedding
  to see which layer first commits to a (wrong) digit
  ([`scripts/qwen_logit_lens.py`](../scripts/qwen_logit_lens.py)). The correct digit never becomes
  legible at any of the 36 layers; the wrong one appears only at the final step.

Put together: Qwen's failure on `count` isn't "it looked and misread" (the closed models'
pattern) — it's "it never computed an answer at all," a template-triggered default dressed up as a
response. This corroborates stage 2's behavioral "perception failure" finding for the *closed*
models with an internal signal on the one model where that's possible, but the mechanism itself
is different: it doesn't generalize to Claude/GPT/Gemini, which the blank-image gate (stage 1)
shows *are* at least using the image on `count` (real accuracy well above blank accuracy there).

## What's open

- **`boltcircle`/`scale` decompose + causal-fix runs: done.** See the tables above —
  `runs/chains_decompose.jsonl` and `runs/chains_text.jsonl`, Haiku/Sonnet/Opus, built from
  `data/v4_chains` (a `text_only`-patched copy of the frozen `data/v4`, see stage 2).
- **GPT-6 tiers (astra/sol/luna via the `codex` CLI).** In progress, deliberately throttled: the
  `codex` backend now surfaces the CLI's own top-level `error`/`turn.failed` events (previously
  silently dropped, which is what let an earlier pass burn through hundreds of calls against a
  dead ChatGPT Plus quota before the real cause was found), and `scripts/run_gpt_careful.py` stops
  issuing new work the moment one of those looks like a usage-limit hit instead of continuing to
  exhaust it. `luna` and `sol` are complete (420/420 and 416/420 -- the remaining 4 are a transient
  `codex` workspace reconnect and three timeouts, not a quota limit); `astra` is still partial (4 of
  10 families) and resumes each time its quota resets.
- **Chains for the other 7 families** (`routing`, `section`, `assembly`, `match`, `mirror`, `spot`,
  `impossible`) aren't designed. Each has a natural decomposition (routing: junction-by-junction
  trace; section: which edges the cutting plane crosses; assembly: candidate piece orientation;
  match/mirror: already have view-based `text_only`, closest to `count`'s chain; spot: per-candidate
  description; impossible: per-joint local consistency), but each needs its own `text_only` format
  and regex pair, the same shape of work just done for `boltcircle`/`scale`. Lowest-effort next:
  `match`/`mirror`, since their `text_only` is already view-structured like `count`'s.
- **Opus breakdown data** doesn't exist (`runs/breakdown_opus.jsonl` was never run) — Opus is
  already strong enough on most families that self-correction data is lower priority there.
