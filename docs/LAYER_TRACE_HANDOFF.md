# Layer-level failure explanation: handoff (19 Dec 2026)

Goal: for the finale, show that with an open-weight model we can say *at which layer* it went wrong,
which API models (Claude/GPT/Gemini) cannot show. One model, end to end: Qwen3.5-4B on this laptop
(RTX 4050, 6 GB).

## What exists

| Piece | Where |
| --- | --- |
| Local pilot (4 items/family, direct mode, 3 Ollama models) | `scripts/local_pilot.py`, `runs/local_pilot_*.jsonl` |
| Full v4 run, Qwen3.5-4B via Ollama, direct + blank image, 400 calls | `runs/local_full/qwen3_5_4b.jsonl` (`.part1.jsonl` = first, partly duplicated attempt) |
| Ollama backend (`ollama:<model>`, greedy, thinking off, `OLLAMA_URL`, default port 11435) | `thirdangle/eval/backends.py` (`OllamaLocal`) |
| **Layer flight recorder** (Hugging Face weights, 4-bit) | `thirdangle/interp/layer_trace.py`, wrapper `scripts/layer_trace.py` |
| **Replay page** (play/scrub layers, attention heatmap, lock-in layer) | `thirdangle/interp/replay.py`, wrapper `scripts/build_layer_replay.py`, output `docs/results/layers/index.html` |
| Recorded traces: 32 items, per-layer JSON + `index.json` + `summary.csv` | `runs/layer_traces/` |

## Run it again

```bash
# weights (once, ~9.6 GB; HF_HUB_DISABLE_XET=1 avoids the stalled-download problem)
HF_HUB_DISABLE_XET=1 .venv/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3.5-4B')"
# GPU must be free: unload Ollama first (6 GB card cannot hold both)
for m in qwen3.5:4b qwen3.5:2b gemma4:e2b qwen3.5:9b; do curl -s http://127.0.0.1:11435/api/generate -d "{\"model\":\"$m\",\"keep_alive\":0}" >/dev/null; done
.venv/bin/python scripts/layer_trace.py --per-family 8          # ~3 s/item, resumes (skips finished items)
.venv/bin/python scripts/build_layer_replay.py                  # then serve docs/results/layers and open index.html
cd docs/results/layers && python3 -m http.server 8765 --bind 127.0.0.1
```

Needs `torchvision` (installed with `uv pip install --python .venv/bin/python torchvision`; torch stays 2.16.0)
and `bitsandbytes` (present). Extra items: `--ids spot-L1-0003,impossible-L1-0003`, other families: `--families`.

## CORRECTION (19 Dec, later): the picture is not used on any family

The first table below (Ollama run, "real vs blank") compared **different prompts**: direct used the no-reasoning
prompt, `blank` used the reasoning prompt, and blank answers were often cut off. That made "impossible 19 vs 8" look
like image use. It is an artifact. Use the matched result instead (new mode `blank_direct` in `thirdangle/eval/run.py`,
HF model in-process via `hf:Qwen/Qwen3.5-4B`, 20 random items per family, seeded; `runs/local_hf/direct_blank.jsonl`):

| Family | Direct | Blank (same prompt, white image) |
| --- | --- | --- |
| boltcircle | 0/20 | 0/20 |
| impossible | 12/20 | 12/20 (it says "possible" for **every** item; 12/20 is the base rate) |
| routing | 0/20 | 2/20 |
| scale | 3/20 | 5/20 |
| spot | 12/20 | 10/20 |

So the final answers do not depend on the drawing, yet the hidden state does change with the picture (blank
divergence 0.3 on boltcircle): the model sees it and then answers from a prior. That is the headline.
Also: stride sampling (every 2nd item) aliases with the item order (gold alternates), use random sampling
(`scripts/local_explain.py` does). The Ollama models are gone from disk (server ran from a temp dir); use the `hf:` backend.
`scripts/local_explain.py` text-mode results from the first pass are invalid (48-token cap truncated the reasoning);
rerun with `--skip-direct --skip-decompose` (budget now 700 tokens and part of the cache key).

## Results so far (first, partly superseded pass: see the correction above)

Full v4 evaluation, Qwen3.5-4B (Ollama GGUF), correct / 40:

| Family | Real image | Blank image |
| --- | --- | --- |
| impossible | 19 | 8 |
| spot | 10 | 5 |
| scale | 6 | 0 |
| bolt circle | 0 | 0 |
| routing | 0 | 1 |

(33 of the 400 calls errored; not yet inspected, likely timeouts on routing images.)

Layer traces (HF 4-bit model, 8 items per family; 32 layers; attention only at the 8 full-attention layers 4, 8, ..., 32):

- **impossible**: the correct token is top-1 at about layer 26 (e.g. `impossible-L1-0003`: " impossible" 21.9%), then "possible" takes over by layer 28 (50.8%) and stays. Same flip on `L1-0001`, `L1-0005`, `L2-0001`. Best "went wrong at layer N" slide.
- **bolt circle**: answers "48" on all six level-1 items and "108" on both level-2 items, whatever the truth. The image strongly changes the hidden state (divergence from blank about 0.3), so it sees the drawing but emits a fixed default; the true first digit reaches rank 2-6 only at layers 31-32.
- **scale**: mostly "B"; divergence from blank about 0.015, so the picture is barely used (1 of 8 right).
- **spot**: divergence about 0.07, 6 of 8 right; the picture is used.

Honest caveats: 8 items per family; 4-bit quantised weights differ from the Ollama GGUF used in the full run; the logit lens
is an untuned readout and unreliable in the middle layers (evidence, not proof); attention maps exist for 8 layers only and
the model puts about 2-9% of its attention on the drawing; the first image patch acts as an attention sink (the page clips
the heatmap scale at the 97th percentile for that reason).

## What is left (in order)

1. `scripts/local_explain.py --n 20 --dn 10` runs the behavioural stages (direct/blank_direct, text, decompose) and
   `scripts/local_explain_report.py` joins them with the layer traces into `docs/LOCAL_MODEL_EXPLANATION.md`
   and `runs/local_hf/report.json`. Check which stages are finished in `runs/local_hf/` (text.jsonl must be redone,
   decompose.jsonl is long: 700 tokens per item) and rerun the report.
2. (done) The 33 errored Ollama calls were "connection refused" while the server was down; Ollama results are superseded.
3. Optional: full runs for `gemma4:e2b` and `qwen3.5:2b` (`scripts/local_pilot.py <model> 40 direct,blank <out>`) for the
   "which model" slide; they were held back to keep the GPU free.
4. Optional: more traces (`--per-family 20`), a GIF/screen recording of the replay for the slides, an "answer
   token vs layer" figure for the deck, a tab on the live site.

## Traps we hit

- Killed background jobs leave half-written files in `runs/cache/`; a rerun then dies with `JSONDecodeError`. Delete the
  empty/invalid cache file and rerun.
- `pkill -f <pattern>` can match your own shell command line and kill it (exit 144); use `pgrep -af "^.venv/bin/python scripts/..."`.
- When extending `input_ids` for a forward pass, extend `mm_token_type_ids` too (Qwen3.5 needs the same length).
- The attentions tuple contains only the full-attention layers; map them with `config.text_config.layer_types`.
- Word answers: the gold token must be tokenised the way the model writes it (leading space), else `p_gold` is 0.
- HF downloads can stall on the xet backend; restart with `HF_HUB_DISABLE_XET=1` (it resumes).

## Session end state (usage limit reached, 19 Dec ~21:30)

Done: matched blank control (200 items), text control (20 items, 700-token budget), decompose (up to 20 items, check
`wc -l runs/local_hf/decompose.jsonl`; if short, rerun `scripts/local_explain.py --n 10 --dn 10 --skip-direct`: the
model replies are cached in runs/cache so it is fast), report in `docs/LOCAL_MODEL_EXPLANATION.md` and
`runs/local_hf/report.json`. Rebuild it with `scripts/local_explain_report.py`.
Trap: never `git pull --autostash`/stash while a job appends to a file under runs/: the file is replaced and the job's
later rows are lost (this happened to decompose.jsonl once).
Left: read the report, pick slides (impossible-L1-0003 layer-26 flip; bolt circle fixed "48" despite image divergence),
optional Gemma/Qwen-2B comparison, optional more traces, optional deck/site tab.

## Update (19 Dec, evening): local-model work closed out

- Traces extended to 20 items per family (80 total, `runs/layer_traces/`, ~4 s/item). Impossible: 9 of 10 wrong answers
  had the right token top-1 at some layer (median lock-in layer 28); boltcircle: 0 of 20, right token never on top.
- Figures: `scripts/build_layer_figures.py` -> `docs/results/layers/fig_flip.png`, `fig_picture_effect.png`, `fig_gold_rank.png`.
  Replay page rebuilt with all 80 items.
- Jury deck: new slide 10 "Inside an open model" (deck is now 17 slides; slides after 9 moved down by one); slides 9 and 15 text
  corrected; PDF re-exported. `docs/FINALE.md` 4:15-4:30 beat now points at it.
- Decompose parser fixed (branch `fix-decompose-parsing`); stage 2 graded on all 20 rows.
- Model comparison (Qwen3.5-2B, Gemma-4-E2B, matched direct + blank, 20 per family, `--model`/`--direct-only` flags on
  `scripts/local_explain.py`): see `docs/LOCAL_MODEL_COMPARISON.md`.
- Still open, needs Kaggle GPU, not local: fine-tuning, per-layer weight change, repeat-ask test.

## Update (19 Dec, night): tests for "what to change" (1, 2, 3)
Report: `docs/WHERE_TO_INTERVENE.md`. Scripts: `scripts/resolution_check.py`, `build_probe_data.py`, `layer_probe.py`, `layer_probe_fit.py`,
`layer_probe_controls.py`, `layer_patch.py`. Results: `runs/probe/`, `runs/local_hf_res/`. Resolution does not help; the count is readable
from the answer-position state at every layer (error ~1.3 holes) while the model's answer misses by ~38; picture states steer the answer in
layers 1-21. Caveat: count ~ total ink on level 1. Gemma-4-E2B not run (4.4 GiB embedding table; offload failed). Test 4 (LoRA) is Kaggle.
`runs/probe/patch_results_v1_metric_flawed.json` is a first patching run with a wrong metric, kept only for the record.
