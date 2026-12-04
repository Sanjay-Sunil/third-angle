# Demo video script (about 4 minutes, end to end)

The guide asks for "a video demonstration showing the pipeline operating end-to-end". Record the screen at
1080p, speak slowly, one idea per scene. Everything shown runs from the repo.

| Time | Screen | Say |
| --- | --- | --- |
| 0:00-0:20 | A bolt-circle item (`data/v4/images/boltcircle-L1-0000.png`) full screen | "How many holes? A machinist has to get this right every time. Gemini 4 Hydrogen and GPT-6 Luna got it right once or twice in 24, usually while saying they were 80 percent sure." |
| 0:20-0:45 | Terminal: `docker build -t thirdangle . && docker run --rm thirdangle` | "Third Angle is a factory, not a dataset. One command in Docker builds fresh engineering-drawing tasks for all ten families from a seed, so nothing can be memorised." |
| 0:45-1:30 | The demo output: gates 80/80, faults 15/15, 54 tests; then a count item and `runs/gates_v4.json` | "Every answer is proved, not labelled: a CP-SAT solver shows the drawing forces the cube count, a pixel recount confirms every hole, a segment walk confirms every pipe. The gates rebuild every item byte for byte and catch every fault we inject on purpose." |
| 1:30-2:00 | The four new families side by side (routing, spot, scale, impossible) | "Five families come from failures published this year: counting against expectation, tracing lines, spotting a wrong view, scale reading, and Penrose-style impossible figures, where the proof is a cycle in the drawing." |
| 2:00-2:30 | `runs/trial2_tooluse.jsonl` vs `runs/trial2.jsonl`, then `eval/backends.py` tool check | "Then we caught the evaluator. Gemini's agent CLI wrote Python to count gear teeth. With tools off it said 88 for a 75-tooth gear, 98 percent sure. Now every call is checked, and any call that runs code is thrown out." |
| 2:30-3:20 | `docs/results/v4/index.html`: family chart, then breaking-point chart | "Results on 120 certified items: bolt circles one and two out of 24; the vendors fail on different skills; Opus 5.5 leads but is weakest on impossible figures. The dials work: GPT-6 Luna drops from 45 to 15 percent when the same drawing is a phone photo, and the breaking-point search finds it cannot trace eight pipes." |
| 3:20-3:45 | A certificate in `data/v4/items.jsonl` next to its image | "Every task is solvable by construction: each certificate shows the image alone decides the answer. Anyone can take the same items in our hosted study." |
| 3:45-4:00 | README and `docs/TECHNICAL.md` | "Third Angle: proof-carrying tasks, tool-free evaluation, and dials that keep up with new models. Code, data, every model answer and the technical write-up are in the repo." |
