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
| All tools and models declared | Met for evaluated models and CLIs (section 7); see open item 2 |
| Walkthrough demo video | **Open** | `submission/VIDEO_SCRIPT.md` exists; `submission/PORTAL.md` still has the `<video URL>` placeholder |
| Team of 1 to 4 | Met | 4 members listed in README and `LICENSE` |
| Security scope: no vulnerabilities, malware, external network or real credentials in tasks | Met | Tasks are image questions with locally proved answers; a pattern scan for API keys found none; `.env` is git-ignored |
| Finalist presentation, 20 December | Pending | Deck in `submission/` |

## Re-run in this check

| Check | Result |
| --- | --- |
| `pytest -q` | 62 passed |
| `scripts/demo.sh`: generate 80 fresh items (all 10 families, seed 99) | 80/80 pass every gate; faults caught 5/5 wrong answer, 5/5 swapped image, 5/5 tampered certificate |
| Frozen `data/v4` rebuilt from seeds and certificates re-checked | 120/120 pass, 0 failed |
| Report rebuilt from `runs/v4.jsonl` | Built without error |

## Corrections made

- README family table showed old ranges (bolt circle 23-79, pipe routing 6-12 pipes / 8-14 bends). Now 61-140 and
  10-16 pipes / 12-20 bends per pipe, matching the code and `docs/TECHNICAL.md`.

## Open items (not fixable from the repository)

1. **Demo video URL.** Record the walkthrough and replace `<video URL>` in `submission/PORTAL.md`.
2. **Coding agents used to build the project.** The guide asks that all tools and models be declared. Section 7 of
   `docs/TECHNICAL.md` covers the models that were evaluated. If coding agents or assistants were used to write the
   pipeline, add them there (the guide states this explicitly for Track 1; declaring them is the safe reading).
3. **Byte-identical claim.** README says all frozen items rebuild byte-identically on the authors' machine and in
   Docker. In this check (Python 3.13, no Docker, different fonts), 24 of 120 v4 items were byte-identical and the
   other 96 differed only by renderer drift (maximum 0.0062), still passing every gate. The Docker image
   (Python 3.11, pinned fonts) was not built here, so the Docker claim is not re-verified by this check. Run
   `docker build -t thirdangle . && docker run --rm thirdangle` before the judges do.
4. **Docker run.** Judges execute submissions in a standardized Docker environment. No Docker daemon was available
   in this check, so the Dockerfile build was not exercised.
