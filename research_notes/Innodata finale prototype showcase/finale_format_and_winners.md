# Finale format and winners: Innodata AI Hackathon 2026 (NYC + India/Hack2Skill) and patterns from comparable AI-eval hackathons

Research date: 8 Dec 2026. About 17 tool calls. hack2skill.com event pages render client-side, so WebFetch got back only the page title ("Hack2skill") for both /event/innodata and /event/build2036. Details of the India edition therefore come from aggregator listings (HireToday, search snippets), so check them against the Hack2Skill dashboard and the organisers' emails.

## Q1. Who won the Innodata NYC hackathon (14 Nov 2026, St. John's Manhattan) and what did they demo?

### Takeaway
I found no public list of winners and no recap. The official pages give only the format: one day, teams assigned in advance, a 9–5 day that includes "demos and judging", prizes of $5k, $2.5k and $1.25k, and the explicit line "a focused, reliable prototype wins over a polished product".

### Cited Findings
- Event: Saturday 14 Nov 2026, 9:00 AM–5:00 PM, St. John's University Manhattan Campus. Optional welcome party Fri 13 Nov, 6–8 PM. Prizes: 1st $5,000, 2nd $2,500, 3rd $1,250 ($8,750 total). — [Innodata event page](https://innodata.com/events/innodata-hackathon-2026/)
- Same two tracks as India. Track 1 "Coding Task Factory" is a reusable pipeline that generates feature-development tasks with requirements, reference implementations and tests. Track 2 "Visual Task Factory" generates synthetic images, questions and verifiable answers, then evaluates frontier multimodal models. — [Innodata event page](https://innodata.com/events/innodata-hackathon-2026/)
- Target participants are software engineers, AI/ML builders and technical students with "strong programming fundamentals", picked for hands-on problem-solving rather than expertise in AI evaluation. — [Innodata event page](https://innodata.com/events/innodata-hackathon-2026/)
- Luma schedule: team assignments Thu 12 Nov, check-in Sat 8:30 AM, then "Hackathon, demos, and judging" 9 AM–5 PM. Teams "design, build, test, and demo a working prototype"; "a focused, reliable prototype wins over a polished product." No judges are named and no demo length is given. — [Luma event](https://luma.com/psmq85tq). The fetch summariser also said the event "is from November 2024". That contradicts the official Nov 2026 date and looks like a summariser error.
- Listings for the NYC event (no results posted): [GarysGuide](https://www.garysguide.com/events/tnzejgp/Innodata-Hackathon-Build-At-Frontier-Of-AI), [aisocratic](https://aisocratic.org/events/4438d7f6-c300-4247-9972-e1a58e8c7ea1), [superpowerdaily](https://superpowerdaily.com/events/innodata-hackathon-2026-60813106-1645-4e0b-8d68-a289810affca).
- Competitor repos for the same Track 2 are public. Most look like India-edition entries; none claims to be a winner or finalist:
  - "Blindspot" (Team PANGnovates): enterprise diagrams (flowcharts, transit maps, floor plans), 480 tasks as 240 "counterfactual twin" pairs, 9 validation gates (two independent solvers via networkx and hand-written BFS/DFS, render audits, pixel re-derivation, uniqueness and determinism checks). Models: gemma3:4b and gemma4:e4b locally, Gemini 3.5 / 3.1 Flash-Lite in the cloud. Baselines: oracle, random and a text-only blind control. Headline: gemma3:4b scores 32.3% plain but 8.8% on twin accuracy, and 61% of its twin answers are identical despite different ground truth. Demo is `blindspot all --quick`, about 18 s end to end, which produces an interactive HTML report; Docker is available. — [GitHub MrNK2107/blindspot](https://github.com/MrNK2107/blindspot)
  - Others found by search: visual-task-factory (nandhinibikkina), pipeforge, packcheck, Visual-Task-Factory (divyasaminathan02), innodata-hackathon (0xPolybit). — [search results; e.g. github.com/nandhinibikkina/visual-task-factory](https://github.com/nandhinibikkina/visual-task-factory)

### Inferences
- The NYC format (one day, demos and judging on the same day) points to short, live, table-side or stage demos of a working prototype. The organisers' "focused, reliable prototype" line comes from this event's copy, and the India judging rubric appears to share it.
- Blindspot is the closest public analogue to Third Angle: solver-proved answers, twin and counterfactual pairs, baselines, a one-command quick run and an HTML report. Expect judges to have seen several "two solvers + gates + Docker" entries. Third Angle should lead with what sets it apart: frontier models evaluated with tool use blocked, byte-for-byte rebuild of 420 items, 15/15 injected faults caught, the failure modes taken from 2026 research, and the coaching experiment.

### Gaps
- Names of NYC winners, their projects and their demo style: no Innodata newsroom post, LinkedIn post, St. John's news item or Luma recap turned up (three searches plus the Luma page). The user may find a recap on LinkedIn while logged in, e.g. posts by Innodata staff such as [Joshua Taylor, PhD (Innodata)](https://www.linkedin.com/in/joshuascotttaylor), who came up in search but whose content I could not read.
- Judge names and roles, demo length and Q&A length for NYC.

## Q2. Hack2Skill prototype evaluation and finale for the Innodata India edition (finale 20 Dec 2026, New Delhi)

### Takeaway
Publicly confirmed so far: a virtual build phase, then shortlisted finalists present in person at a "Grand Finale / Demo Day" in New Delhi (venue TBA). The event ends 20 Dec 2026, the prize pool is ₹10 lakh (₹5L / ₹3L / ₹2L), and shortlisted teams receive AI model credits, expert mentorship, finalist spotlights, digital certificates and a route into Innodata's talent community. I found no public source for pitch length, Q&A length or the make-up of the jury.

### Cited Findings
- Two phases: a virtual build phase, then an in-person Grand Finale in New Delhi for selected finalists ("Demo Day in New Delhi", venue TBA). — [HireToday listing](https://www.hiretoday.in/competitiondetails/40000278)
- Dates: registration opened 10 Nov 2026 and closes 6 Dec 2026; the competition runs 10 Nov to 20 Dec 2026. — [HireToday listing](https://www.hiretoday.in/competitiondetails/40000278). (A 6 Dec registration close sits oddly with teams already being shortlisted. The listing may be stale or may describe a different stage. Treat it with caution.)
- Prizes: ₹1,000,000 total, 1st ₹500,000, 2nd ₹300,000, 3rd ₹200,000. — [HireToday listing](https://www.hiretoday.in/competitiondetails/40000278)
- Rubric, quoted: "Implementation and repeatability: 25%", "Validity and validation evidence: 25%", "Meaningful variation: 20%", "Original approach and engineering judgement: 15%", "Practical impact and communication: 15%". — [HireToday listing](https://www.hiretoday.in/competitiondetails/40000278)
- Perks for shortlisted teams: AI model credits, expert mentorship and sessions, finalist spotlights and digital certificates, and the chance to join the Innodata talent community. — [HireToday listing](https://www.hiretoday.in/competitiondetails/40000278)
- A search snippet describes it as "a nationwide AI engineering challenge hosted by Innodata and powered by Hack2skill", with finalists pitching at Demo Day in New Delhi. — [search result pointing to hack2skill.com/event/innodata](https://hack2skill.com/event/innodata) (the page itself would not render through fetch).
- The official hack2skill.com/event/innodata page is a JavaScript app and could not be read. — [hack2skill.com/event/innodata](https://hack2skill.com/event/innodata)

### Inferences
- The rubric weights the first three criteria at 70% (implementation and repeatability, validity, variation) and impact and communication at only 15%. The finale pitch should therefore spend most of its time on evidence (rebuild proofs, gate results, injected-fault catch rate, results across 10 families and 3 vendors) rather than market storytelling. This differs from typical Hack2Skill or Google finales (Q3), where market readiness carries more weight.
- "Repeatability" plus "judges run submissions in Docker" suggests jurors or technical evaluators may ask for a live rebuild or a fresh generation from a new seed. A fast, offline-capable command such as `docker run ... --quick` with a new seed is the safest live demo.
- Innodata sells AI test-and-evaluation data services ([Innodata eval platform page](https://innodata.com/generative-ai/test-and-evaluation-platform/)). A jury that includes Innodata engineers or delivery leads will probably probe whether the factory could become a client-ready data product: throughput, cost per item, how a new family gets added, and leakage or contamination risk.

### Gaps
- Pitch duration, Q&A duration, live demo versus slides, jury names and roles, and whether there are multiple rounds (e.g. a jury round then a top-N stage round). These are probably in Hack2Skill dashboard emails, not public pages. Ask the Hack2Skill SPOC.
- Venue, the exact finale schedule, and whether the build or credits phase between shortlist and finale expects a new submission.

## Q3. How Hack2Skill finales typically run (general, mostly 2025 and Google GenAI Exchange)

### Takeaway
Hack2Skill corporate finales usually bring roughly the top 100 teams in person to a large jury (about 30 people from the sponsor, industry, VC and government). Each team gives a short demo or pitch slot of about 5–7 minutes per search snippets, followed by jury Q&A covering live demonstration, technical deep-dives and deployment challenges. Online submissions normally include a prototype link, a demo video of 3 minutes or less, a deck and the GitHub repo.

### Cited Findings
- [2025, general] Gen AI Exchange Hackathon 2025 (Google Cloud, powered by Hack2Skill): top 100 teams from 4,457 prototypes went to an in-person Grand Finale on 29 Nov 2025 at The Leela Palace, Bengaluru, with a jury of about 30 industry experts from Google Cloud, NASSCOM, JK Cement, EaseMyTrip, LVX and others. — [Hack2Skill blog](https://blog.hack2skill.com/gen-ai-exchange-hackathon-finale)
- [2025, general] The same finale had a 31-member jury drawn from tech companies, VCs, government bodies and industry associations. Evaluation combined "live demonstrations", "technical deep-dives" and "in-depth questioning regarding deployment challenges", scored on technical innovation, feasibility, clarity of impact and potential to scale. The emphasis was on "production readiness over novelty". An Intel Director of Engineering on the jury said: "Several solutions showed clear consideration for scalability, business viability, and real-world deployment, which isn't always common in hackathon settings." — [YourStory, Dec 2025](https://yourstory.com/2025/12/27-lakh-developers-4400-prototypes-what-the-second-edition-of-google-clouds-gen-ai-exchange-hackathon-delivered)
- [general, from a search-engine summary of Hack2Skill event pages, not verified by fetch] Finalists get a short presentation or demo slot followed by jury questions: 5–7 minutes to demo in some events, a 6-minute final pitch in others. Typical online submission: a working prototype link, a demo video of up to 3 minutes, a deck and the GitHub repo. — [Hack2Skill event pages, e.g. AMD Slingshot](https://hack2skill.com/event/amdslingshot), [Build 2036](https://hack2skill.com/event/build2036), [PromptWars Delhi NCR](https://hack2skill.com/event/promptwarsdelhincr)
- [Dec 2026] BUILD 2036 (Hack2Skill): finalist teams pitch live before the grand jury at Brilliant Convention Centre, Indore, on 14 Dec 2026. — [Hack2Skill Build 2036 (search snippet)](https://hack2skill.com/event/build2036)
- [2025] Winning GenAI Exchange teams built agentic, sector-specific systems, e.g. cement-plant optimisation and AI investment analysis ("PitchLense"). — [Outlook Business](https://www.outlookbusiness.com/deeptech/artificial-intelligence/google-cloud-gen-ai-hackathon-2025-winners-use-cases-and-what-270000-developers-built); [YourStory top 10](https://yourstory.com/2025/12/google-cloud-gen-ai-exchange-hackathon-the-10-innovations-that-stood-out-this-year)

### Inferences
- Plan for about 5–7 minutes of presenting plus Q&A, and have 3-minute and 10-minute versions ready. Make sure the demo works offline: venue wifi at large Indian finales is a known risk. Keep the recorded demo video as a fallback.
- Hack2Skill juries are mixed, so the pitch needs a 30-second plain-language opening ("engineering drawings run factories; frontier models misread them; we generate unlimited proven-correct tests") before the technical evidence.
- "Deployment challenges" questions will likely become "how would Innodata use this for a client?": cost per item, generation speed, adding a family, keeping test items held out from model training.

### Gaps
- No first-hand finalist blog giving exact Hack2Skill pitch timings or a list of jury questions surfaced in this pass. The 5–7 minute figure comes from search summaries of event pages that I could not render.

## Q4. How winners of AI-eval, benchmark and synthetic-data hackathons present (patterns)

### Takeaway
Across eval-hackathon results and judge write-ups, winners show a working end-to-end run live, open by saying plainly what the thing does, keep the scope narrow, show a surprising quantified finding (e.g. inverse scaling, or failure that persists despite confidence), and name their limitations honestly. Benchmark-style entries add baselines and controls (oracle, random, text-only) and a one-command reproducible run that produces a report.

### Cited Findings
- [Dec 2022, Apart Research AI Testing Hackathon] Winners included a CCS latent-knowledge benchmark on ambiguous ETHICS data, token-loss trajectory tools, an inverse-scaling exploration (letter counting, premise chaining, equation solving on GPT-3 that found two inverse-scaling cases and one U-shaped curve), and a transformer Trojan benchmark with detection methods. 34 participants, 11 projects, $2,200 in prizes. — [LessWrong: Results from the AI testing hackathon](https://www.lesswrong.com/posts/kHt9e6hzTnxfm3Em3/results-from-the-ai-testing-hackathon)
- [Apart Research, general] Judges included Simon Lermen, Nina Rimsky, Konrad Seifert, Andrey Anurin and Apart leadership. Their comments praised novel measurement approaches (e.g. "An interesting approach to measuring adversarial data impacts!"). — [EA Forum post](https://forum.effectivealtruism.org/posts/5h8bNTFHkrNNzrrJf); [AI x Democracy sprint results](https://www.lesswrong.com/posts/Wtr5XmcspNxvWzjHd/results-from-the-ai-x-democracy-research-sprint)
- [Jul 2026, judge write-up by Magomed Kurbaitaev, founder who judged 3 hackathons] "A working demo, live, on the judge's screen ... beats a more ambitious project shown as slides almost every time." Open with what the product does, not market context. Narrow scope signals "judgment under constraint". Common judge questions: "Who specifically uses this?", "What did you build this weekend?", "What breaks first at scale?" Naming weaknesses increases credibility. Mistakes to avoid: over-polished UI, demo time spent on stack choices, long decks, and blurring what you built with what you reused. Record a 60-second screen-capture backup in case wifi fails. — [DEV: What judges actually score](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- [Nov–Dec 2026, Innodata Track 2 peer] Blindspot presents through a one-command quick run (about 18 s) that generates, validates and evaluates against oracle and random baselines and writes an interactive HTML report. Its headline finding is a twin-accuracy collapse (32.3% falls to 8.8%), backed by an error taxonomy ("missed_edit" accounts for 28–34% of errors). — [GitHub MrNK2107/blindspot](https://github.com/MrNK2107/blindspot)

### Inferences
Recommended demo structure for Third Angle, inferred from the patterns above and mapped to the rubric:
1. A 30-second plain opening plus one striking image: a bolt-circle drawing next to "GPT-6 Luna right 3/40, Gemini 1/40, at 80%+ confidence".
2. A live run: `docker run` on a new seed generates items, solver-certifies them, runs the gates and shows the 15/15 injected-fault catch. This covers Implementation and Validity, 50% of the rubric. Have the recorded run from the YouTube video (1:46 onward) ready as a backup.
3. Variation: a grid of the 10 families with difficulty dials, plus an accuracy curve from near perfect down to chance.
4. A failure gallery: 3–4 specific model errors, each next to its proof (CP-SAT or occlusion-cycle). This is a common pattern for eval entries.
5. Honesty slide: the agent-CLI tool-use catch, the coaching experiment that mostly failed (a third of wrong coached answers copied an example's number), and known limitations. This plays to the "engineering judgement" criterion.
6. "Try it yourself": the live site's bring-your-own-key tab and the human quiz, where jurors can test a model or themselves during Q&A.
7. Prepared answers on cost and throughput per item, how to add a family, contamination and held-out policy, and what breaks first at scale.

### Gaps
- I found no published METR, Scale or Hugging Face benchmark-challenge winner write-ups that describe presentation format (searches returned Apart results only). Kaggle benchmark presentation patterns were not covered within the tool budget.
