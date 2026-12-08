# Innodata (NASDAQ: INOD): what it likely expects from hackathon prototypes, and how it would present and use them

Research date: 8 Dec 2026. Sources are 2025-2026 unless flagged. "Inference" is my reasoning, not something Innodata said.

## 1. What Innodata sells today, and to whom

### Takeaway
Innodata is now mainly a data-engineering and evaluation vendor to frontier model builders ("Big Tech"/hyperscalers). It covers pre-training, post-training (SFT, reasoning, RL environments or "gyms"), evaluation and benchmarking, safety, and a growing physical-AI/robotics line, plus enterprise and federal work. Revenue is heavily concentrated in a few hyperscaler customers.

### Cited Findings
- FY2025 revenue was $251.7M (+48% YoY); Q4 2025 was $72.4M — [Zacks/SA summaries via search](https://www.zacks.com/stock/news/2877694/innodata-delivers-48-growth-in-2025-can-2026-surpass-it); [Q4 2025 call transcript](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript)
- One large customer was about 58% of 2025 revenue (per a search summary of the 10-K; I did not open the filing to check) — [search result referencing 10-K / Q4 2025 materials](https://s205.q4cdn.com/149545517/files/doc_financials/2025/q4/79a71c92-0cb8-4afa-abed-73ce884cc0ab.pdf)
- For 2026, Abuhoff expected other-customer growth "from a mix of the MAG-seven, domestic AI innovation labs, sovereign AI initiatives, and leading enterprises". Initial 2026 guidance was "approximately 35% or more" — [Q4 2025 transcript](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript)
- Q2 2026: revenue $92.1M (+58% YoY), adj. EBITDA $25.4M — [Q2 2026 results, search summary](https://www.accessnewswire.com/newsroom/en/computers-technology-and-internet/innodata-reports-record-second-quarter-2026-results-1193623)
- Q3 2026: revenue $95.6M (+53% YoY, 15% above consensus), adj. EBITDA $17.7M, net income $10.3M. FY2026 growth guidance raised to "~42% or more". Cash was $164.0M. 13 consecutive quarters of YoY growth — [Q3 2026 8-K press release](https://www.sec.gov/Archives/edgar/data/0000903651/000110465926123324/tm2628333d1_ex99-1.htm)
- Customer shifts in Q3 2026: "The customer we referred to last quarter as our second-largest customer became our largest customer in Q3". In mid-October, the "traditionally largest customer decided to end one of its programs" (about $12M Q4 impact). A third hyperscaler is forecast at "$20 million or more in revenue in 2027", up from $3.1M TTM — [Q3 2026 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/); [8-K](https://www.sec.gov/Archives/edgar/data/0000903651/000110465926123324/tm2628333d1_ex99-1.htm)
- Leadership: Rahul Singhal (previously President and CRO) became CEO on 30 Sep 2026, and Jack Abuhoff became Executive Chairman. Q3 2026 was Singhal's first call as CEO. The CFO is Jayant Chauhan — [Q2 2026 summary](https://www.accessnewswire.com/newsroom/en/computers-technology-and-internet/innodata-reports-record-second-quarter-2026-results-1193623); [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/)
- Singhal on Q3 2026: Innodata is "positioned at the center of the most important transition in AI – the move to agents, reinforcement learning and embodied intelligence" — [8-K](https://www.sec.gov/Archives/edgar/data/0000903651/000110465926123324/tm2628333d1_ex99-1.htm)
- Singhal on pre-training through agentic work: "We are one of the few companies in the world doing this work end-to-end" — [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/)
- Product lines named in 2026:
  - Generative AI Test & Evaluation Platform, built with NVIDIA technology: adversarial testing, vulnerability detection, benchmarking, safety/skills/domain dimensions. Beta in late 2024, full release planned for Q2 2025 (older, 2024-25) — [Innodata page](https://innodata.com/generative-ai/generative-ai-test-evaluation-platform-2025/); [Nasdaq PR](https://www.nasdaq.com/press-release/innodata-unveils-generative-ai-test-and-evaluation-platform-built-nvidia-technology)
  - Agentic evaluation: "Data scientists can use our platform during development to visualize and annotate agent trace data, to build LLM-as-a-judge evaluators" (Abuhoff, Feb 2026) — [Q4 2025 transcript](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript); [Agentic AI Evaluation page](https://innodata.com/generative-ai/test-and-evaluation-platform/)
  - Off-the-shelf datasets catalog — [innodata.com](https://innodata.com/off-the-shelf-datasets)
  - AI Cyber Training Suite (Aug 2026): 12 datasets plus evaluation systems for secure coding and vulnerability repair (details in section 4) — [press release](https://www.financialcontent.com/article/accwirecq-2026-8-4-innodata-releases-the-first-stage-of-its-ai-cyber-training-suite-to-enable-ai-coding-agents-to-write-and-repair-secure-code)
  - Public benchmarks: ICAB (cultural alignment, multimodal and multilingual), LCCI (long context and complex interaction, includes multimodal inputs and "modality neglect"), and CBRNE AI Safety (private) — [innodata.com/benchmarks](https://innodata.com/benchmarks/)
  - Trust and safety: "temptation gyms", meaning environments "deliberately designed with opportunities to cut corners" to test agent integrity. A CBRNE safety program is worth about $6M potential and agentic safety testing about $2.5M potential — [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/)
  - Physical AI: a motion-capture lab launched Sept 2026 for humanoid and world-model training, and "620,000 robot executable labeling jobs" delivered in 2026. One pilot could be about $7M in 2027. Earlier wins covered egocentric robotics datasets and a drone/small-object detector "exceeds prior state-of-the-art benchmarks by 6.45%" — [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/); [8-K](https://www.sec.gov/Archives/edgar/data/0000903651/000110465926123324/tm2628333d1_ex99-1.htm); [Q4 2025 transcript](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript)
  - Enterprise: about $5M run-rate in agentic implementation for one large customer, partnerships with Anthropic, Databricks, Snowflake and Google Cloud, and a $1.2M legal-AI fine-tuning contract — [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/)
  - Federal practice: launched about a year ago. A verbal $5M/yr five-year win through prime partners, and an AI development environment for the "Department of War" in phase one — [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/)
- Q2 2026: training-data generation for reasoning expanded "across five frontier labs and five domains". Research and innovation are "increasingly becoming a growth engine" across pre-training, post-training, evaluation and benchmarking (Singhal) — [Q2 2026 summaries](https://www.accessnewswire.com/newsroom/en/computers-technology-and-internet/innodata-reports-record-second-quarter-2026-results-1193623)
- Adjusted gross margin is about 40% (target). "In any quarter, our gross margin is driven by program mix" (Chauhan) — [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/)

### Inferences
- The business has two big exposures: (a) dependence on a few hyperscalers, where one program cancellation cost about $12M in a quarter, and (b) labor-heavy delivery with gross margin around 40%. A prototype that cuts cost per task or widens the customer/domain base speaks to both.
- Multimodal and "physical AI/embodied" work is the newest growth story leadership talks up. Engineering drawings (spatial and geometric reasoning on technical imagery) sit next to that story. A vision-reasoning factory for technical and industrial imagery could be framed as a step toward embodied and industrial AI evaluation.

### Gaps
- I did not verify the current status of the legacy units (Synodex, Agility, Innodata Federal as a separate brand) in 2025-26 sources. Older knowledge says Agility is a PR/media-intelligence platform and Synodex is medical-data extraction, but I found no 2026 source this round, so leave both unconfirmed.
- I found no public Innodata GitHub or Hugging Face benchmark repos. The benchmarks page links none.
- I did not open the exact 10-K customer-concentration figure. The 58% figure came from a search summary.

## 2. Recent statements on synthetic data, coding/RL environments, multimodal, evaluation, "factories"

### Takeaway
Leadership keeps describing a loop: measure the gap with evaluation, generate targeted data, prove the gain, then scale. They also say automation and synthetic systems raise operating leverage. RL environments ("gyms"), agentic stress tests and verifiable coding and security tasks are named products. Multimodal comes up mostly through physical AI and benchmarks, not as a standalone line.

### Cited Findings
- Abuhoff (Feb 2026): "Automation, synthetic systems, and evaluation platforms all structurally increase our operating leverage." — [Q4 2025 transcript](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript)
- Abuhoff (Feb 2026), on an agent-data pipeline: "The pipeline generates realistic test scenarios, automates evaluation, rigorously measures constraint satisfaction, and produces reinforcement learning datasets." — [same](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript)
- Abuhoff (Feb 2026), on methodology: "We begin by identifying performance gaps using our evaluation frameworks... Only after we measure and demonstrate performance impact do we scale." — [same](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript)
- Abuhoff (Feb 2026): "agents must be continuously trained and rigorously stress-tested with datasets that are realistic, diverse, and complex." — [same](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript)
- Singhal (Nov 2026) described RL sandboxes for personal agents and enterprise knowledge-work agents. "Capital is pouring into physical AI faster than into any category since the LLM boom began" ($47.4B across 521 deals in H1 2026) — [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/)
- The Feb 2026 call extract contained no direct multimodal quotes. Multimodal shows up in the benchmarks (ICAB, LCCI "modality neglect") and in physical-AI work — [Q4 2025 transcript](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript); [benchmarks](https://innodata.com/benchmarks/)
- SG&A investment went into "engineers, data scientists, and customer-facing account leadership" (Abuhoff, Feb 2026) — [Q4 2025 transcript](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript)

### Inferences
- Our "teach" experiment (does generated data fix the failures?) maps onto Abuhoff's stated loop of identify the gap, generate data, demonstrate the impact, then scale. That is likely the strongest single framing for Impact.
- "Factory" fits the "operating leverage from automation and synthetic systems" message. Judges will probably want to know how much human expert time each verified task saves.

### Gaps
- I found no explicit Innodata statement using the phrase "data factory" or "task factory" outside the hackathon materials.
- I did not find statements on synthetic image generation specifically.

## 3. What Innodata said about the hackathon itself

### Takeaway
Public material is thin. The goal is framed as engineers building "evidence-backed" working prototypes on problems Innodata faces in its own work (data, benchmarks, evaluation). Judges value "a focused, reliable prototype" that "works beyond single examples". I found no public statement on productizing or licensing prototypes, on IP, or on recruiting.

### Cited Findings
- Participants "design, build, test, and demo an evidence-backed solution" to one of two challenges. Track 2's aim is to determine "which visual capabilities matter in real-world applications" and to create reliable tests — a "pipeline generating synthetic images, questions, and verifiable answers to evaluate frontier multimodal models" — [Innodata event page](https://innodata.com/events/innodata-hackathon-2026/)
- Track 1 tasks must be "clear, solvable, and reliably testable" — [Innodata event page](https://innodata.com/events/innodata-hackathon-2026/)
- Luma: "A focused, reliable prototype wins over a polished product". Judges look for demonstrations that work beyond single examples, and the event emphasizes "strong engineering judgment, creative problem-solving, and evidence-based validation" — [Luma](https://luma.com/psmq85tq)
- Why Innodata runs it: Innodata tackles frontier problems "including creating and evaluating advanced systems, building data, benchmarks, and engineering workflows" — [Luma](https://luma.com/psmq85tq)
- NYC hosts listed on Luma: Rishab Mohan, Kolton Bittner, Abby Tse — [Luma](https://luma.com/psmq85tq)
- Target participants are "curious, hands-on builders". "Specialized AI evaluation experience isn't required" — [Innodata event page](https://innodata.com/events/innodata-hackathon-2026/)
- The event page gives no information on productizing prototypes or on post-hackathon recruitment — [Innodata event page](https://innodata.com/events/innodata-hackathon-2026/)
- India edition (from the team's own brief compiled from Hack2Skill): finalists pitch in New Delhi on 20 Dec, prizes of ₹5L/₹3L/₹2L, and organizers provide model API access, AI credits and challenge repos — [local brief, sourced from hack2skill.com/event/innodata](https://hack2skill.com/event/innodata). The live Hack2Skill page returned no content to my fetcher.
- Many public competitor repos exist. Visual-track examples include "Legend Blindness" (charts) and a four-failure-mode VLM factory — [GitHub search](https://github.com/micneeraj/innodata-visual); [GitHub](https://github.com/Yashas-su/Visual-Task-Factory-Innodata-AI)
- Innodata is advertising for a "Visual Design Evaluator – AI/LLM Training Data Quality" role in Pune (job aggregator listing), a sign of India-based visual-evaluation delivery — [expertini listing](https://expertini.work/result/work-visual-design-evaluator-aillm-training-data-quality-pune-innodata-1831-20505590-india/)

### Inferences
- The two tracks closely mirror live revenue lines: coding/agentic RL tasks (Harbor packages look like RL-environment tasks for coding agents) and multimodal evaluation (benchmarks, physical AI). The hackathon looks partly like crowdsourcing pipeline designs that Innodata's delivery teams could adopt, and partly like a recruiting funnel for engineers. Neither is publicly confirmed.
- Given "beyond a single example", the demo should show breadth (many families and difficulty levels), validity controls (solver certification, no-image and wrong-image controls), and results at scale (n=200 per model), not one cherry-picked image.

### Gaps
- I could not identify the Innodata speaker who asked for Track 2 entries, or find their statements. LinkedIn and X posts were not reachable through search.
- I found no participant-guide text on IP ownership, productization or hiring.
- I did not find the finale judges' names or format.

## 4. How Innodata presents its own products (language, metrics, format)

### Takeaway
Innodata's style has four parts: (1) a concrete before-and-after improvement number from fine-tuning on its data, (2) verification described mechanically ("the original attack can no longer succeed"), (3) "expert" human involvement, and (4) failure-mode diagnostics rather than leaderboards.

### Cited Findings
- AI Cyber Training Suite (4 Aug 2026): 12 datasets plus evaluation systems built from "thousands of real security flaws" over ten years across many languages and platforms. Each flaw was "rebuilt, with a targeted attack, inside a sealed offline copy of the vulnerable software". The evaluation "measures an AI's ability to patch a vulnerability by verifying that the original attack can no longer succeed against the fixed code, while confirming at the same time that the software still works as intended." — [press release](https://www.financialcontent.com/article/accwirecq-2026-8-4-innodata-releases-the-first-stage-of-its-ai-cyber-training-suite-to-enable-ai-coding-agents-to-write-and-repair-secure-code)
- Headline metric: after "a single round of fine-tuning on a portion of the suite's data", unguided patch rate went from 18.4% to 41.2% ("more than doubled"). Open-weight models fixed at most 23% of verified flaws even when shown the exact locations — [press release](https://www.financialcontent.com/article/accwirecq-2026-8-4-innodata-releases-the-first-stage-of-its-ai-cyber-training-suite-to-enable-ai-coding-agents-to-write-and-repair-secure-code); [Q2 2026 summary](https://www.accessnewswire.com/newsroom/en/computers-technology-and-internet/innodata-reports-record-second-quarter-2026-results-1193623)
- The suite is sold to "model builders and enterprises as datasets and evaluation systems". It is labelled "first stage", so more stages are implied — [press release](https://www.financialcontent.com/article/accwirecq-2026-8-4-innodata-releases-the-first-stage-of-its-ai-cyber-training-suite-to-enable-ai-coding-agents-to-write-and-repair-secure-code)
- People quoted: Yonatan Brander (Cybersecurity Data Engineering Lead) and Jack Abuhoff — [press release](https://www.financialcontent.com/article/accwirecq-2026-8-4-innodata-releases-the-first-stage-of-its-ai-cyber-training-suite-to-enable-ai-coding-agents-to-write-and-repair-secure-code)
- Benchmarks page language: "realistic test design," "structured, case-specific rubrics," "actionable diagnostics", failure-mode analysis plus improvement recommendations, and "domain, language, and cultural specialists". LCCI names failure modes such as "grounding drift, instruction loss, modality neglect, and structural failures" — [innodata.com/benchmarks](https://innodata.com/benchmarks/)
- T&E platform language: "out-of-the-box and custom-tailored evaluation datasets", benchmarking against major models, and Safety / Skills / Domains taxonomy (2024-25, older) — [platform page](https://innodata.com/generative-ai/generative-ai-test-evaluation-platform-2025/)
- Earnings-call vocabulary (2026): "gyms" (RL environments, "temptation gyms"), "expert-led model fine-tuning", "robot executable labeling jobs", "end-to-end" from pre-training to agentic, and "research-led engine" — [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/)

### Inferences
- Present Third Angle the way Innodata presents the Cyber Suite:
  - Lead with the "teach" before-and-after number, even if small, and be honest about what it does and doesn't show.
  - Describe verification mechanically: an independent solver certifies each answer, and the controls show the image is needed.
  - Present failures as a named taxonomy with diagnostics, not a leaderboard.
- Words to reuse: "verifiable", "sealed/deterministic", "failure modes", "actionable diagnostics", "realistic", "diverse", "complex", "stage 1", "datasets and evaluation systems".

### Gaps
- I found no public screenshots or demo video of the T&E platform UI in this pass.

## 5. Inferred: what would make a prototype most useful to Innodata

### Takeaway (inference, not stated by Innodata)
The prototype most useful to Innodata would work as both a sellable "dataset + evaluation system" product, like the Cyber Suite, and as a delivery-pipeline component that cuts expert labor per verified item. It would also extend into domains that customers (hyperscalers, physical-AI labs, enterprise, federal) are buying.

### Cited Findings (anchors for the inferences below)
- Innodata says it sells packaged "datasets and evaluation systems" — [Cyber Suite PR](https://www.financialcontent.com/article/accwirecq-2026-8-4-innodata-releases-the-first-stage-of-its-ai-cyber-training-suite-to-enable-ai-coding-agents-to-write-and-repair-secure-code)
- Innodata says automation and synthetic systems raise operating leverage, and its stated process is gap → data → demonstrated impact → scale — [Q4 2025 transcript](https://fool.com/earnings/call-transcripts/2026/02/27/innodata-inod-q4-2025-earnings-call-transcript)
- Gross margin around 40% depends on program mix — [Q3 transcript](https://www.fool.com/earnings/call-transcripts/2026/11/06/innodata-inod-q3-2026-earnings-call-transcript/)
- Growth vectors: physical AI, agents and RL, federal, enterprise — [8-K](https://www.sec.gov/Archives/edgar/data/0000903651/000110465926123324/tm2628333d1_ex99-1.htm)

### Inferences
- Demo elements that map to Innodata's needs:
  1. **Unit economics:** cost per verified task (API dollars and seconds), throughput (tasks/hour), and the human-review rate needed. This speaks to operating leverage and margin.
  2. **Customer-facing eval report:** a per-model failure-mode report (Claude/Gemini/GPT) styled like Innodata's "actionable diagnostics". That shows a deliverable they could hand a lab.
  3. **Training-data proof:** the "teach" result framed as a "data fixes failures" experiment, mirroring the Cyber Suite's 18.4% → 41.2% story.
  4. **Validity guarantees:** solver-certified answers that never depend on a model, plus controls (no-image, wrong-image, contamination). This answers the "verifiable" requirement and the 25% Validity weight.
  5. **Extensibility:** show how a new drawing family or domain is added (a config or plugin) and the difficulty dial. The pitch is "stage 1" of a suite that grows toward industrial, physical-AI and federal (manufacturing, defense CAD) use cases.
  6. **Packaging:** output in standard formats (JSONL, HF-dataset-style, an eval harness) that drop into a lab's pipeline. Mention how expert reviewers fit in ("expert-in-the-loop" spot checks) to match Innodata's human-expert delivery model.
- Do not over-claim productization or IP outcomes. No public source says winning prototypes will be used commercially.

### Gaps
- I found no public statement on how hackathon outputs will be used.
- I found no public data on Innodata's cost-per-task or throughput benchmarks to compare against.
