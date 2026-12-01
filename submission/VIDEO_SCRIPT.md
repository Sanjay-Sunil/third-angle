# Demo video script (about 4 minutes)

Record the screen at 1080p. Speak slowly; one idea per scene.

| Time | Screen | Say |
| --- | --- | --- |
| 0:00-0:20 | A mirror item (L6 odd one out) full screen | "Three of these are the same part rotated. One is its mirror image. A machinist must get this right every time. Can frontier AI?" |
| 0:20-0:45 | Terminal: `thirdangle generate --out data/demo --per-level 10` | "Third Angle is a factory. One command makes hundreds of new engineering-drawing tasks in seconds, from a seed, so nobody can memorise them." |
| 0:45-1:30 | Open a count item and `runs/gates_v2.json` | "Every answer is proved, not labelled. A CP-SAT solver shows the drawing forces the cube count. Two independent solvers agree on every mirror answer. Our gates rebuild all 172 items byte-for-byte, and catch all 15 faults we inject on purpose." |
| 1:30-2:00 | `thirdangle eval ... --modes image,blind,swap` | "We test models through their own command-line tools, in empty sandboxes, so they cannot see the answers. We add controls: no image, wrong image, geometry as text, rotated option order." |
| 2:00-2:50 | `docs/results/index.html`: accuracy chart | "The result: on the same certified items, Gemini 4 Hydrogen is near perfect on mirror tasks and 81 percent on the hardest matching, while GPT-6 Luna is at chance on the same items, and solved zero matching items once we rotated the option order. It was also 80 percent sure of 17 wrong answers." |
| 2:50-3:20 | Human study page, then the humans row | "People can do these: [HUMAN] percent, in about [HUMAN] seconds each." |
| 3:20-3:45 | First-angle sheet and a phone-photo twin | "Dials make it harder in realistic ways: first-angle drawings, the Indian standard, and photos of printouts." |
| 3:45-4:00 | README | "Third Angle: certified, endless, and honest about where AI still can't read a drawing. Code and data are in the repo." |
