# 05 · Raju — "Crucible" (vj-io/crucible) — Track 1 (coding task factory)

Read: README first ~170 lines (criteria table, headline numbers, cost, repair-round study, model-swap table start), CLAUDE.md (build rules), file tree. Did NOT read TECHNICAL.md, code, or the rest. Self-reported numbers.
Note: a different repo from Vektor Labs' "Crucible" despite the same name. Not our track; useful for **evidence discipline**.

## What it is
A task factory that **attacks its own tasks before shipping**. Reads pallets/click @ 8.5.1 and writes Harbor 0.25 tasks. For each task it tries to break the tests with: wrong implementations, removed requirements (ablation), mutants, fake-pass tamper probes, a breaker agent, and an independent blind solver. Each shipped task carries a `certificate.json` with every result.

## Headline numbers (generated from `evidence/`, CI checks README matches evidence)
- 6 of 8 planned tasks shipped; manual edits 0; nop 0.0 / oracle 1.0 on 6/6.
- Wrong patches scoring 1.0: **0 of 350**; highest wrong-patch reward 0.99. Mutation score 1.00 (one equivalent mutant excluded).
- Tamper probes blocked: 36/36 in forge gate G9; 54/54 in `make verify` (9 per task).
- Packages rebuilt byte-identical from the ledger: 6/6 (`make replay`, no model calls).
- Calibration: Haiku 17/18, Sonnet 17/18 agent solve rate (so tasks are fairly easy for those agents).
- **Portability:** same gates run on other repos — jsoncpp 6/8, zod 4/8 shipped (other languages!).
- Cost: $29.41 per shipped task on click ($37.12 average over 16 tasks; $593.84 total list-price, rejected candidates included). They compare against Epoch AI's $200–$2,000 per RL task.

## Their most interesting studies
1. **Canary story:** a reviewer wrote a probe that forced every failed test to pass except tests whose name contains "canary"; against the first verifier it scored 1.0 because the canary's *name gave it away*. Fixed: canary named like a hidden test, hidden lists closed to the test process, probes t8/t9 added.
2. **What each repair round buys:** attacks written by *other* models (Sonnet, Haiku) that no repair agent ever saw: first draft rejected 79% → after 2 repairs 86% → shipped 90%. **92 unseen patches fooled the first draft; 14 still fool the shipped tests** (Sonnet judged all 14 wrong ⇒ real gaps). They publish this gap openly.
3. **Cheaper models for attack/repair:** committed a decision rule *before* running; Opus found 78 confirmed holes, Sonnet 62, Haiku 30.

## Why models/agents "fail" in their data
Mostly about **tests being gameable**, not model perception: agents/probes reach reward 1.0 by tampering with the test process; hidden wrong patches pass weak tests. Indicates: reward = trust in verifier; fix = canaries, closed lists, held-out attackers.
## How to improve (their view)
Improve the *verifier*: repair loop + independent attackers from another model; show which fraction of unseen attacks each draft rejects.

## Where they beat us (process, not domain)
- **Numbers generated from files, CI enforces README == evidence** (`tools/sync_docs.py --check`). Our docs have stale numbers.
- **Held-out attack measurement** (attacks never seen by repair) — analogue for us: held-out *seeds/model prompts* for fault injection.
- **Committing the decision rule before the experiment** (pre-registration) — also done by EkaYantra.
- Publishing cost per accepted item with a comparison to market price.
- Replay from ledger with zero model calls.
## Where we beat them
Track 2 domain with measured frontier failures; they report agents solving 17/18 (easy tasks).
## What we should change / borrow
1. Generate every README/deck number from `runs/` by script and add a CI check (kills our stale-doc risk).
2. Report **cost per accepted item** (we have $0 model cost per item and 0.72 CPU-s: say it with a table).
3. Add a "held-out fault" test: inject fault types the gates were not tuned on.
4. Pre-register one experiment before finale (e.g. predicted bolt-circle accuracy with n holes) then report outcome.
