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
