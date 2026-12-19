# 07 · Last of Us — "ClauseForge" (bhaveshmadisetty/ClauseForge) — Track 1 (coding task factory)

Read: README first ~120 lines (results table, judge commands, amendment table, quick start). Did NOT read REPORT.md, code or evidence logs. Self-reported.
Target: pallets/click 8.3.3 (note: other teams use 8.5.1), Harbor 0.25.

## What it is
Taxonomy cell → generator (Claude Code headless, edit-only sandbox at pinned commit) writes: reference impl, `instruction.md` with **clauses R1..Rn**, **clause-tagged tests**, and **one near-miss mutant per clause**. Docker gates G0–G7 → repair (≤2 rounds) → Harbor packager (G8 nop 0.0 / oracle 1.0) → cross-kill matrix, gate self-test, REPORT.md.

## Numbers
- 9 tasks accepted from 9 runs (8 cells + a 2nd sample of one cell); 62 clauses / 210 feature tests; 1,436 regression tests protected per task.
- Near-miss implementations caught **62/62** (they say this is *not* a completeness proof).
- Gate self-test: 18/18 deliberate corruptions caught by the intended gate.
- Cross-kill: 0/72 pairs where another task's solution passes ≥1 feature test (no duplicates).
- Blind solve from instruction only: **Opus 9/9, Haiku 7/9**; targeted repeat: Haiku's ByteSize regression recurred (2 of 4 attempts), Opus failed none of 12.
- Cost: $8.00 generation (~$0.89/task) + $1.40 for 3 amendments (subscription, $0 out of pocket).

## Their standout honesty: post-batch amendments (G9)
External reviewers found **3 defects every gate missed**: (1) `"1.00000000000000000000000000001B"` accepted as 1 byte because `Decimal` rounds at 28 digits; (2) completion offered already-typed values when `expose_value=False`; (3) spec ambiguity (`START` vs `Start`/`Starter` under `str.lower`). Each went back through `tf amend`; new gate **G9**: the previously shipped reference must now FAIL the amended tests (rewards 0.92 / 0.89 / 0.90). Also: **their independent behaviour audit flagged 0 of 3 known defects** — they say so ("a clean audit is weak evidence").

## Why agents fail (their data)
Haiku fails regression on `byte-size` and crashes dispatch on another; failures are precise-semantic edge cases (exact arithmetic, normalization rules), indicating small models skip edge-case specs and break existing behaviour. Wrong implementations are caught by clause-level tests.
## How to improve
Targeted spec clarity (state precision rule explicitly) → "amend loop" improves the *task*, not the model.

## Where they beat us (process)
- **Disclosed amendment table** with before/after rewards — extremely credible. We have "stale docs" but no formal "external finding → fix → re-verify" record.
- **Calibrating their own audit** (reported it caught 0 of 3 known defects).
- **Clause-level traceability**: each requirement ↔ test ↔ mutant.
- Live Docker "Live Runner" web UI re-running Harbor on any committed patch.
- Cross-kill matrix to prove tasks are distinct.
## Where we beat them
Different track; our domain is hard for frontier models; their tasks mostly solved by Opus 9/9.
## What we should change / borrow
1. Write a **findings → amendments table** for our own project (every defect found by self-audit, human audit, or competitor-comparison and the fix). We already have a list of self-caught mistakes — format it this way.
2. **Calibrate our human audit and gates** the same way: plant known defects and report how many our checks/humans catch.
3. Add **clause-level traceability** to our families: each question lists which drawing features it depends on (they and Dum Aloo both do; we have `certificate` fields — extend).
4. Add a **cross-kill/distinctness matrix** across families to show items aren't duplicates.
