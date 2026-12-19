# 11 · Dristi — "click-task-factory" (iamrahul823/click-task-factory) — Track 1 (coding task factory)

Read: README ~170 lines (results, architecture, gates, verifier sequence, cheats, hard-and-fair). Not read: evidence/*.md, code. Self-reported.
Target: pallets/click 8.5.1 (`cf19179e`), Harbor 0.25. 11 task packages. Live read-only dashboard on GitHub Pages (rebuilt each push).

## Pipeline
Analyze (AST map) → Propose (2 ideas/category) → Implement (instruction, patch, tests) → **5 gates**: (1) F2P/P2P in Docker incl. all 2,434 existing tests; (2) mutants + model-written distractors (≥60% caught); (3) fairness review by a second model (reads only instruction + tests); (4) Harbor nop 0.0 / oracle 1.0; (5) optional difficulty (agent solve rate ≤ 0.6). On failure the **measured problem** (failing test, surviving mutant, unstated rule) goes back to the model, max 6 attempts. Every model answer cached in `cache/llm` → replay without API key.

## Numbers
- nop 0.0 / oracle 1.0 on all 11; 2,434 P2P per task.
- Mutants caught: **46/51 (90%)** on 10 core tasks.
- **Cheat runs earning any reward: 0 of 110** (10 cheats × 11 tasks). First verifier let **7 of 10** cheats through (fake `git`, `sitecustomize.py`, planted `.pyc`, writing reward.txt directly…) → hardened verifier: stop agent processes, restore files outside `src/`, **hash toolchain + base files vs `integrity.expected` (per CPU arch)**; mismatch ⇒ TAMPER 0.0.
- 0 feature tests already pass on click `main` (novelty). Real agent: Gemini 3.8 Flash solved 5/5 easy; **Claude Sonnet 4.6 solved 0/5 on `layered-command-chain`** (hard & fair). Works on x86_64 and arm64.

## "Hard, and fair" classifier (no model)
Labels each failed attempt from the verifier log + agent shell commands: SOLVED, FEATURE-MISS (fair), REGRESSION (fair), **UNSTATED** (unfair: broken tests only in files the agent edited), HARNESS (unfair). A task is "hard" only if solved ≤ 1/3 and no UNSTATED/HARNESS. Found a task that looked hard but wasn't: 3 agents edited click's own `test_info_dict.py` like a maintainer; grader restored the file. Fix: every instruction ends "Existing tests are part of the grader…".

## Why agents fail
Missing a stated requirement (`result_callback` rule) or breaking existing tests; also *editing tests the grader restores*. Indicates: failure causes must be separated into fair (didn't implement) vs unfair (task ambiguity/harness).
## How to improve
Improve instructions/tests, not models.

## Where they beat us
- **Fair-vs-unfair failure classification** (no model) — same spirit as SUBTEXT attribution. We don't classify whether a model failure is "fair".
- **Red-team numbers and the animated cheat grid**; per-arch integrity hash.
- Live dashboard (read-only snapshot, open every attempt).
## Where we beat them
Different track. Our Track 2 hardness evidence is stronger than "one task Sonnet solves 0/5".
## What we should change / borrow
1. Add a **fair-failure label** to our model misses: "evidence not visible (illegible/occluded)" vs "visible but misread" vs "answer format error" — and publish the share. Lets us argue every failure is fair.
2. Sanity check for **unfair-ness**: re-render the same item at higher resolution; if the model is right there, the first failure may be resolution not reasoning.
3. Immutable read-only **dashboard snapshot on GitHub Pages** auto-rebuilt from committed results (we have Vercel site; add a "this is a snapshot of committed runs" line).
