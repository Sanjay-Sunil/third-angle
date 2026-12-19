# YouTube upload — copy-paste fields

Video file: `submission/Video/ThirdAngle_final_v2.mp4` (9:31). It is the original 7:51 cut
(`ThirdAngle_final.mp4`) with a captioned 1:40 live run of the whole pipeline inserted at 1:46.
That run is also available alone as `ThirdAngle_pipeline_run.mp4`.

## Title (under 100 chars)

```
Third Angle: Can AI Read Engineering Drawings? | Innodata AI Hackathon 2026
```

Alt, shorter:
```
Third Angle — A Visual Task Factory That Breaks Frontier Vision Models
```

## Description

```
Machines ran the last era. If AI is going to help run the next one, shouldn't it be able to read
the drawings that describe a machine?

Third Angle is a factory, not a dataset: it generates fresh, proof-carrying engineering-drawing
tasks — bolt circles, pipe routing, mirror parts, section views, impossible figures — and grades
Claude Opus 5.5, Gemini 4 Hydrogen and GPT-6 Luna against them without ever using a model to check
the answer. Every certificate is a CP-SAT solve, a pixel recount, or a segment walk.

In this video: the problem, how the factory works, a live end-to-end run (fresh clone, docker build,
docker run; current repo figures: 120 new items certified, 45/45 planted faults caught, 257 tests, 420 frozen
items pass every gate. The recording itself shows the earlier run: 80 items, 15/15 faults, 62 tests), why five of the ten task families come straight
out of 2026 failure-mode research, how we caught an evaluator secretly running code instead of
looking at the image, the headline results (and how overconfident these models are when they're
wrong), the difficulty dials that break models on demand, and an honest attempt at teaching a model
past its own gap.

00:00 Intro
00:14 The problem
01:18 Team & what we built
01:46 Live run: the whole pipeline, end to end
03:26 Ten task families
03:47 Research-driven design
04:49 Evaluation landscape
05:27 We caught the evaluator cheating
06:14 Headline results
06:29 Overconfidence
06:43 Breaking point
06:57 Teaching the gap
08:36 Cost & reuse
08:52 Close & repo

Code, data, every model answer, and the technical write-up:
https://github.com/Sanjay-Sunil/third-angle

Live site — bring your own API key, run any model against the certified set, or take the human quiz:
https://thirdangle-study.vercel.app

Built for Track 2 (Visual Task Factory), Innodata AI Hackathon 2026.
Team KKCA: Sanjay S, Johnston Purathoor Saji, Abhijith Ambadi, Nevil Mathew Sanish.

#AI #MachineLearning #ComputerVision #Hackathon #LLM #EngineeringDrawings #Benchmark #Innodata
```

## Tags (comma-separated, paste into YouTube's tag field)

```
AI benchmark, vision language models, LLM evaluation, computer vision, engineering drawings,
CAD, Claude Opus, Gemini, GPT, hackathon, Innodata, machine learning, AI hallucination,
model evaluation, visual reasoning, AI research
```

## Category

`Science & Technology`

## Visibility

Unlisted (so the portal link works for judges without a public listing) — switch to Public later if
you want it discoverable.

## Thumbnail

Suggested: a crop of `docs/results/v4/accuracy_by_family.png` (the headline bar chart) side-by-side
with the bolt-circle drawing (`data/v4/images/boltcircle-L1-0000.png`) and bold text "1/24" — the
single most surprising number in the video.

## Published

Current video (9:31, with the live pipeline run): https://youtu.be/0AGB5gMMv7U — wired into
`submission/PORTAL.md`, `README.md`, `submission/COMPLIANCE.md` and both decks. The first cut (7:51, no live
run) is still at https://youtu.be/nFy-Lkc4dxw but is no longer linked anywhere.
