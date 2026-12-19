# Finale demo script, 20 Dec 2026

Live link: https://thirdangle-study.vercel.app · Backup: `docker build -t thirdangle . && docker run --rm thirdangle`
· Video: https://youtu.be/0AGB5gMMv7U (download a local copy before the day).

**Before going on stage**
1. Open the live link 10 minutes before the slot. Wait for "● Factory online". If it shows "Server waking…",
   leave it until it's online.
2. Keep three tabs ready:
   - the live site;
   - the Failure gallery tab;
   - a terminal with the Docker image already built.
3. Ask Hack2Skill beforehand for: slot length, Q&A length, jury make-up, screen resolution, and whether venue
   wifi is reliable. Search results suggest a 5-7 minute pitch plus Q&A, but this is unconfirmed.
4. If the wifi fails: run the Docker demo, which needs no network, and play the local copy of the video. The
   video was recorded before the live Factory tab existed, so also keep a 60-second screen recording of the
   live Factory flow.

## The 6-minute version

| Time | Show | Say (one or two sentences) |
| --- | --- | --- |
| 0:00-0:30 | The hero's **Bolt-circle counting** chart | "Gemini 4 Hydrogen counts bolt holes right once in 40. GPT-6 Luna, three times. And they were 80%+ sure on most of those wrong answers. We built the factory that proves it." |
| 0:30-2:30 | **Factory** tab: generate a new seed (bolt circle L2). Point at the pipeline lighting up. Type a guess, Reveal: the verdict and proof line. Then **Inject 3 faults** | "Every task is made fresh from a seed. The answer comes from the geometry, and a second method re-derives it: no AI model anywhere. Three gates check every task. Here we corrupt it three ways, and the gates reject all three." (Implementation + Validity = 50% of the score.) |
| 2:30-3:15 | Switch type to Pipe routing L4, then Image quality → Phone photo. Then **Build a fresh certified set** (10) | "Ten puzzle types, four difficulty levels, three image qualities, unlimited seeds. One click builds and gates a new set, with zero model calls and zero cost." |
| 3:15-4:15 | **Failure gallery**: two items. Then **Leaderboard**: the family grid and calibration | "Vendors fail differently: Gemini leads spot-the-error at 90% but reads scale at 22%; GPT-6 Luna is the reverse. Wrong while confident: 130 of 297 wrong answers came at 80%+ confidence." |
| 3:15-4:15 (add) | **Why it failed** (cause labels): open the bolt-circle wrong answers and show the cause table from `docs/evidence/cause_labels_v4.md` | "For every wrong count we ask which mistake would give exactly that answer. The causes are small: rounded to a round number, off by a few, took the wrong ring. About a third match no cause at all, and we say so." |
| 4:15-4:30 (add) | **Where the count is lost**: jury deck slide 10 (`docs/results/layers/fig_picture_effect.png`, `fig_flip.png`; live replay in `docs/results/layers/index.html`). Then the fine-tune outcome label only if training finished | "We opened a small open model, Qwen3.5-4B. On bolt circle the picture changes its hidden state more than anywhere else, yet it gives the same wrong answer with a blank picture. On one impossible-shape item the right answer is on top at layer 26 and is overwritten by layer 28. Closed models cannot show this. Fine-tune result: ______ (fill in on the day; if it did not finish, say so and show the frozen success rule)." |
| 4:15-5:00 | Honesty beat | "Two things we report against ourselves. Gemini's agent CLI wrote Python to count gear teeth with tools supposedly off, so every call is now checked for tool use and flagged calls are excluded. And coaching with worked examples did not fix the weak models; the gap is real." |
| 5:00-5:45 | "How a data team would use this" panel | "$0 model spend per item, about 83 certified items per minute per CPU core, a new skill is one Python module, export to JSONL or Harbor. The factory finds the gap and makes unlimited certified data for it." |
| 5:45-6:00 | Close | "Third Angle: engineering drawings that prove their own answers. Try it yourself at the link." |

**3-minute cut:** keep 0:00-0:30, the Factory segment (shortened to generate → reveal → faults), the gallery
(one item) and the close.

**10-minute cut:** add the Run-a-model tab live with a cheap key, the degradation dial result, and the coaching
experiment details.

## Q&A: one-line answers

| Likely question | Answer |
| --- | --- |
| What does an item cost? | $0 in model spend. About 0.72 CPU-seconds including every gate (200 items in 144 s on one core, 200/200 passed). |
| How does it scale? | Items are independent and seeded, so throughput is linear in cores: about 83 per minute per core. The live free server is slower only because it gets a fraction of a CPU. |
| How do you add a new domain? | One module in `thirdangle/families/` (65-228 lines today): draw the image, return the answer and its proof. Add one gate rule. Everything downstream is unchanged. |
| How do test items stay out of training data? | They don't exist until generated. Keep the seeds private and build the held-out set fresh per evaluation; `manifest.sha256` proves exactly which images were used. We say "freshly generated per run", not "contamination-free". |
| Why trust the answers? | Two independent derivations per item, three gates, rebuilds from seed (200/200 on v4; byte-identical in Docker, pixel-identical elsewhere), and fault injection: 594/594 corrupted items caught across 9 kinds. |
| Why not just use charts? | Charts are read at 90-100% by frontier models. Drawings need counting, tracing and metric reading, where they fail: Gemini 1/40 and Luna 3/40 on bolt circles, with answers we can prove. |
| Does fine-tuning fix it? | Not tested yet: four open models are planned (Qwen, SmolVLM, Gemma), data and success rule are frozen (`finetuning/`). Worked examples in the prompt did not fix it (Luna 2/24 to 2/24). We will report the result either way. |
| Is a fine-tune just learning the answer range? | We check with a blank-image test (same question, white picture). If the blank score rises too, we call it a shortcut, not a gain. The rule says so before any training. |
| Why do wrong answers match no cause? | About a third (30-38% on bolt circle) fit none of the mistakes we can test. We show that share; a label means "this mistake gives exactly this answer", not proof. |
| What breaks first at scale? | Rendering CPU, not the method. Nothing in the pipeline calls a model. |
| Why engineering drawings? | Counting, mental rotation and chirality are where vision models still fail. Drawings are a real industrial and physical-AI need, and every answer can be proved. |
| How is this different from other solver-based entries? | Frontier models evaluated with tool use checked, byte-identical rebuilds, a human study, calibration analysis, a degradation dial, and a live factory anyone can break. |
| Did the data fix the models? | Not with in-context worked examples (Luna 2/24 → 2/24, Gemini 1/24 → 3/24, inside the noise). Showing a training gain needs fine-tuning: the next stage. |
| What would you build next? | Fine-tune on factory data and report a before/after number; more domains (GD&T symbols, tolerances, assemblies); a held-out private split for customers. |
