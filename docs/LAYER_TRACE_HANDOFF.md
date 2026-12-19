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

## Results so far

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

1. Run the five-stage failure explanation (`docs/EXPLAINABILITY.md`) on the failing items and cross-reference per item
   with the layer trace (blank gate, chain grading for boltcircle/scale, causal-fix text, then the layer evidence).
2. Look at the 33 errored calls in `runs/local_full/qwen3_5_4b.jsonl` (`error` field).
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
