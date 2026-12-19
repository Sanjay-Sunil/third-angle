# 15 · Anomaly — "Hindsight-Forge" (+ "Hindsight-Forge-Web") — Track 1 (coding task factory) — status "Probable"

Read: Hindsight-Forge README ~110 lines + grep of validation steps; Web README ~40 lines. Did NOT read evidence/*.json, task counts, the dashboard, or code — so I give no result numbers for them. Repos: `Taha0229/Hindsight-Forge`, `Taha0229/Hindsight-Forge-Web`.

## Core idea (original)
**Hindsight Experience Replay applied to task generation:** an explorer agent first *builds* a small feature on S₀ → S₁ (old tests still pass); the task is then **written in hindsight from what actually changed**, so every task is solvable by construction. Facts + probes are extracted from the diff and measured false on S₀ / true on S₁; these measured values become the answer key for the tests and the instruction. Explorer keeps a memory file of previously explored areas to diversify.

## Pipeline (LangGraph graph, 17 steps)
Explore → patch (src only) → facts/probes → instruction + tests + worked solution → **oracle 1.0, nop 0.0, upstream check, diversity gate (LLM drops duplicates), mutation (5 near-miss versions must fail), red team (hacker agent sees instruction and tests but can't reach 1.0; forced-pass `conftest.py` must score 0.0), blind solvers (Sonnet and Haiku ×2 runs, instruction only; a judge checks each failure for an *unfair* test; difficulty label = passes out of 4)**. Failed checks go back to test-writing with auto-repair rounds; `harden` command re-runs red team. Uses Claude Sonnet 5.5 via LangChain; Harbor 0.25; Docker image mounts docker socket.
Example accepted task `click-intrange-multiple-of`: mutation 5/5, red-team no shortcut (forced-pass conftest 0.0), both blind solvers pass (difficulty 2/2).

## Web (Hindsight-Forge-Web)
Next.js static export + shadcn/ui + Tailwind; FastAPI API running the pipeline's own CLI via docker; Caddy; **Harbor's own viewer** embedded read-only for each task's oracle/nop trials; "Forge" tab starts a live run and streams steps; Task library, Task inspector, Pipeline, Run-locally tabs; Terminal view (Rich→HTML).

## Why things fail / what it indicates
Their risk model: RL-trained agents exploit any verifier shortcut, so red-team and "fair to a blind solver" checks matter; unfair failures are filtered with a judge. Indicates: a task is valid only when feasible (HER guarantees), strict (mutants), un-gameable (red team), and fair (solver-failure judge).
## How to improve
Improve the tasks/tests via repair loops; difficulty label from solver pass counts.

## Where they beat us
- **"Solvable by construction"** principle: build first, ask later. Our analogue is already true (answers computed from the generator); mention it explicitly as a design principle.
- **Difficulty label from blind-solver passes** per item (2/2 … 0/4). We use none; we could label each v4 item by how many of 3 models solved it (item difficulty from data).
- **Live "Forge" web tab** that runs the real pipeline on the server and streams steps (we have a factory tab; ensure it shows live gates).
- Harbor viewer embedding for task inspection.
## Where we beat them
Different track; I couldn't read their results, so no claim.
## What we should change / borrow
1. **Empirical difficulty label per item** (solved by 0/1/2/3 models) in `tasks.jsonl`; show distribution plot (items nobody solves = frontier set).
2. Exposed **explorer memory idea** → our generator: coverage-guided sampling (like Whetstone idea in our own plan) to avoid redundant items; report coverage matrix.
3. Check our "Factory" demo streams gate results live, as their Forge tab does.
