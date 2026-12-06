# Hack2Skill portal fields

**Challenge:** Track 2, Visual Task Factory

**Team:** KKCA: Sanjay S (leader), Johnston Purathoor Saji, Abhijith Ambadi, Nevil Mathew Sanish

**Prototype name:** Third Angle

**Prototype brief (paste):**
Third Angle is a visual task factory for engineering drawings, the documents that run manufacturing. From a
seed it builds a part, draws it exactly as a drafting textbook would (orthographic views with hidden lines,
first- or third-angle projection, isometric pictures, piping layouts, flanges, shafts) and asks the questions
a machinist must get right. Ten task families cover mental rotation and mirror parts, views to 3D, counting,
section views, assembly fit, and five families built from failure modes published in 2026 research: bolt
circles (counting against expectation), pipe routing (path tracing), spotting a wrong view, scale reading and
Penrose-style impossible figures. Every answer is proved without any model (CP-SAT, twin solvers, pixel
recounts, segment walks, occlusion-cycle proofs), so the image alone decides it. Gates rebuild all 340 frozen
items byte-for-byte, also inside Docker, and catch 15/15 injected faults. We evaluated Claude Opus 5.5,
Gemini 4 Hydrogen and GPT-6 Luna through their own CLIs and caught the agent CLIs running Python on the images;
every reported call is tool-free. Gemini and GPT-6 Luna count bolt-circle holes right 1 and 2 times in 24,
usually at 80%+ confidence; the vendors fail on different skills, and difficulty dials (pipes, photo medium,
option gap) move accuracy from near perfect to chance. We also tested whether the factory can close a gap it
finds, not just report it: four worked examples of a counting method shown before the same 24 certified
bolt-circle questions. It did not move the weak models (Luna 2/24 before and after; Gemini 1/24 to 3/24,
inside the noise), and over a third of their wrong coached answers simply copied one of the four examples'
own numbers instead of the item's true count; Opus, already strong here, barely moved and never copied an
example -- reported honestly either way (see docs/results/v4/teach_boltcircle.json).

**Technologies:** Python 3.11, NumPy, OR-Tools CP-SAT, cairosvg (exact SVG renderer), Pillow, OpenCV,
matplotlib, pytest, Docker; model CLIs (Claude Code, Codex, Antigravity); Vercel + Supabase (human study);
Harbor task export.

**GitHub repository:** https://github.com/Sanjay-Sunil/third-angle

**Demo video:** https://youtu.be/nFy-Lkc4dxw (webcam + slide-deck recording, script:
`submission/VIDEO_SCRIPT_WEBCAM.md`)

**Deck:** `submission/ThirdAngle_deck.pptx` (mandatory template, 17 slides; PDF alongside)

**Live site (optional, for judges):** https://thirdangle-study.vercel.app — bring-your-own-key tab lets
anyone paste an API key for Claude, GPT or Gemini and run it against a sample of the certified v4 items in
the browser, scored the same way as the report (invalid keys and text-only/incompatible models are caught
and explained inline; the key is forwarded to the provider for one request and never stored). A "Coach it
first" toggle shows the model four worked counting examples before a bolt-circle question, live, with your
own key. A leaderboard
tab compares every model we've tested, with charts by family, by level and by calibration. The original
human quiz (same items, no key needed) is still at https://thirdangle-study.vercel.app/quiz.
