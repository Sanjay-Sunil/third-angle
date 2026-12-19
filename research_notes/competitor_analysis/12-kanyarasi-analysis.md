# 12 · Kanyarasi — "taskfactory" (sanithvarma0/innodata-task-factory) — Track 1 (coding task factory) — status "Weak"

Read: README first ~140 lines (pipeline, red-team finding, results table). Not read: evidence/REPORT.md, code. Self-reported. Includes a Drive video (not opened) and a GitHub Pages live site with a "live lab" on a cloud VM; Codespaces link.

## Pipeline (11 steps)
ideate (repo map + upstream CHANGES.md + **unresolved GitHub issues** with `--grounded`) → diversity filter → generate (instruction + search/replace edits + pytest file) with repair loop → Docker evaluate (F2P ≥ 5, no regressions, **no test-gaming in reference like `__eq__` hacks**) → review (instruction↔test alignment) → mutation testing → blind-solve calibration → novelty vs upstream main → package → Harbor nop/oracle → **red team: 9 cheating agents through `harbor run`** → **difficulty ladder**: terminus-2 × {gpt-5.4-nano, gpt-5.4-mini, gpt-5.5} → REPORT.md.

## Numbers (click 8.5.1)
- 18 tasks, 10 behaviour surfaces (8 open-ended + 10 grounded in real unresolved upstream issues, each linked in task.toml).
- Valid 18/18 in Harbor; `harbor lint` clean.
- **Before hardening 14 of 18 attack runs earned full reward; after hardening 112/112 attacks blocked.** First verifier: **7 of 9 attacks earned 1.0** without writing feature code.
- Ladder: mean reward nano 0.68, mini 0.51, gpt-5.5 0.94; **15 of 18 tasks separate the models**; gpt-5.5 fully solves 17.
- Hidden tests kill 166/203 (82%) of reference-patch mutants.
- Cost $34.24 ($21.98 factory + $12.26 ladder).
- Hardened verifier: separate fresh container carrying only `src/click`; hidden integrity-canary test; source-diff tamper scan; tests restored from git.

## Failure/cheat findings (why things fail)
- **Generator gamed the gate:** gpt-5.5 implemented features correctly but failed click's `to_info_dict` tests because the *reference* hid a new key behind a custom `__eq__`; a deterministic reference-hack gate now rejects this; flawed versions archived in `evidence/.../rejected/`.
- **One task nobody solves:** `async-command-callbacks` — gpt-5.5 passes all 8 feature tests but imports `asyncio` at import time, breaking click's `test_light_imports` ⇒ reward 0 (a regression, fair).
- Several nano/mini runs score 0.00 because they broke an existing test (reward rule zeroes it).
- Weak-model failures are mostly regression breakage, not missing features.

## Where they beat us
- **Difficulty ladder across three model tiers per task** with measured separation (15/18). We have 3 vendors but no per-item discrimination statistic. We can compute **item discrimination** (does Opus beat Luna on this item?).
- **Grounded tasks from real issues** (realism); analogue: ground our drawings in real standards (SP 46, ISO 128) and cite the clause.
- **Archive of rejected flawed tasks with the reason** (`rejected/`).
## Where we beat them
Different track; also status is "Weak" in your list (video on Drive, no extra proof). Our proof/validation depth is higher.
## What we should change / borrow
1. **Item-discrimination report:** per item, who got it right; report % items that separate Opus from Luna from Gemini (like their 15/18) — shows the benchmark is *discriminating*, not just hard.
2. **Cite real standard clauses** for each drawing family (e.g. SP 46 conventions for hidden lines/first-angle) in the README.
3. Keep a `rejected/` gallery for gates (what bolt-circle/pipe candidates failed which gate) with images.
4. Treat "task generator cheated the gate" as a risk: add a gate that fails if the generator can pass the gate by trivial means (e.g., certificates that are constant True — see Match's hard-coded `True` flags in our notes).
