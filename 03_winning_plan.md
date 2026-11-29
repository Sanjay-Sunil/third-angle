# Winning plan: Whetstone (Track 1) and Breakpoint (Track 2)

Drafted 23 Nov 2026. Source doc: https://claude.ai/artifact/MAmBtcKQrav8rFGhLPCjJ7

**Core idea:** other teams build factories that make valid tasks. We build factories that prove each task is fair and measurably hard, because validity alone did not stop models solving 95-99% of other teams' tasks.

No plan guarantees a win. This aims to score well on all five criteria; the result depends on execution and on what other teams submit.

## The gap we exploit

Validity is not the same as hard. The NYC 2nd-prize team's five tasks all passed validity, yet Haiku 5.5 solved each 3 out of 3 times. IncidentForge reports claude-code at 99%. A bar-chart repo reports 95-97%. Tasks every model solves teach and test nothing.

Both ideas share one principle: every task ships with measured evidence that it is fair (a human or reference solver agrees; the instructions contain everything the tests need) and hard (a real model, run in the loop, fails a meaningful share of the time).

This is an inference from READMEs I read but did not run. A team could add these checks without advertising them.

## Track 1: Whetstone, a task factory that sharpens tasks until they cut

Whetstone turns any repo into task packages, runs real solver agents against each task, and keeps only tasks that are fair and land in a target difficulty band. Tasks that are too easy are rewritten harder instead of discarded.

**Pipeline, cheapest gate first**

1. **Intake.** Clone at a pinned commit. An agent infers build and test commands and writes the Dockerfile. Baseline tests must pass twice (catches flaky repos). Support Python plus at least one more language (TypeScript or Go); most competitor repos target Python.
2. **Three feature sources.** Real feature commits from git history (parent commit is the start, the diff is the reference); feature removal (cut a self-contained feature out and ask for it back); gaps (TODOs, documented but missing behaviour). Each task is tagged with source, files touched, modules spanned and size.
3. **Spec and tests by separate agents.** The spec writer describes behaviour and the interface only. The test writer sees the reference. A leak audit rejects any instruction that names solution internals.
4. **Table-stakes validity.** Oracle 1.0, no-op 0.0, fail-to-pass and pass-to-pass tests, three stability reruns, mutation score about 0.6 or more, Harbor schema lint, no network.
5. **Fairness audit (new).** Several solver attempts run in the sandbox. Each failing attempt is triaged by a judge model: genuine bug, ambiguous spec, or over-narrow test. Ambiguous spec gets patched; over-narrow test gets loosened. Difficulty only counts when failures are fair. It also checks that a valid alternative implementation passes, which mutation testing alone does not.
6. **Difficulty calibration (new).** Measure pass rate with a cheap and a stronger solver, three attempts each. Keep tasks in a middle band (for example 20-70% for the mid-tier model): above it teaches nothing, near zero is often broken. Too-easy tasks go through hardening operators: drop implementation hints, compose with a neighbouring feature, add a cross-cutting constraint such as backward compatibility, move edge cases into a spec appendix, require changes in two or more modules. Each rewrite re-runs every gate, up to three rounds.
7. **Contamination probe (new, cheap).** Ask a model for the solution from the instruction alone and compare to the reference by AST similarity. A near match means memorised, so reject.
8. **Coverage-guided variation.** Sampling fills empty cells of a map (source x modules spanned x size), like coverage-guided fuzzing, so the batch is diverse by construction.

**What judges see.** One command runs the factory and writes Harbor task folders plus a factory report: gate funnel (candidates to accepted), difficulty histogram, coverage map, cost per accepted task, and an Evidence Card per task. The demo shows a task solved 3 of 3 before hardening and 1 of 3 after. A limitations section states what is not guaranteed. Use at least one repo the team has never seen, and one non-Python repo, to prove reusability.

## Track 2: Breakpoint, a visual task factory that finds where models break

Breakpoint generates mechanism diagrams (gear trains, belt drives, pulley and lever systems) from data, with every difficulty factor exposed as a dial. It sweeps the dials to find the exact setting where frontier models stop reading the picture, while a programmatic solver stays at 100%.

**Why this domain.** Gears and pulleys need the model to trace connections and simulate motion, not just recognise objects. The paper [Probing Mechanical Reasoning in Large Vision Language Models](https://arxiv.org/abs/2410.00318) tested 26 VLMs on 155 hand-made experiments and found gear systems and fluid mechanics the weakest areas, with no gain from larger models. That is a published hint, not proof for today's frontier models, so a Day-1 pilot decides. It is a fixed small set, not a generator: nobody there can dial difficulty or produce thousands of items. None of the 5 Track 2 repos found cover mechanisms (they cover charts, circuits, floor plans, reflections, ceiling voids, topographic maps). Real-world framing: reading mechanical drawings in maintenance manuals, engineering exams, robotics assembly. No error-cost statistics are available, so state it as a use case, not a number.

**Pipeline**

1. **Data first.** A seed (hashed with SHA) samples a scene spec: gear teeth, mesh graph, belt crossings, rope segments, lever arms. Same seed gives a byte-identical image and answer.
2. **Two render passes.** A normal image, plus an ID pass that marks which pixels belong to which part.
3. **Questions with computed answers.** Direction of a chosen gear, speed ratio, which weight rises, what happens if one part is removed. Answers come from the spec, never from a model.
4. **Two independent solvers must agree.** For example graph parity against numerical angular-velocity propagation. A disagreement means a generator bug, so drop the item.
5. **Visibility certificate.** Every part needed for the answer must show at least a minimum number of pixels in the ID pass. This guarantees the answer can be read from the image and removes the ambiguity complaint.
6. **Control tests.** No-image and wrong-image runs must land near chance. Re-render with new colours, fonts and line widths: the answer must not change. Paired perturbation: a minimal edit that flips the answer; a model that really looks should flip too. Answer classes balanced so priors cannot win.
7. **Dial sweep (the headline result).** For each family, render levels 1-5 of chain length, crossings, distractor parts, rotation and clutter. Score at least two frontier models with confidence intervals. The breakpoint is the first level where accuracy drops below a threshold. Output: accuracy-versus-level curves per model and a frontier set where the best model fails.
8. **Human-checkable.** Each item can export a solution overlay (traced path highlighted) so a reviewer verifies it in seconds. Spot-check 30 items by hand and report agreement.

**Reusability.** A family is a plugin with four functions: `sample`, `render`, `questions`, `solve`. Ship two polished families and a third stub so organisers can add their own.

**What judges see.** A dataset with levels, a one-line generator command, and one chart: model accuracy falling off a cliff while the programmatic solver stays flat. Numbers must come from our real runs, not from this plan.

## How each feature maps to the judging criteria

| Criterion (weight) | Whetstone (Track 1) | Breakpoint (Track 2) |
| --- | --- | --- |
| Implementation (25%) | One command, caching, cheapest gate first, multi-language intake, cost report | Seeded CLI, plugin interface, two render passes, evaluation harness with confidence intervals |
| Validity (25%) | Oracle and no-op, mutation score, stability reruns, fairness audit, alternative-solution check | Two independent solvers, visibility certificate, no-image and wrong-image controls, cosmetic invariance |
| Variation (20%) | Three feature sources and a coverage map that fills empty cells | Five difficulty dials, two families, balanced answer classes |
| Originality (15%) | Calibrated difficulty band, hardening operators, contamination probe | A mechanisms domain nobody else covers, and the breakpoint finder |
| Impact (15%) | Tasks with real training signal, since too-easy tasks are dropped | A model-failure map by dial, plus a human-checkable overlay for every item |

## Risks and fallbacks

| Risk | Fallback |
| --- | --- |
| Frontier models already solve mechanism diagrams at 90% or more | Day-1 pilot: 50 items per family at levels 1 and 5. If the best model is above 90% at level 5, add dials (isometric view, occlusion, clutter) or switch to transit-map routes or pipe-and-valve networks |
| Hardening makes tasks ambiguous instead of hard | The fairness audit runs after every hardening round; a task that fails it is dropped |
| Model API cost and time | Small solver first, three attempts, cached runs, a budget cap per task, cost reported openly |
| Docker builds fail on an unseen repo | Accept fewer tasks and report the funnel honestly rather than weakening gates |
| One team cannot do both tracks | Both ideas share a calibration harness (run solver, sample, compute rate, band filter) and the Evidence Card format. Unknown whether Hack2Skill allows entries to both tracks: check the rules. If only one is allowed, Track 2 has fewer public competitors (5 repos against 8) |

## 13-day plan to 6 Dec, four people

(Written 23 Nov, so day 1 was 23 Nov. Re-time it from today.)

1. **Days 1-2.** Shared calibration harness and Evidence Card format. Track 2 pilot decides the domain. Track 1 intake on two repos.
2. **Days 3-6.** Track 1: feature sources, spec and test agents, validity gates. Track 2: gear family end to end, solvers, ID pass.
3. **Days 7-9.** Track 1: fairness audit and hardening loop. Track 2: second family, controls, dial sweep on two models.
4. **Days 10-11.** Run the full demos. Produce the funnel, difficulty histogram and breakpoint chart. Spot-check 30 items by hand.
5. **Days 12-13.** README with honest limitations, demo video, buffer for failures, submit before 6 Dec.

## Sources

- Prior art doc (our earlier research): https://claude.ai/artifact/1B7DjZfW829xjP8D1Z1bgD
- Probing Mechanical Reasoning in Large Vision Language Models (Sun et al., ICLR 2025 workshop): https://arxiv.org/abs/2410.00318 . Only search excerpts were read, not the full paper.
- Hack2Skill event page: https://hack2skill.com/event/innodata
