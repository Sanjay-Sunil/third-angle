# YouTube upload — copy-paste fields

Video file: `submission/Video/ThirdAngle_final.mp4` (7:51)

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

In this video: the problem, how the factory works, why five of the ten task families come straight
out of 2026 failure-mode research, how we caught an evaluator secretly running code instead of
looking at the image, the headline results (and how overconfident these models are when they're
wrong), the difficulty dials that break models on demand, and an honest attempt at teaching a model
past its own gap.

00:00 Intro
00:14 The problem
01:18 Team & what we built
01:47 Ten task families
02:08 Research-driven design
03:10 Evaluation landscape
03:48 We caught the evaluator cheating
04:35 Headline results
04:50 Overconfidence
05:04 Breaking point
05:18 Teaching the gap
06:57 Cost & reuse
07:13 Close & repo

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

## After upload

1. Copy the video URL.
2. Paste it into the Hack2Skill portal's "Demo video" field (see `submission/PORTAL.md`).
3. Add it as an unlisted/public link in the repo README if you want it visible there too.
