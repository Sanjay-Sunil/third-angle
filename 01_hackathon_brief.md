# Hackathon brief: Innodata AI Hackathon

Compiled 23-24 Nov 2026 from the Hack2Skill page, Innodata's event page, the Luma page and your screenshots. Re-check the live pages for exact submission rules, because this file is a summary.

## Two editions exist

| | NYC edition | Hack2Skill (India) edition |
| --- | --- | --- |
| Date | Sat 14 Nov 2026, 9am-5pm | Build 10 Nov to 6 Dec; finale 20 Dec |
| Place and format | In person, St. John's University; teams of 4-5, pairings announced 12 Nov | Virtual build; finalists pitch in New Delhi; team size 1-4 |
| Prizes | $5,000 / $2,500 / $1,250 | ₹5L / ₹3L / ₹2L (₹10 Lakh total) |
| Resources | Organiser model APIs and AI coding assistants | Organiser model API access, AI credits for finalists, challenge repos and task interfaces |
| Status | Over | Open until 6 Dec |

Yours is the Hack2Skill India edition. Your team is shown as "KKCA" with 4 members in your screenshot.

Pages: https://hack2skill.com/event/innodata, https://innodata.com/events/innodata-hackathon-2026/, https://luma.com/psmq85tq

## The two tracks

Both ask you to build a factory, not a single task. You are graded on the machine, not on one output.

### Track 1: Coding Task Factory
- Input: a supplied GitHub repo at a pinned version.
- Output: a reusable pipeline that produces feature-development task packages.
- Each package has: requirements (instruction), a reference implementation, feature tests (fail before, pass after), regression tests (pass before and after), tagged to a starting repo version.
- Must follow the Harbor task interface.

### Track 2: Visual Task Factory
- A pipeline that generates synthetic images, questions about them, and verifiable reference answers.
- Answers must be computed independently of the evaluated model (from the data that drew the image), never from asking a model.
- Then evaluate frontier multimodal models on the generated tasks.
- The organisers' own example is a bar-chart pipeline, which is why charts are a weak choice.

## Judging weights

| Criterion | Weight |
| --- | --- |
| Implementation | 25% |
| Validity | 25% |
| Variation | 20% |
| Originality | 15% |
| Impact | 15% |

The Luma page says judges care about engineering judgment and evidence the approach works beyond a single example, and that a focused, reliable prototype beats a polished product.

## Harbor task format (Track 1)

Layout of one task directory:

```
instruction.md          the requirement the agent sees
task.toml               metadata and settings
environment/Dockerfile  the sandbox
solution/solve.sh       the reference (oracle) solution
tests/test.sh           runs tests, writes a reward to /logs/verifier/reward.txt
```

Checks that matter: the oracle agent should score 1.0 and a no-op agent should score 0.0.

Harbor: https://www.harborframework.com/ , https://github.com/harbor-framework/harbor , https://docs.harborframework.com/tasks/overview

## Plain-language version

Track 1 writes coding quizzes from a codebase, with an answer key and an auto-grader. Track 2 draws pictures with known facts, asks questions about them, and records where AI misreads them.

## One thing to verify

One competitor's README says the organisers' Track 1 kit also lists `colinhacks/zod` and `open-source-parsers/jsoncpp` next to `pallets/click`. That is one team's claim. Check your dashboard resources.
