# Compliance check against the Innodata AI Hackathon Participant Guide

Track: **Track 2, Visual Problem & Model Evaluation**. Checked against the Participant Guide & Technical
Specifications by reading the repository and re-running what could be run in a Linux container (Python 3.13,
no Docker daemon). Track 1 items (Harbor task packages, `task.toml`, starter repositories) are not applicable.

## Deliverables

| Requirement | Status | Evidence |
| --- | --- | --- |
| Own image family and a visual problem with practical impact | Met | Engineering drawings (10 families); `README.md`, `docs/TECHNICAL.md` section 1 |
| Pipeline, task outputs, findings on model strengths and weaknesses | Met | `thirdangle/`, `data/v4`, `runs/*.jsonl`, `docs/results/v4/index.html`, README Results |
| Runnable source code with setup and run instructions | Met | README Quick start (Docker and non-Docker), `Dockerfile`, `scripts/demo.sh` |
| Sample outputs (generated tasks and model findings) | Met | Frozen datasets with SHA-256 manifests (`data/v2`, `v3`, `v4`, `v4m`), `runs/` |
| Validation evidence: logs, metrics, failure cases, manual fixes | Met | `runs/gates_v*.json`, `docs/TECHNICAL.md` sections 9 and 10, `runs/trial2_tooluse.jsonl` |
| Mutation testing (recommended) | Met | Fault injection: wrong answer, swapped image, tampered certificate; 15/15 caught per gate reports |
| Technical explanation: design, assumptions, reused components, model choices, variation | Met | `docs/TECHNICAL.md` sections 4, 5, 6, 7, 8 |
| All tools and models declared | Met: evaluated models (section 7) and Claude Opus / Sonnet coding assistants (section 7, added) |
| Walkthrough demo video | Met | https://youtu.be/0AGB5gMMv7U, linked in `submission/PORTAL.md` |
| Team of 1 to 4 | Met | 4 members listed in README and `LICENSE` |
| Security scope: no vulnerabilities, malware, external network or real credentials in tasks | Met | Tasks are image questions with locally proved answers; a pattern scan for API keys found none; `.env` is git-ignored |
| Finalist presentation, 20 December | Pending | Deck in `submission/` |

## Re-run in this check

| Check | Result |
| --- | --- |
| `pytest -q` | 62 passed |
| `scripts/demo.sh`: generate 80 fresh items (all 10 families, seed 99) | 80/80 pass every gate; faults caught 5/5 wrong answer, 5/5 swapped image, 5/5 tampered certificate |
| Frozen `data/v4` rebuilt from seeds and certificates re-checked | 200/200 pass, 0 failed |
| Report rebuilt from `runs/v4.jsonl` | Built without error |

## Corrections made

- README family table showed old ranges (bolt circle 23-79, pipe routing 6-12 pipes / 8-14 bends). Now 61-140 and
  10-16 pipes / 12-20 bends per pipe, matching the code and `docs/TECHNICAL.md`.

## Open items (not fixable from the repository)

1. Done: demo video link added.
2. Done: Claude Opus and Sonnet coding assistants declared in `docs/TECHNICAL.md`.
3. Done: **byte-identical claim verified in Docker.** On 6 December 2026, a fresh `git clone` of the public repo,
   then `docker build --no-cache -t thirdangle .` and `docker run --rm thirdangle`, exited 0: 80/80 fresh items
   passed every gate, faults caught 5/5 wrong answer, 5/5 swapped image, 5/5 tampered certificate, 62 tests
   passed, and the frozen v4 set (then 120 items) rebuilt 120/120 byte-identical (renderer drift 0). Re-run in Docker later
   that day after v4 grew to 200 items: 200/200 byte-identical, 62 tests passed, and v2 (172/172) and v3 (48/48)
   also rebuilt byte-identical, so 420/420 frozen items. Outside Docker (Python 3.13,
   other fonts) 96 of the original 120 items differed by renderer drift only, so Docker is the reference environment.
4. Done: **Docker run** exercised as above. The run was recorded and added to the demo video as a captioned
   live segment (`submission/Video/ThirdAngle_final_v2.mp4`, from 1:46; standalone `ThirdAngle_pipeline_run.mp4`),
   so the video shows the pipeline operating end to end.
