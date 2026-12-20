# How we find out why an AI model got a question wrong

A study guide. Simple words. It follows one idea from start to finish:
**a wrong answer is a symptom. This guide shows how to find the cause, one step at a time, and how to prove it.**

You do not need to know machine learning to read it. Every new word is explained where it first appears,
and there is a glossary at the end. Where the repo has the code or the data, the file is named so you can open it.

Numbers marked **(measured)** come from files in this repo. Anything we did not run is marked **not run**.

---

## Part 0. The story in one minute

1. We make engineering-drawing questions with a program (a "factory"). Because a program made them, we know the
   right answer **and** every step on the way to it.
2. We ask AI models. Many get "count the bolt holes" wrong, almost every time.
3. A score alone ("0 out of 40") does not say *why*. So we ask a chain of questions, each one cheaper or deeper than the last:
   - Is the model even looking at the picture?
   - Which step went wrong: seeing, or thinking?
   - If we hand it the right step, does it then get the answer? (That proves the cause.)
   - Inside the model, where does the right idea appear, and where does it disappear?
   - What would we change to fix it, and does the change work?
4. Closed models (Claude, GPT, Gemini) only let us do the first steps, because we only see their answers.
   Open models (Qwen, Gemma) let us look inside. That is why we studied Qwen3.5-4B on a laptop.

What we found, in plain words **(measured)**: Qwen3.5-4B *sees* the bolt-circle drawing but does not *use* what it sees.
Its answer is the same with a blank white picture. The right count is still readable inside it, even at the last layer.
So the problem is in how it turns what it saw into an answer, not in how well it sees.

---

## Part 1. Why accuracy alone is not enough

Imagine a student who scores 0 out of 10 on a maths test. Possible reasons:
- They never opened the paper (not looking).
- They looked, but copied the numbers wrongly (perception).
- They copied correctly, but added wrongly (reasoning).
- They know it all but wrote the answer in the wrong box (output/format problem).

The score is the same for all four. The fix is different for each. A teacher who only reads the score cannot help.
Our job is to be the teacher who can tell which one it was.

The same is true for a model. So we build tests that **separate the reasons**.

---

## Part 2. The factory: why we can know the truth

The project is called **Third Angle** (a way of drawing 3D objects as flat views). The repo is a *factory*:
it generates questions and, for each one, a **certificate**: the true answer, and a second independent way of
re-deriving it. If the two methods disagree, the question is thrown away.

Why this matters for explaining failures:
- We know the right final answer. (Example: 87 bolt holes.)
- We also know the right **middle steps**. (Example: 22 holes in the first quarter, 22 in the second, 22, 21.)
  Most benchmarks do not have this, so they can only say "wrong", never "wrong at step 2".

Key places:
| What | Where |
| --- | --- |
| The question generators, one file per question type ("family") | `thirdangle/families/` (for bolt circle: `boltcircle.py`) |
| The checks that reject bad questions ("gates") | `thirdangle/gates.py` |
| Rendering the drawing | `thirdangle/render.py` |
| One question's data (answer, certificate, the "true steps" text) | `data/v4/items.jsonl`, `data/v4_chains/items.jsonl` |

The "true steps" text is the field `text_only`. For bolt circle it looks like this:

```
QUADRANT 1 (3 o'clock to 6 o'clock): 22
QUADRANT 2 (6 o'clock to 9 o'clock): 22
QUADRANT 3 (9 o'clock to 12 o'clock): 22
QUADRANT 4 (12 o'clock to 3 o'clock): 21
How many bolt holes on the bolt circle in total?
```

A **quadrant** is a quarter of the circle. We count one quarter at a time because it is easier than counting 87 holes at once.

---

## Part 3. The checks that work on any model (even closed ones)

Run them in this order. Each is a separate question. Stop when a step already answers it.
The same pipeline is written up in `docs/EXPLAINABILITY.md`.

### Check 1. The blank-picture test: "is it using the picture?"
**Idea.** Ask the same question twice: once with the real drawing, once with a plain white image of the same size.
If the score hardly changes, the model is not using the drawing. It is answering from the words alone.

**Rule we use.** If the score drops by less than 5 percentage points, the picture is "not used" for that task
(`blank_gate` in `thirdangle/eval/diagnose.py`).

**Important detail: use the same prompt both times.** Our first attempt compared two *different* prompts (one asked the
model to reason, one did not), and it made the picture look useful when it was not. We caught this and fixed it
(`blank_direct` mode in `thirdangle/eval/run.py`). Lesson: a comparison is only fair if one thing changes.

**Result (measured, Qwen3.5-4B, 20 questions per type, `runs/local_hf/direct_blank.jsonl`):**

| Type | Real picture | Blank picture | Is the picture used? |
| --- | --- | --- | --- |
| bolt circle | 0/20 | 0/20 | no |
| impossible shapes | 12/20 | 12/20 | no (it always says "possible") |
| pipe routing | 0/20 | 2/20 | no |
| scale | 3/20 | 5/20 | no |
| spot the error | 12/20 | 10/20 | yes |

"12 out of 20" on impossible shapes is not skill. It always answers "possible", and 12 of the 20 questions happen to be
"possible". Always compare with the **most-common-answer baseline** (what you get by always saying the same thing).

### Check 2. Break the answer into steps: "which step broke?"
**Idea.** Ask the model to write the middle steps, not just the final answer ("count each quarter on its own line").
Then compare each step with the factory's true step.

A wrong final answer then falls into one of three buckets:
- **Perception failure:** at least one middle step is wrong. (It misread the picture.)
- **Combination failure:** every middle step is right, but the final answer is wrong. (It saw correctly and added wrongly.)
- **Unparsed:** it never wrote a step we can read.

Code: `Chain` and `grade_record` in `thirdangle/eval/diagnose.py`. The prompt that asks for the steps is
`DECOMPOSE_PROMPTS` in `thirdangle/eval/run.py`.

**Result on the closed models (from `docs/EXPLAINABILITY.md`):** for bolt circle, 92 to 97% of wrong answers were perception
failures, for Haiku, Sonnet and Opus alike. Almost none were combination failures. Bigger model, same problem.

**Result on Qwen3.5-4B after our fix (measured, 20 items, `runs/local_hf/decompose.jsonl`):**
bolt circle: 6 perception failures, 4 unparsed, 0 correct. Scale: 6 perception, 2 correct, 2 unparsed.
In the 6 graded bolt-circle answers, the model wrote the *same* number for every quarter (12, 12, 12, 12 or 14, 14, 14, 14),
while the true quarters differ by one. It is not looking; it is guessing a tidy pattern.

**A lesson about graders.** Our first grader was wrong in three ways: it read the clock positions "3, 6, 9, 12" as counts,
it missed answers like "12 holes", and it read "25/28" as 25. The numbers looked fine and were wrong. We found it only by
printing the parsed values next to the true values for every item, then fixed it and added tests
(`tests/test_decompose_parsing.py`). **Always check the checker.**

### Check 3. The causal fix: "prove it"
**Idea.** If perception is the problem, then handing the model the right middle steps *as text* (no picture) should make it
get the final answer right. If it does, the cause is proven. If it does not, the cause is somewhere else.
Code: `mode="text"` in `thirdangle/eval/run.py`.

**Result.** Closed models: from about 0% to 92 to 100% (`docs/EXPLAINABILITY.md`).
Qwen3.5-4B **(measured, 10 items each):** bolt circle 10/10 and scale 10/10 when given the true steps as text.

This is the strongest sentence in the whole project: *"With the right middle steps in words, it gets 10 out of 10.
So the weak part is reading the picture."* It is a controlled experiment, not an opinion.

### Check 4. Ask it to explain itself (cheap, but weak evidence)
Send each wrong question back and say "break this into sub-questions". It is cheap and works on all question types
(`mode="breakdown"`). But it is the model **describing itself**, which may not match what happened inside. Treat a good
result as "structure might help", never as proof. Check 2 and Check 3 are the proof.

### Check 5. Name the mistake: cause labels
For each wrong number, ask: "what simple mistake would produce exactly this number?" Examples: off by one to four,
rounded to a round number, counted the wrong ring. Code: `thirdangle/eval/attribution.py`; results:
`docs/evidence/cause_labels_v4.md`. About a third of wrong bolt-circle answers match **no** listed cause, and we say so.
A label means "this mistake would give this answer". It is a guess that fits, not proof.

---

## Part 4. Looking inside an open model

This part only works when you have the model's weights, so only for open models. First, a picture of what is inside.

### 4.1 What is inside a model (simple version)
1. The picture is cut into small squares. Each square becomes a list of numbers called a **token**. Our setting gives
   about 500 to 700 image tokens per drawing.
2. The question's words also become tokens.
3. All tokens pass through a stack of **layers**. Qwen3.5-4B has 32. Each layer reads all tokens and updates them.
   Think of 32 people in a line, each improving a shared note before passing it on.
4. At the end, the last position's note is turned into a choice of the next word. The model writes one word, then repeats.

The shared note after each layer is the **hidden state** (a list of 2,560 numbers per token). Most of our tools read hidden states.

### 4.2 Tool A: hidden-state change when the picture is blanked
Run the question with the real picture and with a blank picture. At each layer, measure how different the last position's
note is (`blank_divergence` in `thirdangle/interp/layer_trace.py`). Zero means the picture changed nothing at that layer.

**Result (measured, `docs/results/layers/fig_picture_effect.png`):** on bolt circle the change grows from layer 12 and peaks
near layer 28 (about 0.27). On scale and impossible shapes it stays near 0.01.
Meaning: the bolt-circle picture **does** reach the answer position. Yet the final answer is the same as with a blank picture.
So the model sees it and then ignores it.

### 4.3 Tool B: the logit lens ("what would it say if it stopped here?")
At any layer, take the note and push it through the model's own final step (the part that picks a word). That shows what the
model would say if it stopped at that layer. Code: `readout` in `thirdangle/interp/layer_trace.py`.

**Result (measured, 80 traces, `docs/LOCAL_MODEL_EXPLANATION.md`):**
- Impossible shapes: in 9 of 10 wrong answers the **right word was the top guess at some layer** (around layer 26), then lost
  to "possible" by layer 28.
- Bolt circle: the right first digit is **never** on top at any layer.
- The story page `docs/results/layers/story.html` lets you scrub through layers on five real questions.

**Warning.** The lens is a rough tool. In the middle layers the model is not "meant" to be read this way, so those columns
are noisy. Use it as a hint, not as proof.

### 4.4 Tool C: attention ("where is it looking?")
Attention says how much each position looks at each other position. We measured how much of the last position's attention
goes onto the picture. Only 2 to 9% of its attention lands on the drawing, and the first image patch acts as a "parking spot"
that soaks up attention, so we clip the colour scale. Attention maps show *where it looks*, not *what it understood*.

### 4.5 Tool D: the probe ("is the answer in there, even if it does not say it?")
Take the hidden state at some layer and try to read the true answer off it with a very simple formula
(a line fitted with ridge regression). If a simple formula can read the count, then the information is present at that layer.

What we did (`scripts/layer_probe.py`, `layer_probe_fit.py`):
- 300 training drawings and 100 test drawings with known hole counts (61 to 89). None are test items.
- Read the count from two places: the picture tokens, and the last position (the one that decides the answer).

**Result (measured, `docs/results/layers/fig_probe.png`):**
- Picture tokens, even at layer 0: error about 0.2 holes.
- Last position, every layer up to the final one: error about 1.3 holes (guessing the average gives 7.1).
- The model's own answer misses by about 38.
So the information is there at the end, and the model does not use it.

**Two controls make this trustworthy** (`scripts/layer_probe_controls.py`):
1. Shuffle the answers in training. The probe collapses to the "guess the average" level. Good: the probe is real.
2. **But:** a single number, the total amount of ink in the drawing, predicts the count with error 0.16.
   Every hole here is the same size, so more holes means more ink. So the picture-token result shows that *the amount of
   hole-ink arrives*, not that the model counts holes one by one. We say this out loud in the report. To remove this,
   a future test should use drawings where the hole size changes.

### 4.6 Tool E: activation patching ("is this layer actually responsible?")
A probe only shows information is *there*. Patching tests *use*. Take two drawings, A and B. Run A, but at one layer swap in
B's hidden state. If the answer turns into B's answer, that layer carries what decides the answer.

Code: `scripts/layer_patch.py`. **Result (measured, 18 usable pairs, `docs/results/layers/fig_patch.png`):**
- Swapping the picture tokens at layers 1 to 9 makes the answer become the other drawing's answer 94 to 100% of the time.
  At layer 21 it is 50%, at layer 29 it is 33%, at layer 32 it is 0%.
- Swapping the last position does little before about layer 13 and only takes over at the end (89% at layer 32).
Meaning: the picture steers the answer in the early and middle layers, and the answer is assembled at the end.
(The model's first digit is still never the true one, so the picture changes *which wrong answer* it picks, not whether it is right.)

**A lesson about metrics.** Our first patching run measured "does the answer move to the other drawing's *true* digit?".
That could never move, because the model never says the true digit. The number looked flat and meant nothing. We changed it to
"does the answer become the other drawing's *model* answer?" and it became informative. **A metric that cannot move cannot
teach you anything.** The flawed file is kept only for the record: `runs/probe/patch_results_v1_metric_flawed.json`.

### 4.7 Tool F: higher resolution ("is it just too blurry?")
We shrink 960 pixel drawings to about 740 pixels for the model. Maybe the holes are too small to see.
Test: run the same 20 bolt-circle questions at 700 and at 1,200 image tokens (`scripts/resolution_check.py`).
**Result (measured):** 0/20 both times; average miss 38.5 holes versus 37.4. So blur is not the cause.

---

## Part 5. Looking at the weights: what training changes

So far we only watched the model. Now we change it a little and see what moves.

### 5.1 LoRA in simple words
Fully retraining a 4 billion number model is expensive. **LoRA** adds a small side-patch to some layers and trains only the
patch. If a layer's original weights are `W`, LoRA learns two thin matrices `A` and `B`, and the layer becomes
`W + (alpha / r) * B * A`. We use rank `r = 16`, `alpha = 32`.
The patch is tiny, so it trains fast on one free GPU, and we can take it off again to get the original model back.

### 5.2 Weight change per layer ("weight assessment")
After training, for each patched piece compute how big the patch is compared with the original:
`||(alpha/r) * B * A|| / ||W||`. Plot that by layer. A tall bar at layer 30 says: "training changed layer 30 a lot."
Lined up with the probe plot, it says *where the model had to change to start using what it already saw*.
This is step 7.2 of the plan in `finetuning/*.md`; the code is in `finetuning/kaggle/qwen4b/run.py`.

### 5.3 The training recipe (frozen before we looked at any result)
- Teach the model to **write the steps**, then the answer:
  ```
  QUADRANT 1 (3 o'clock to 6 o'clock): 22
  ...
  ANSWER: 87
  ```
- Loss counts only the answer tokens, not the question or the picture.
- We deliberately do **not** train a confidence number. The project found models are often wrong while very sure, and
  training "confidence: 100" would erase that finding.
- Settings: learning rate 1e-4, effective batch 16, seed 42. Written down in `finetuning/04_*.md` section 4.
- Because of the time limit we train on 1,000 of the 3,000 prepared items. The script records this deviation in its notes.

### 5.4 The success rule (and why it was frozen first)
Written and locked on 19 Dec 2026, before any training (hash in `finetuning/success_rule.sha256`). The gain is "real" only if all hold,
on new questions the model never saw (the "T2" set):
- **S1:** accuracy rises by at least 15 points, and a paired test (McNemar) gives p < 0.05.
- **S2:** with a blank picture, accuracy rises by less than 5 points. (Otherwise it learned the answer range, not the skill.)
- **S3:** the share of wrong answers that are perception failures goes *down*.
- **S4:** on a different task (scale) we only report the change; a drop over 5 points is written up as harm.
- **S5:** the small earlier test set moves the same way.

Outcomes use fixed words: **Real gain**, **Shortcut**, **No gain**, **Partial**.
Freezing the rule first is how you stay honest. If you pick the pass mark after seeing the score, you will always pass.
A negative result is still a result.

### 5.5 What actually happened (the real result, Kaggle T4, 108 minutes, 62 steps, 1,000 drawings)

Data: `finetuning/results/qwen3.5-4b/`. Visual version: `docs/results/finetune/report.html`.

**The label from our frozen rule is "No gain".** Test on 100 new drawings:

| Test | Result | Verdict |
| --- | --- | --- |
| S1 accuracy up by 15 points, paired test significant | 0% to 10% (+10 points, p = 0.002) | not met (rise too small) |
| S2 not a shortcut (blank picture must not "improve") | blank 0/140 to 0/140 | met |
| S3 misread share goes down | 22% to 90% | not met (but see below) |
| S4 other task (scale), report only | 2.5% to 32.5% | reported |
| S5 small earlier set moves the same way | 0% to 17.5% | met |

We did **not** change the rule after seeing this. That is the point of freezing it.

**What the label leaves out (measured, same files):**
- Before training, 67 of 100 replies had no readable answer. After, all 100 do.
- After training the answers follow the real count: correlation 0.96, average miss 4.1 holes. Always guessing the average would miss by 15.1.
- With the picture blanked, the same model misses by 63.9 holes and gets 0 exact. So it does use the picture now.
- Exact match is just very strict. A miss of 4 holes is a wrong answer.

**Two numbers that look like gains or losses but mostly are not:**
- S3 "got worse": the untouched model's replies were mostly unreadable (78%), so they were not counted as "misread". The tuned model writes readable steps that are a few holes off. The rule counts those as misreads.
- The +30 points on scale: 37 of 40 untouched replies had no readable answer. Most of the gain is following the answer format. We cannot claim it learned to read scale drawings.

**Inside the model (measured):**
- A simple probe could already read the count from the model's inner state before training (about 1.2 holes off), and it can after (about 1.0 to 1.2). So training did not create the information. It changed how the model uses it.
- Training changed every layer by only 0.4 to 0.5% of its size, most around layers 12 to 17 and least around layers 23 to 27. Our earlier guess, "the late layers matter most", is **not** what this shows. This is a good example of a guess being wrong and the data saying so.
- Linear-attention layers only had their MLP parts patched. Only the layers that have q, k, v, o matrices got those patched too.

**Honest limits:** 1,000 of 3,000 drawings (time), one run and seed, 100 test drawings, and a script bug lost the blank-picture probe control (fixed in the code, not re-run).

---

## Part 6. The whole path, as one picture

```
A wrong answer
  |
  1. Blank-picture test .......... Did it use the picture?            -> no: stop, it is guessing
  |
  2. Break into steps ............ Which step broke?                 -> perception / combination / unparsed
  |
  3. Causal fix (give right steps) Does the right step fix it?        -> yes: that step is the cause
  |
  4. (Open models) look inside
       Picture-vs-blank change ... Does the picture reach the answer?
       Logit lens ................ At which layer is the right word on top, and lost?
       Probe ..................... Is the answer readable in there?    -> yes: it knows, but does not use it
       Patching .................. Which layers actually carry it?
       Resolution test ........... Is it just too blurry?
  |
  5. Change the model (LoRA)
       Success rule S1-S5 ........ Did it really improve, not cheat?
       Weight change per layer ... Which layers did training move?
```

Qwen3.5-4B on bolt circle, in one breath: *it sees the drawing (layers 12 to 28 change), the count is readable at the end (error
1.3 holes), but it answers a fixed number (usually 48) anyway. With the right steps as text it gets 10/10. Resolution does
not help. Next step: train the later layers and check the weights.*

---

## Part 7. Traps we fell into (and what to do instead)

1. **Comparing unequal things.** Our first blank-picture result used two different prompts and looked like image use. Keep everything the same except the one thing you test.
2. **A grader that quietly misreads.** Clock positions read as counts. Fix: print parsed values beside true values; add tests.
3. **A stale report.** We built a report from 7 rows when the file had 20. Fix: check the row count before you quote a number.
4. **A metric that cannot move.** Patching toward the true digit. Fix: ask "can this number ever change?" before you run.
5. **A shortcut feature.** Total ink predicts the count. Fix: say so; design a test that breaks the shortcut.
6. **Tiny samples.** 20 per type means each question is 5 points. Say "case study", not "proof".
7. **Base rate fooling you.** 12/20 on "impossible shapes" is just "always say possible". Always show the most-common-answer baseline.
8. **A tool that is not meant for this.** The logit lens is noisy in the middle layers. Treat it as a hint.
9. **Moving the goalposts.** Freeze the success rule first.
10. **Resource slips.** Weights we thought were downloaded were not; a `pkill` killed its own shell; a client timed out while the job kept running. Check, do not assume.

---

## Part 8. Glossary

| Word | Meaning |
| --- | --- |
| **Family** | A type of question (bolt circle, scale, pipe routing...). |
| **Certificate** | The proof that a question's answer is right, made with a second method. |
| **Perception failure** | It misread the picture (a middle step is wrong). |
| **Combination failure** | It read everything right but combined it wrongly. |
| **Blank control** | Same question with a white picture. |
| **Token** | A small piece of input (a word piece or an image patch) turned into numbers. |
| **Layer** | One stage of the model. Qwen3.5-4B has 32. |
| **Hidden state** | The list of numbers a layer holds for a position. |
| **Logit lens** | Reading what the model would say if it stopped at a layer. |
| **Attention** | How much one position looks at another. |
| **Probe** | A simple formula that tries to read an answer from a hidden state. |
| **Ridge regression** | A simple, stable way to fit that formula. |
| **Activation patching** | Swapping a hidden state from one run into another to test its role. |
| **LoRA** | A small trainable patch added to a model instead of retraining all of it. |
| **Rank / alpha** | The size and strength of the LoRA patch (16 and 32 here). |
| **Quantization (4-bit)** | Storing weights with fewer bits so the model fits a small GPU. |
| **fp16** | A number format; the free Kaggle/Colab T4 GPU does not support the better "bf16". |
| **McNemar test** | A fair significance test for before/after answers on the same questions. |
| **Wilson interval** | The error bar we show on an accuracy from a small number of questions. |
| **Baseline (most common answer)** | The score you get by always giving the most frequent answer. |
| **Frozen** | Written down and locked before the experiment, so it cannot be changed after seeing results. |

---

## Part 9. Check yourself

1. A model scores 12/20 with the real picture and 12/20 with a blank one. What do you conclude, and what should you check next?
   *(Answer: the picture is not used; check the most-common-answer baseline.)*
2. Every middle step is right but the final answer is wrong. Which bucket is it? *(Combination failure.)*
3. Why do we hand the model the right steps as text? *(To test the cause: if it then succeeds, perception was the weak part.)*
4. A probe reads the count from layer 20, but the model's answer is wrong. What does that suggest? *(The information is there and is not used.)*
5. Why is "total ink predicts the count" a warning for the probe result? *(The probe might be reading ink, not counting holes.)*
6. Why do we freeze the success rule before training? *(So we cannot pick the pass mark after seeing the result.)*
7. Why do we not train a confidence number? *(It would erase the finding that models are often wrong while sure.)*

---

## Part 10. Where everything is, and how to repeat it

| Step | Files |
| --- | --- |
| The pipeline, in words | `docs/EXPLAINABILITY.md` |
| Behaviour tests on Qwen3.5-4B | `scripts/local_explain.py`, report `docs/LOCAL_MODEL_EXPLANATION.md` |
| Layer traces (80), figures | `scripts/layer_trace.py`, `scripts/build_layer_figures.py`, `docs/results/layers/` |
| Layer-by-layer story page | `scripts/build_layer_story.py` -> `docs/results/layers/story.html` |
| Resolution, probe, patching | `scripts/resolution_check.py`, `layer_probe*.py`, `layer_patch.py`; report `docs/WHERE_TO_INTERVENE.md` |
| Fine-tune plan and frozen rule | `finetuning/04_*.md`, `finetuning/success_rule.sha256` |
| Fine-tune + layer study on a GPU | `finetuning/kaggle/qwen4b/run.py` (Kaggle) and `finetuning/colab/qwen4b_colab.ipynb` (Colab) |
| Keep a copy so a run can resume elsewhere | `scripts/colab_sync.sh` |
| The checker for the wrong-answer steps | `thirdangle/eval/diagnose.py`, tests in `tests/test_decompose_parsing.py` |

To repeat the local study: build the data (`python scripts/build_probe_data.py`), then run the scripts above in the order of Part 6.
The last honest word: this is evidence from one model, one question type, small samples. It shows *where to look and what to try*.
Only the fine-tune and the weight-change plot can show that a change works.
