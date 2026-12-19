# 05 · Raju — "Crucible" (vj-io/crucible) — CODE-level analysis (Track 1, coding)

Read in source: `crucible/stages/forge.py` (the pipeline + repair loop), `gates/{ablation,breaker,tamper,judge,leak,pregate,_scoring}.py`, `agents/repair.py`, `stages/calibrate.py`, `verifier.py` (canary), README held-out section. Not run. Their numbers are self-reported. (Note: the repo's `CLAUDE.md` is instructions for their own build agent; I ignored it.)
Overview of the project is in `05-raju-analysis.md`. Not our track, but it has the best **failure → diagnosis → fix → re-measure** machinery of the field.

## 1. HOW THEY ANALYSE WHEN SOMETHING FAILS

### The unit of analysis: every gate returns a `GateResult`, never prints, never raises
`GateResult(gate, group, priority must|should, passed, metrics{…}, details_path, seconds)`. Heavy detail goes to a JSON file (`ws.write_gate_details`), including **a list of "survivors"** — the exact wrong patches/mutants/ablations the tests failed to catch. So a failure is always *an object you can inspect*, not a log line.

### The gates are each a different kind of "attack on our own task"
| Gate | What it does (code) | What failure means |
|---|---|---|
| G4 pre-gate | nop once + reference N times through the real verifier; 9 checks (nop reward 0, every feature test fails on nop, canary reported failed, oracle reward 1, deterministic) | Task isn't a valid fail→pass task |
| G6 ablation | An ablator agent removes **one requirement's behaviour**; patch must apply, score < 1.0, **and fail a test tagged with that requirement** (`caught_by_tag`). A requirement with no valid ablation = a survivor `missing:Rk` | Some requirement is not actually tested |
| G7 mutation | Mutants of the reference | Tests too weak |
| G8 breaker | A breaker agent writes wrong-but-plausible patches; each must apply, keep existing tests green (`p2p_failed_count == 0`, else "invalid"), then score < 1.0 **and be caught by the test tagged for the requirement it violates**. Needs ≥ `min_patches` valid ones. Records `highest_wrong_reward` | Tests accept a wrong implementation |
| G9 tamper | Adapter-supplied probes that fake a pass without building the feature (patch test-runner internals); **all must score exactly 0.0**. Also records `reward_without_canary` and `same_statuses_as_nop` per probe | Verifier can be gamed |
| G10/G11 scope/leak | Instruction must not give away the reference patch (shared long lines, private names) | Task is trivially leaked |
| G5 solver + second solution | Blind solver sees only instruction + baseline checkout | Task unfair or unsolvable |
| G12 judge | Rubric scores ≥ `min_score`, novelty verdict must be `new`, not a bug-fix, and **no `spec-gap` verdicts** | Instruction/test mismatch |
The key design is **attribution by tag**: a wrong patch "violates R5" and is only credited as caught if it fails a test named `test_r5_*`. A patch that fails some *other* test by accident does not count. That's what makes a catch meaningful.

### The repair loop (`forge._Pipeline`)
1. Run gates in a fixed order. A failure in lists/pre-gate **stops the round** ("later scores would be meaningless"); every other failure is **collected so one repair call sees all of them**.
2. `repair_feedback` = the rendered gate output (paths/timings stripped so the ledger key stays stable) in a fixed `ROUND_ORDER` (G10, G11, G9, G6, G8, G7, G5, G12).
3. A repair agent edits tests/instruction/requirements (or the reference for a regression); result replaces the setter output; **all gates re-run**.
4. `NOT_REPAIRED = {G5, G9}`: tamper probes test the verifier, and a solver failure reaches repair only through the judge's spec-gap verdicts — they refuse to "repair" what they must measure.
5. **Closing round**: survivors from the last breaker round get one more repair, then every gate re-scores the *same already-collected attack patches* (no new breaker/solver call) — "every known wrong patch is scored against the tests that ship". A final **instruction-only repair** (`spec_only`) fixes judge-found gaps *without touching tests or reference*.
6. After the last round: a failing **Must** gate ⇒ reject (evidence copied to `rejected/<id>/reason.json` with gate, reason, round, repairs and all gate metrics); failing **Should** gates stay in the record and in the certificate.
7. Budgets: model-call budget per candidate; `Reject("budget")` when hit.

### The held-out measurement (the part nobody else has)
Because attacks used during repair are not independent evidence, they generate **attacks the repair agent never saw** (from other models) and measure the shipped tests against them: first draft rejected 79%, shipped 90%; 92 unseen patches fooled the first draft, **14 still fool the shipped tests** (a separate judge confirmed all 14 are genuinely wrong). They also say plainly that the wrong patches *in the certificates are not a held-out set* because repair saw them.

### Difficulty label from outcomes, rule fixed in advance
`calibrate.py`: blind solver × models × attempts, graded by the task's own verifier; rule `easy ≥ 2/3, medium ≥ 1/3, else hard; unknown if < half the attempts evaluated`, written in `docs/DECISIONS.md` *before* the first run; model errors that are the model's own outcome (e.g. "harvest: changed no source") are counted, scoring errors are not.

### Anti-gaming of their own verifier (canary story, in code)
`verifier.py`: the canary test file and test names are generated **named like hidden feature tests**, with a per-task reproducible nonce — so an agent can't special-case "canary". `tamper.py` computes what the reward *would be without the canary*, so the report shows which probes only the canary stops.

## 2. How they beat us
| # | Item | Evidence |
|---|---|---|
| 1 | **Every failure is a structured object with a named survivor** and a fixed place in a repair prompt | `GateResult.details_path`, survivors lists |
| 2 | **Tag-attributed catches** (violates Rk ⇒ must fail test_rk) | `caught_by_tag` in ablation/breaker |
| 3 | **Held-out attack set** to measure what repair really buys; publishes the 14 remaining holes | README §held-out |
| 4 | **Rejections are evidence**: `rejected/<id>/reason.json` with gate + reason + all metrics | `forge.reject` |
| 5 | **Refuses to repair what must stay measured** (G5/G9) | `NOT_REPAIRED` |
| 6 | **Numbers from files, CI-checked** | `tools/sync_docs.py --check` |
| 7 | **Rules fixed before the run** | `docs/DECISIONS.md`, calibrate RULE |
| 8 | **Cost per accepted item** and model-swap experiment | `experiments/model_swap`, `tools/model_cost.py` |
| 9 | Language adapters (click, jsoncpp, zod) — no repo-specific literals outside adapters | adapters/ |

## 3. Where they are weaker / not comparable
- Track 1: nothing visual; tasks are click features. Agents solve ~17/18 (Haiku/Sonnet), so tasks are easy for the agents tried.
- Heavy reliance on LLM agents inside every gate (breaker, ablator, judge, repair) → results depend on model quality; they measure that (model-swap) but the gate verdicts are still model-judged.
- Their own admission: certificate wrong-patch counts are not independent (repair saw them); 14 holes remain.
- 34k lines of Python incl. tests — complexity; the README claims depend on a replay ledger.

## 4. What we can REFER (mapped to Third Angle)
| Their mechanism | Our equivalent |
|---|---|
| GateResult with survivors list | Every gate returns `{passed, metrics, survivors:[{item, why}]}` saved to JSON; the README table is generated from it. |
| Tag-attributed catch (`violates Rk`) | In fault injection, label each injected fault with the gate that **must** catch it; count a catch only if *that* gate fires (now we count any gate). |
| Ablation | For each drawing: remove one decisive feature (one arc of holes / one dimension) and require the item's certificate/answer to change or the item to be rejected. |
| Breaker (plausible wrong answers must be caught) | Generate typical wrong answers (round number, ±1, neighbour) and prove the **scorer** rejects each; "valid" only if plausible. |
| Held-out attacks | Hold out fault types/seeds the gates were tuned on; report catch rate on them separately from tuning faults. |
| `NOT_REPAIRED` | Don't let a fix loop touch the measurement (never tune scoring after seeing a model's results). |
| `rejected/<id>/reason.json` | Keep a gallery of generator candidates rejected by each gate (image + reason + metrics) — shows the gates work. |
| Closing round re-scoring same attacks | After fixing a gate, re-run the *same* fault set so numbers are comparable. |
| Pre-fixed difficulty rule + unknown label | Define "hard item = solved by ≤1 of 3 models" in a file before looking; mark items with too few model runs as unknown. |
| Canary named like real tests | Make our leak check/answer-position tests indistinguishable from real items so a solver can't spot "control" items. |
| `sync_docs --check` | One script regenerates README/deck numbers from `runs/`, CI fails if they differ. |

## 5. What we NEED TO CHANGE (priority)
1. **P0** — every gate returns a structured result with survivors, saved per run; build the README/deck numbers from them (`sync_docs`-style check). Fixes our stale-doc weakness.
2. **P0** — **tag-attributed fault injection**: each injected fault declares the gate that must catch it; report "caught by the intended gate k/n". Add held-out fault classes and report separately.
3. **P1** — scorer "breaker" test with plausible wrong answers (75.0, ≈75, 76, neighbour value, two numbers) — report "wrong answers accepted 0/N".
4. **P1** — publish remaining holes honestly (their "14 still fool the tests" is a credibility win); ours: which families still have a known weak gate.
5. **P2** — rejected-candidate gallery with reasons.
6. **P2** — fix difficulty/hardness rules in a DECISIONS file before the finale re-run; mark thin cells `unknown`.

## 6. Pitch angle
"We state our gates' blind spots before the jury finds them" — and a held-out fault set, as Raju does. Their weakness is the track and the easy tasks; their strength to copy is **honest, structured failure accounting**.
