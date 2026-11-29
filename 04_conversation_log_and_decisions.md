# Conversation log and decisions

Chat span: 23-24 Nov 2026. This file is a record of what you asked, what was done, what was decided and what is still unverified.

## About you (context for the next chat)

Johnston Purathoor Saji, B.Tech CS (AI & Data Science) student at IIIT Kottayam, part of the Feynix Solutions team. In this hackathon you are in a team of 4 (shown as "KKCA" in your screenshot). Tools used so far were chat, web search and document tools only. You have not asked for any code yet.

## Timeline of your requests

1. **Request 1 (two screenshots of the Hack2Skill pages).** "This is a new hackathon: Innodata AI Hackathon. Collect all info related to it and help me understand what they are expecting."
   - Done: collected the brief; see `01_hackathon_brief.md`.
2. **Request 2.** Research GitHub, the internet, Devpost and other sources for anyone who has done similar work for both problem statements, list what they do with reference links; brute-force find the hackathon Innodata ran in NYC; find repos matching the theme; produce a deep research doc on what others are doing and existing solutions.
   - Done: `02_prior_art_research.md` (doc: https://claude.ai/artifact/1B7DjZfW829xjP8D1Z1bgD).
3. **Request 3.** "I still didn't understand what the PS means. Explain it first. Then, based on our findings and the judging requirements, draft a winning idea for both tracks: innovative, surpasses all other candidate teams, better, and should win."
   - Done: plain-language explanation (in `01_hackathon_brief.md`) and a plan (`03_winning_plan.md`, doc: https://claude.ai/artifact/MAmBtcKQrav8rFGhLPCjJ7).
4. **Request 4 (this one).** Export the whole context, memory and details as md files to continue the chat locally.
   - Done: these five files.

## Key decisions and conclusions

| Topic | Conclusion | Confidence |
| --- | --- | --- |
| Edition | You are in the Hack2Skill India edition, due 6 Dec 2026 | Stated by you |
| Core strategy | Compete on measured difficulty plus proven fairness, not just validity | My inference from competitor evidence |
| Track 1 concept | Whetstone: fairness audit, difficulty-band calibration, hardening loop, contamination probe, coverage-guided variation | Draft, unbuilt |
| Track 2 concept | Breakpoint: mechanism diagrams, ID-pass visibility certificate, two independent solvers, no-image/wrong-image controls, dial sweep to find the breakpoint | Draft, unbuilt, domain unproven |
| Track choice if only one allowed | Leaning Track 2 (5 public competitors vs 8) | Weak judgement, not a finding |

## What is verified and what is not

- **Seen in public sources:** competitor repo descriptions, NYC participant posts, Innodata's blog findings, the MechBench paper's headline claim (gear systems among weakest areas, from search excerpts).
- **Not verified:** every competitor metric (self-reported, never run); whether models fail on gear and pulley diagrams today; whether Hack2Skill allows entries to both tracks; exact submission deliverables; whether the organiser kit includes zod and jsoncpp.
- **Not found:** the NYC 1st and 3rd place teams and their repos.

## Mistakes made and fixed

- The research doc first grouped IRIS with circuit entries. Fixed to say circuits are crowded in SchemAI-Bench and the NYC non-podium team, with IRIS and MirrorLab also doing engineering-style drawings.

## Suggested next steps (in order)

1. Check the Hack2Skill rules: one track or both, submission deliverables, available model credits.
2. Run the Track 2 Day-1 pilot (50 items per family at levels 1 and 5, two models) before committing to mechanisms.
3. Build the shared calibration harness (run solver k times, compute pass rate, filter to a band) because both tracks use it.
4. Pick the track or split the team of 4.
5. Re-run a GitHub search for new competitors before the final week; the field moves daily.

## Tool and doc links

- Research doc: https://claude.ai/artifact/1B7DjZfW829xjP8D1Z1bgD
- Plan doc: https://claude.ai/artifact/MAmBtcKQrav8rFGhLPCjJ7
