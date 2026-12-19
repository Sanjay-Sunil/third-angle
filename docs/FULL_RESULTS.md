# Full evaluation results — all models, all families

This is the overview: what was tested, how, and what the numbers say. For *why* a model gets a
given task wrong — the behavioral/mechanistic diagnosis pipeline — see
[`docs/EXPLAINABILITY.md`](EXPLAINABILITY.md). This doc is the results table that pipeline explains.

Live: the **Leaderboard** tab (the 5 v4 families, every model on the identical item set) and the
**Why it failed** tab (the fuller 10-family comparison) on
[thirdangle-study.vercel.app](https://thirdangle-study.vercel.app).

## Models tested

| Model | Vendor | Access | Coverage |
| --- | --- | --- | --- |
| Claude Opus 5.5 / Opus 4.5 | Anthropic | `claude` CLI (frozen v4) + API (other 5 families) | Full, all 10 families |
| Claude Sonnet 5 | Anthropic | API | Full, all 10 families |
| Claude Haiku 4.5 | Anthropic | API | Full, all 10 families |
| Gemini 4 Hydrogen | Google | `agy` (Antigravity) CLI | Frozen v4, 5 families |
| GPT-6 Luna | OpenAI | `codex` CLI | Full, all 10 families |
| GPT-6 Sol | OpenAI | `codex` CLI | Full, all 10 families (416/420; 4 transient timeouts, not quota) |
| GPT-6 Astra | OpenAI | `codex` CLI | Partial (quota-limited, see below) |
| Nemotron 3.5 Super VL (120B) | NVIDIA | API (`nvidia-api` backend) | Full, all 10 families |

GPT-6 Sol and Astra are run through a ChatGPT Plus account's `codex` CLI quota, which is much
smaller than pay-per-token API access and resets on its own schedule (not something this project
controls). `scripts/run_gpt_careful.py` runs them with bounded parallelism and stops issuing new
work the instant a response looks like a usage-limit hit, so coverage grows across whatever windows
are available rather than being blocked on a single long run. Sol's remaining 60 items (`routing`,
`match`, `scale`, `impossible`, `spot`) completed in a single pass well inside the available quota;
the 4 still missing are a transient `codex` workspace reconnect and three timeouts, not a usage
limit. See each table's `n` for exact coverage at the time these numbers were generated.

## Accuracy by family, every model

| Family | Haiku | Sonnet | Opus | Nemotron | GPT-6 Luna | GPT-6 Sol | GPT-6 Astra |
| --- | --- | --- | --- | --- | --- | --- | --- |
| boltcircle | 0% | 0% | 75% | 0% | 8% | 40% | — |
| routing | 0% | 10% | 68% | 5% | 8% | 18% (n=39) | — |
| count | 9% | 16% | 6% | 12% | 66% | 88% | **100%** (n=32) |
| section | 21% | 32% | 25% | 38% | 92% | 88% | 100% (n=4, small sample) |
| assembly | 17% | 29% | 42% | 38% | 25% | 58% | — |
| scale | 29% | 38% | 92% | 20% | 98% | 92% | — |
| match | 30% | 27% | 24% | 36% | 48% | 63% (n=104) | **94%** (n=103) |
| mirror | 33% | 31% | 42% | 47% | 50% | 69% | **92%** (n=36) |
| spot | 48% | 34% | 72% | 32% | 50% | 60% (n=40) | — |
| impossible | 50% | 62% | 57% | 41% | 48% | 57% (n=37) | — |

(`—` = not yet run for that family; GPT-6 Astra's full-suite run was deliberately paused partway
through to conserve CLI quota for the families it hadn't reached yet. GPT-6 Sol is at full coverage
in every family except `routing` (n=39/40) and `impossible` (n=37/40) — the 4 missing responses are
the transient errors noted above, not a quota limit.)

## What stands out

**Nobody solves `boltcircle`.** 0% (Haiku, Sonnet, Nemotron), 8% (Luna), 40% (Sol) — every vendor,
every scale. [`docs/EXPLAINABILITY.md`](EXPLAINABILITY.md) proves why: 92.5-97.5% of wrong answers
across Haiku/Sonnet/Opus are a verified perception failure (the model misreads a quadrant count),
not a reasoning failure, and handing back the correct counts fixes every tier to ~100%. This isn't
"the task is impossible" — it's "every model currently fails the same specific sub-step."

**Bigger isn't uniformly better.** Opus scores *below* Haiku on `count` (6% vs 9%) and `match` (24%
vs 30%). Scale doesn't buy you every family; it buys you some and not others, and which ones differ
by vendor (Opus is strongest on `scale`/`boltcircle`/`spot`, weak on `count`/`match`; the GPT-6
family is the reverse — weak on `boltcircle`/`routing`, very strong on `count`/`section`/`scale`).

**GPT-6 Astra's numbers on `count`/`match`/`mirror` are the most striking result in the whole
table** (100%/94%/92%, all on substantial samples — n=32/103/36, not a fluke of a tiny test). Every
`codex`-backend call is checked for tool use (any detected command execution marks the response as
an error and excludes it from scoring, same check the frozen v4 report uses), so this isn't the
model running code to solve the geometry — it's a genuine, large capability gap on these specific
families relative to every other model tested, including larger Claude and Nemotron models. Worth
confirming once Astra's remaining families finish running.

**Vendor-specific collapse.** Nemotron is unusually strong at `mirror`/`section` relative to its
`boltcircle`/`routing`/`scale` scores; this tracks with the same perception/reasoning split the
explainability pipeline measures elsewhere — different vendors' vision encoders appear to have
different specific blind spots, not a uniform "worse at everything."

## Known data-quality notes

- **Extended-thinking token starvation** (fixed): the `claude-api` and `nvidia-api` backends
  initially could silently burn their entire output budget on hidden reasoning with zero visible
  answer (`finish_reason: "length"`, all tokens spent on `reasoning_tokens`, `content: null`) on
  harder items. Fixed by disabling hidden thinking (`claude-api`) and raising the token budget
  (`nvidia-api`, 6000 tokens, 420s timeout) — see `thirdangle/eval/backends.py`.
- **`codex`'s own top-level errors were previously silently dropped** (fixed): a usage-limit or
  auth-failure message from the CLI's JSON event stream wasn't being read at all, so a dead quota
  looked like a generic "no output" error with unrelated MCP-plugin noise as the only visible
  cause. This is what let an earlier GPT-tier run burn through hundreds of calls against an already
  -exhausted quota before the real cause was found. Fixed in `thirdangle/eval/backends.py`'s
  `CodexCLI._call`.
- **Nemotron has a high unparsed rate on `impossible`/`spot`** even with a larger token budget (not
  a bug — the model appears to genuinely not converge to a final answer line on those two tasks
  more often than others; read as data, not a harness failure).
- All accuracy numbers above are deduplicated by `(item, model, mode, repeat)`, keeping the latest
  record — retries and resumed runs after quota resets don't double-count.

## Reproducing this

```
thirdangle eval --data data/v2 --models claude-api:claude-haiku-4-5-20251001 --modes image
python scripts/run_gpt_careful.py gpt-6-sol --workers 10
python scripts/build_webstudy_metrics.py   # rebuilds the Leaderboard tab's data
python scripts/build_explain_data.py       # rebuilds the Why it failed tab's data
```

See [`docs/EXPLAINABILITY.md`](EXPLAINABILITY.md) for the failure-diagnosis pipeline these results
feed into, and `thirdangle/eval/backends.py` for every model's access path.
