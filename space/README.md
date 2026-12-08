---
title: Third Angle Factory
emoji: 📐
colorFrom: gray
colorTo: red
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: Live API for the Third Angle visual task factory
---

# Third Angle — live factory API

The backend behind the **Factory** tab of https://thirdangle-study.vercel.app. It runs the real
`thirdangle` pipeline: generate an engineering-drawing task from a seed, certify its answer without any
model, run the validity gates, and inject faults to show the gates catch them.

Endpoints: `/api/generate`, `/api/faults`, `/api/batch`, `/api/download`, `/api/health`
(interactive docs at `/api/docs`). Source: https://github.com/Sanjay-Sunil/third-angle
