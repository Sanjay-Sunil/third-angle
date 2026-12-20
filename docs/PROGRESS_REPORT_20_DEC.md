# Progress report: work after commit `7a9f00c` (20 Dec 2026)

Scope: Qwen3.5-4B only. Goal: fine-tune it with LoRA on the bolt-circle factory data and study which layers change.
**Honest summary: the pipeline is written and was smoke-tested on a free Colab T4. The full run has NOT been executed, so there is no
fine-tune result yet.** Nothing in this report is a fine-tune outcome.

## 1. Where we started
`main` at `7a9f00c` already had: decompose-parser fix, 80 layer traces, slide figures, deck slide 10, the layer story page,
the Qwen-2B comparison, and the resolution / probe / patching tests with `docs/WHERE_TO_INTERVENE.md`.
Finding so far (measured, earlier): the model sees the drawing but answers a fixed number; the count is readable at the answer
position at every layer (error about 1.3 holes vs the model's own miss of about 38); resolution does not help.

## 2. What was done after that commit

### 2.1 Accounts and tools
- Installed the Kaggle command-line tool (2.2.5; needed the extra `six` package) and the official Google Colab CLI (`google-colab-cli` 0.8.1).
- Kaggle login works through a token the user placed in a local `.env` (gitignored, mode 600). No token is in any committed file (scanned).
  A token was pasted into chat once; it was not used or saved, and the user was told to revoke it.
- Colab login was done by the user through Google's own sign-in.
- Confirmed the Gemma-3-4B model exists on Kaggle Models (not used; the project was narrowed to Qwen3.5-4B only).

### 2.2 One script for the whole experiment: `finetuning/kaggle/qwen4b/run.py`
Stages, each printing `[HH:MM:SS][STAGE] ...` lines so a live log is readable from outside:
1. SETUP: install packages, GPU check, dataset hash check against the frozen record.
2. BASE: baseline of the untouched model on T2, T4 blank, T1, T3; most-common-answer baseline (G2); repeat-ask noise floor (G6).
3. TRAIN: LoRA rank 16, alpha 32, dropout 0.05 on 128 modules (21.2M trainable parameters, kept in fp32), learning rate 1e-4 cosine,
   effective batch 16, seed 42, loss on the answer tokens only, fp16 compute, gradient checkpointing.
4. TUNED: the same evaluations on the tuned model, plus the direct prompt.
5. SCORE: the frozen success rule S1 to S5, the outcome label, and the perception share (same grader logic as `thirdangle/eval/diagnose.py`).
6. LAYERS: weight change per layer and module; layer probes at the colon before each quadrant count and the total, base vs tuned, with a blank-picture control.
Outputs: `scores.json`, `per_item.jsonl`, `diagnose.json`, `probes.json`, `weight_delta.json`, `notes.md`, plots.

**Deviation from the frozen plan (recorded by the script in its notes):** trains on 1,000 of the 3,000 items because of the time limit.
Not done by this script: attention maps, logit lens, answer-only ablation, patching, choosing the checkpoint by validation loss.

### 2.3 Resume and recovery (asked for by the user)
- The script saves every finished evaluation and a training checkpoint every 10 steps into a `state` folder, and on start it
  skips finished work and continues training from the last checkpoint. It can also import a state folder from another session
  (`/content/resume/state` on Colab, a dataset folder named `state` on Kaggle).
- `scripts/colab_sync.sh` copies that state to `runs/colab_state/` on this laptop every 2 minutes (checkpoint every 8).
- `scripts/colab_launch.sh` starts a Colab session, keeps it alive with a heartbeat, uploads the dataset in parallel, runs the script
  in the background on the VM, syncs state, and fetches the log every 20 seconds.
- **Not yet proven:** no real resume was ever exercised, because the smoke VM vanished before it could be tested.

### 2.4 Colab notebook
`finetuning/colab/qwen4b_colab.ipynb`: the same script as a notebook, with the Kaggle token read from Colab Secrets (never pasted into a cell).
Not run.

### 2.5 Study guide
`docs/STUDY_GUIDE_WHY_MODELS_FAIL.md`: the whole path from a wrong answer to the weights in plain words, with the measured numbers,
the traps we fell into, a glossary, and self-check questions. It contains no fine-tune result.

## 3. The smoke test (tiny sizes, every stage) on a free Colab T4
Evidence: `runs/colab/smoke_stage_lines.txt`.
- The VM had a Tesla T4 (15 GB); all six dataset manifest hashes matched the frozen record; `torch` 2.14, `transformers` 5.27.1, `peft` 0.22.0.
- Model loaded in fp16: 9.1 GB, 32 text layers. Image budget 700 tokens (same as the local study).
- BASE on the smoke sample: 0.00 on T2, T4 blank, T1 and T3 (8, 8, 4, 4 items). A batch of 8 with up to 320 new tokens takes about 30 to 36 seconds.
- TRAIN: example 0 = 843 tokens, 86 answer tokens trained. Loss finite (0.274, then 0.278), validation loss 0.284, peak 11.9 GB.
  First step 5.1 minutes (one-time kernel compile), second step 46 seconds. Estimated: 62 steps for 1,000 items, about 50 minutes.
- **Bug found:** the gradient norm printed `nan` and the optimizer skipped both updates, because the mixed-precision loss scale started at 65,536.
  **Fixed:** start at 128 and log every skipped update. Not yet re-verified on a full run.
- TUNED, SCORE and weight-change stages ran without error. The smoke score (all zeros, "No gain") is meaningless: no learning happened (see the bug) and there were 4 to 8 items.
- **Layer probes failed** in the smoke run: the 8-item smoke sample contained no T2 blank items, so one feature list was empty. The same error occurred in the Kaggle smoke kernel.
  Fixed (smoke samples the blank copies of exactly the T2 items; an empty split is skipped). The full run uses all 140 blank items, so it was not affected.

## 4. What went wrong (infrastructure, not science)
- **Colab sessions were recycled twice** (first after the smoke finished, then within about 12 minutes of creation). Cause found: file uploads do not count as
  activity, so an idle session is reclaimed. Everything on the VM disk was lost, including the smoke state. The launcher now sends a heartbeat.
- **The Colab client times out after 30 seconds of silence.** Fixed by running the script as a background process on the VM and fetching its log.
- **A 355 MB upload timed out;** sent as 18 parts of 20 MB instead.
- **Kaggle:** the smoke kernel waited about 30 minutes in the queue, then failed at the same probe bug. The full-run kernel `thirdangle-qwen4b-full` was pushed and is queued.
- **`pkill -f` / `pgrep -f` killed its own shell again** (twice), the same trap written in `docs/LAYER_TRACE_HANDOFF.md`. Use `ps | grep '[x]pattern'`.
- The free Colab account shows 0.00 compute units; free T4 access is not guaranteed.

## 5. Where things stand now
| Item | Status |
| --- | --- |
| Full fine-tune run | **Not run.** Colab paused by the user (VM released); Kaggle full-run kernel queued |
| Fine-tune result, outcome label, layer probes on the tuned model, weight-change plot | **Do not exist yet** |
| Resume across sessions | Written, **untested** |
| GradScaler and probe fixes | Applied in `run.py`, **not yet verified on a full run** |

## 6. Files added after `7a9f00c`
`finetuning/kaggle/qwen4b/run.py`, `finetuning/colab/qwen4b_colab.ipynb`, `scripts/colab_launch.sh`, `scripts/colab_sync.sh`,
`docs/STUDY_GUIDE_WHY_MODELS_FAIL.md`, `docs/PROGRESS_REPORT_20_DEC.md` (this file), `runs/colab/smoke_stage_lines.txt`.

## 7. Next steps, in order
1. Resume the full run (Colab via `scripts/colab_launch.sh`, or let the queued Kaggle kernel start). About 50 minutes of training plus evaluation and probes.
2. Pull `results/` and check: no skipped-update flood, a falling loss, T2 and blank accuracies, the outcome label per the frozen rule.
3. Fill the numbers into the study guide, build the visual report, update the layer figures with base vs tuned.
4. Only then say anything about whether fine-tuning the later layers fixes the count.

---
## Update (20 Dec, morning): the full run finished
The queued Kaggle kernel `thirdangle-qwen4b-full` ran to the end (108 minutes, 62 optimizer steps, 1,000 drawings, no skipped updates).
Results are in `finetuning/results/qwen3.5-4b/`; the visual report is `docs/results/finetune/report.html`. The adapter (82 MB) is kept locally and git-ignored.

- **Label from the frozen rule: No gain.** T2 exact accuracy 0% to 10% (+10, rule needs +15; paired test p = 0.002). Blank picture 0/140 to 0/140 (S2 met). Misread share 22% to 90% (S3 not met, mostly because 78% of untouched replies were unreadable). Scale (unseen task) 2.5% to 32.5% (reported; mostly answer format: 37/40 untouched replies unreadable). Small earlier set 0% to 17.5%.
- **What the label misses:** answers now track the true count (correlation 0.96, average miss 4.1 holes vs 15.1 for guessing the average); on a blank picture the miss is 63.9 holes. 67 of 100 untouched replies had no readable answer.
- **Layers:** the count is readable inside the model before and after training at about the same level (about 1.0 to 1.4 holes); weight change is small (0.4 to 0.5% of each layer), most around layers 12 to 17, least around 23 to 27. The earlier "late layers" guess is not supported.
- **Bug found in my script:** the T2-only blank score and the blank-picture probe control matched no items (blank ids are prefixed `t2-`/`t1-`). The all-blank score (140 items) is correct. Fixed in `run.py`, not re-run.
- **Not done:** training on all 3,000 drawings, a second seed, attention maps, patching on the tuned model, a tested resume path.
- Colab was not needed in the end; the Kaggle kernel completed.
