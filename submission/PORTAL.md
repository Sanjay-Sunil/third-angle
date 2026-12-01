# Hack2Skill portal fields

**Challenge:** Track 2, Visual Task Factory

**Team:** KKCA: Sanjay S, Johnston Purathoor Saji, Abhijith Ambadi, Nevil Mathew Sanish

**Prototype name:** Third Angle

**Prototype brief (paste):**
Third Angle is a visual task factory for engineering drawings. From a seed it builds a 3D part, draws it
exactly as a drafting textbook would (three orthographic views with hidden lines, first- or third-angle
projection, or isometric pictures), and asks the questions a machinist must get right: is this part the
same as that one or its mirror image, which 3D picture matches these three views, how many cubes make it.
Every answer is proved without any model: two independent solvers for mirror tasks, a CP-SAT proof that
the drawing forces the count, and provably different distractors for matching. Gates rebuild all 172
items byte-for-byte and catch 100% of injected faults. We evaluated frontier models through their own
CLIs in sandboxes, with circular evaluation, no-image and wrong-image controls, calibration and a live
human study. On the same certified items Gemini 4 Hydrogen scores 81-100% while GPT-6 Luna is at or
below chance and confidently wrong, and matching views to 3D remains the hardest skill for every model.

**Technologies:** Python 3.11, NumPy, OR-Tools CP-SAT, cairosvg (exact SVG renderer), OpenCV, matplotlib,
pytest; model CLIs (Claude Code, Codex, Antigravity); Vercel + Supabase (human study); Harbor task export.

**GitHub repository:** <public repo URL>

**Demo video:** <video URL> (script: `submission/VIDEO_SCRIPT.md`)

**Deck:** mandatory template, content in `submission/DECK.md`

**Live human study:** https://thirdangle-study.vercel.app
