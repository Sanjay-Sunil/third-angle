# Third Angle: build log

Track 2 (Visual Task Factory), Innodata AI Hackathon. Deadline Sun 6 Dec 2026, 11:59 PM IST (target 6 PM).
Plan: https://claude.ai/artifact/FD8oumZqrKnffWtaGuZRuS

## Decisions
- Eval through logged-in CLIs only (claude, codex, gemini). No API keys. Budget cap $50.
- Pilot gate: if frontier models score >= 90% on the hardest items, stop and ask the team.
- CadQuery dropped: its SVG exporter scales each view separately and picks arbitrary up-vectors.
  Wrote an exact voxel renderer instead (visible lines = depth jumps, hidden = 3D feature edges).
- `claude -p` isolation: `--bare` needs an API key, and a Read-permission rule combined with
  `--setting-sources project` hung. Final: image sent inline as base64 via `--input-format stream-json`,
  `--tools ""`, empty temp cwd. About 6.8k input tokens, about $0.02 per Haiku call, no file access.

## Log
### 1 Dec
- Geometry core (`voxel.py`), renderer (`render.py`), CP-SAT certifier (`certify.py`).
- Families: mirror (F3), match (F2), count (F1). Pilot set: 48 items in 4 s.
- Eval: backends with cache, parser, runner (image / blind / text modes), scoring (Wilson CI, ECE,
  confidently-wrong rate, repeat consistency).
- Tests: 32 passing.
- codex token expired and gemini not logged in: user must run `codex login` and `gemini` once.

## Lessons (self-improvement)
- Test expectations about symmetry need care: equal-length arms create mirror planes (achiral).
- Always pass `< /dev/null` to CLIs in scripts; claude waits 3 s for stdin otherwise.
- `pkill -f "<pattern>"` matched the shell running it and killed the command (exit 144). Never pkill by a
  pattern that appears in the same command line. Killing processes is also blocked by the permission
  classifier, so let stray CLI calls finish on their own.
- CLI eval throughput is about 1 result/min at 3 workers (calls take 15-70 s, Opus longer). Prioritise the
  decisive cells (hardest levels, strongest models) before full sweeps; the cache makes reruns free.

### 1 Dec (afternoon)
- Gates + fault injection: 48/48 items pass; 15/15 injected faults caught.
- Human study page (offline HTML, exports JSON) + scorer.
- HTML report: accuracy by level with Wilson CIs, seeing-vs-reasoning bars, calibration plot, failure gallery.
- Medium dial: seeded photocopy and phone-photo twins (same answer), rebuilt by the gates.
- Interim pilot (Haiku): match 2/8 = chance; mirror 10/16 but 88% of answers were "mirror" (answer bias).
- Bug found by visual check: first-angle layout flipped the plan view. In both systems the views are
  identical; only placement differs. Fixed (pilot used third angle only, so unaffected).

### Pilot gate result (hardest levels 3-4, n=8 per cell, CLI-served Claude models)
| Model | Mirror | Match |
| --- | --- | --- |
| Opus | 8/8 (100%, CI 68-100%) | 5/8 (62%) |
| Sonnet | 4/8 (always "mirror") | 1/8 |
| Haiku (all levels) | 10/16 (88% "mirror") | 3/10 |
Total spend so far: $3.49. Opus crossed the 90% stop rule on mirror -> paused and asked the team.

### Hardening (user chose: stay Track 2, harden)
- Mirror L5 (line drawing, B from another viewpoint) and L6 (odd one out of four). Opus: L5 4/4, L6 3/4.
- Research-driven tests: circular eval (MMBench), PIA position-bias metric, direct-vs-reasoning prompt,
  wrong-image swap control, reworded-prompt agreement.
- Evaluators: Claude testing stopped (user request). Gemini CLI rejects individual accounts; codex free plan
  limited until 9 Dec. Added free Gemini API backend (needs GEMINI_API_KEY in .env); user re-logging codex.
- v2 dataset: 172 items (mirror L1-6, match with circular copies, count with first-angle mix, photo twins);
  all gates pass, 15/15 faults caught. v1 retired (never evaluated; regenerable from seed 2026).
- Evaluators now: agy (Gemini 4 Hydrogen, sandboxed temp dir) and codex gpt-6-luna (new account).
- Gemini rerun after account switch: mirror L5 4/5, L6 2/3 (6 calls still timing out).
- Hosted human study live: https://thirdangle-study.vercel.app (Vercel) -> Supabase project "pendi",
  table thirdangle_responses. Verified: insert 201, duplicate email 409, public read blocked 401.
  One test row "TEST - delete me" (selftest@thirdangle.dev) to delete in the dashboard.
