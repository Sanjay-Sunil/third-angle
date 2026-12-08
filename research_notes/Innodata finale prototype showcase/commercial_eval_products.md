# Commercial AI Evaluation / Benchmark / Synthetic-Eval-Data Products: How They Present and Package (for "Third Angle" product touch)

Researched 2026-12-08. About 20 searches and fetches. Vendor pages were read through search snippets and a few direct fetches. Some figures come from secondary aggregators (Sacra, Contrary, fourweekmba), and those are flagged where used. Coverage is uneven: the frontier-lab-facing vendors (Scale, Surge, Vals, Snorkel, Toloka, Turing, Patronus, Innodata) and the public leaderboards (Artificial Analysis, LMArena, Epoch, MMMU/MathVista) are well covered. The dev-tool eval platforms (Galileo, Arize Phoenix, LangSmith, Humanloop) and the labelling shops (Appen, Kili, Labelbox) are thin. See Gaps.

## Q1. How do vendors present eval products? (vendor-by-vendor)

### Takeaway
Two packaging archetypes dominate. (a) **Frontier-lab-facing data vendors** (Scale, Surge, Snorkel, Toloka, Turing, Vals) publish a *public leaderboard built on a private, expert-made test set* as a shop window. Behind it they sell three things: custom benchmarks, licensed held-out data, and training data / RL environments to fix the failures found. (b) **Developer eval platforms** (Braintrust, Confident AI/DeepEval, Patronus) sell *experiments + scorers + CI gates + dashboards*. Third Angle's procedurally generated, solver-certified tasks place it in archetype (a), and its CLI/Docker side borrows from (b).

### Cited Findings

**Scale AI (SEAL / Scale Labs leaderboards, Scale Evaluation)**
- SEAL leaderboards launched in May 2024. They rank LLMs on "curated private datasets that can't be gamed", with sets of about 1,000 examples, and a model is tested only once except in "exceptional cases" — [DeepLearning.AI The Batch](https://www.deeplearning.ai/the-batch/private-benchmarks-for-fairer-tests); [SiliconANGLE](https://siliconangle.com/2024/05/29/scale-ai-publishes-first-llm-leaderboards-ranking-performance-ai-models-specific-domains/) (2024 info)
- The leaderboard now lives at labs.scale.com/leaderboard (scale.com/leaderboard 308-redirects there). Current boards include a multimodal "Humanity's Sixth Sense" ("benchmark for intuitive visual reasoning across diverse image and video inputs"), AudioMultiChallenge, MCP Atlas, Humanity's Last Exam, SWE-Bench Pro, Remote Labor Index, MultiChallenge, Professional Reasoning Benchmark, Fortress and more — [Scale Labs leaderboard](https://labs.scale.com/leaderboard)
- UI patterns on that page: scores shown with ± confidence intervals (e.g. "24.30±7.20"), shared rank positions when CIs overlap, "NEW" tags on recently added models, category tabs inside a benchmark (e.g. Large/Small, Finance/Legal), and "View Full Ranking" drill-down links — [Scale Labs leaderboard](https://labs.scale.com/leaderboard)
- Marketing copy on that page: "carefully curated evaluation sets, combining private datasets to prevent overfitting"; "models can only be featured the FIRST TIME when an organization encounters the prompts"; "Humans design complex evaluations and define precise criteria" — [Scale Labs leaderboard](https://labs.scale.com/leaderboard)
- In Sept 2025 Bloomberg reported that Scale unveiled a new leaderboard system "to rival LMArena" — [Bloomberg](https://www.bloomberg.com/news/articles/2025-09-22/scale-unveils-new-ai-model-leaderboard-system-to-rival-lmarena) (headline only; paywalled)
- Scale Evaluation (enterprise) is pitched as bridging "the trust gap" by "systematically evaluating, improving and monitoring GenAI systems". Its "Targeted Evaluations" use custom eval sets on specific concerns, "enabling precise improvements through new training data". The flow is described as a "Trust Feedback Loop" of evaluation, improvement and monitoring, combining auto-evals with an expert human workforce — [Scale Evaluation for Enterprise](https://scale.com/evaluation/enterprise); [Scale blog: Frontier model evaluation](https://scale.com/blog/frontier-model-evaluation)
- Scale also has a public-sector evaluation page, which shows the same product being sold per segment — [Scale public sector](https://scale.com/evaluation/public-sector)

**Surge AI**
- Enterprise headline: "Frontier models are widely available. Your workflows, expertise, standards, and institutional knowledge are not." The offer comes in three verbs. **Evaluate** covers custom benchmarks on client workflows, pre-launch validation and production monitoring. **Improve** covers diagnosis of bottlenecks (prompts, retrieval, tools, routing) and prioritized interventions. **Train** covers SFT, RL, preference optimization and "custom RL environments". The speed claim is "Pilot results in a week". No pricing is shown (contact sales) — [Surge enterprise](https://surgehq.ai/enterprise)
- Surge ships named, branded off-the-shelf benchmarks, including **Chartography** (chart understanding, a close analogue to Third Angle), GDP.xlsx, Riemann-bench, and the DAYJOB series (accounting, law, tax, healthcare, finance) — [Surge enterprise](https://surgehq.ai/enterprise); [Surge blog/research](https://surgehq.ai/blog)
- According to an aggregator, Surge had eight public benchmarks by Aug 2026 and combined them into a composite "Tuesday Work Index". The same source says RL environments are Surge's biggest product — [Sacra](https://sacra.com/c/surge-ai) (secondary source)
- Surge publishes a blog post about being cited by a frontier lab: "Anthropic Fable 5 / Mythos 5 cites Surge benchmarks". Getting your benchmark into model cards is used as a credibility asset — [Surge blog](https://surgehq.ai/blog/anthropic-fable-5-mythos-5-cites-surge-benchmarks)
- Expert-written rubrics are marketed as both eval *and* RL reward signal. The claim is that "human-written rubrics as RL reward signals yields 13% performance gains", and that a 4B model trained on 1,000 ComplexConstraints rubrics reached parity with a 60x larger model — [Sacra](https://sacra.com/chat/h/5c021707-ee35-49f4-bc74-dcaf8eee074b) (secondary source)

**Vals.ai**
- Methodology rests on three tiers. A "completely open dataset, to provide transparency". A "larger, privately held dataset, which we license to companies for their own internal validation". A test set that "remains private at all times, and is the only dataset used for the proprietary benchmark results we publish" — [Vals methodology](https://www.vals.ai/methodology)
- Vals names four mechanisms: private test sets, a fixed harness, error bars and published methodology. It reports accuracy, latency and cost per model. Error bars are SEM over instances for single-run benchmarks and over runs for multi-run benchmarks — [Vals methodology](https://www.vals.ai/methodology); [Vals AI evaluation framework](https://www.vals.ai/content/ai-evaluation-framework)
- Vals says it provides statistical evidence that the licensed validation set correlates with the private test set. In other words, it sells the held-out data as a proxy you can trust — [Vals methodology search snippet](https://www.vals.ai/methodology)
- Benchmarks are built "with reference institutions in each field". Vals raised a $40M Series A led by a16z — [a16z](https://a16z.com/announcement/investing-in-vals/); [Vals about](https://vals.ai/about)

**Snorkel AI**
- Snorkel runs public leaderboards on expert-level, domain-specific agentic tasks, built with "Snorkel Expert Data-as-a-Service". Example: SnorkelUnderwrite is an "expert-verified frontier benchmark" covering 6 task types, 3–7 reasoning/tool steps and 10–20 turns. Snorkel publishes LLM-judge/human agreement (94.5% on 200 conversations) and releases the eval set on Hugging Face — [Snorkel Underwrite leaderboard](https://snorkel.ai/leaderboard/snorkel-underwrite/)
- Homepage taglines include "We build the data that pushes the frontier" and "Benchmarks for what frontier AI hasn't solved" — [Snorkel](https://snorkel.ai/?p=17964)

**Toloka / Turing**
- Toloka Arena is described as "a private benchmark of agentic tasks across seven business domains, run under identical conditions". Hidden test cases are never published and only scores are released. Users can "check how frontier models rank on reliability or submit your own". Toloka also sells off-the-shelf datasets (Enterprise Tool Use, Frontier STEM, Enterprise Workflows) and custom datasets ("Data your model hasn't seen") — [Toloka Arena blog](https://toloka.ai/blog/toloka-arena-independent-evaluation-of-agentic-intelligence/); [Toloka custom datasets](https://toloka.ai/custom-datasets/); [Toloka evaluation](https://toloka.ai/evaluation)
- Toloka markets a "flywheel" concept that ties evaluation to data production — [Toloka flywheel](https://toloka.ai/blog/toloka-flywheel/)
- Turing ("Benchmark Real-World Intelligence") sells frontier labs custom and off-the-shelf datasets, RL environments and experts. It publishes verifiable benchmarks including SWE-bench++ and **VLM-bench** (vision-language) — [Turing evaluate](https://turing.com/advance/evaluate); [Turing frontier AI](https://www.turing.com/frontier-ai)

**Patronus AI**
- Patronus is an API-first evaluation service with Python/TS SDKs and in-house judge models: Lynx (hallucination), Glider (reasoning) and Percival (agent debugging). It also has open benchmarks such as FinanceBench (10,231 Qs on 40 US public companies, built with 15 finance domain experts, each answer paired with evidence) — [Patronus docs](https://docs.patronus.ai/docs/benchmarking); [FinanceBench announcement](https://patronus.ai/announcements/patronus-ai-launches-financebench-the-industrys-first-benchmark-for-llm-performance-on-financial-questions)
- Patronus uses the benchmark as a launch PR vehicle: "Industry-first LLM Benchmark for Finance to Address Hallucinations" — [PR Newswire](https://prnewswire.com/news-releases/patronus-ai-launches-industry-first-llm-benchmark-for-finance-to-address-hallucinations-301990858.html)

**Innodata (hackathon host, relevant to judges)**
- Generative AI Test & Evaluation Platform (beta, built with NVIDIA NIM). Features are adversarial testing ("comprehensive risk vectors and edge-case scenarios"), Model Benchmarking with "pre-built, domain-specific prompt libraries" to pick a model, and "out-of-the-box and custom-tailored evaluation datasets". Results appear in a dashboard with "evaluation metrics, trend analysis, and actionable insights". Named early adopter: MasterClass — [Nasdaq press release](https://www.nasdaq.com/press-release/innodata-unveils-generative-ai-test-and-evaluation-platform-built-nvidia-technology); [Innodata](https://innodata.com/innodata-unveils-genai-test-evaluation-platform/); [Beta info sheet PDF](https://innodata.com/wp-content/uploads/2024/11/Innodatas-Generative-AI-Test-Evaluation-Platform-Beta-Info-Sheet.pdf)

**Developer eval platforms**
- Braintrust has a GitHub Action (`braintrustdata/eval-action`) that runs experiments and posts a comparison comment on every PR. Merges can be blocked when scores fall below a threshold. It mixes deterministic scorers (exact match, schema) with autoeval scorers — [Braintrust run in CI](https://www.braintrust.dev/docs/evaluate/run-in-ci.md); [Braintrust GH Actions article](https://www.braintrust.dev/articles/llm-eval-pipeline-github-actions)
- Braintrust pricing as reported: Starter $0/mo with $10 credits; Pro charges scores at $1.50 per 1k after 50k and data at $3/GB after 5 GB — [TrueFoundry on Braintrust pricing](https://www.truefoundry.com/blog/braintrust-pricing) (secondary source; check against [braintrust.dev/pricing](https://www.braintrust.dev/pricing))
- DeepEval/Confident AI uses an open-source pytest-style framework ("unit-test LLM outputs") with 50+ metrics, including multimodal ones, plus synthetic dataset generation for edge cases. Dataset rows become test cases in CI regression runs, and the paid Confident AI layer adds shared dashboards, regression tracking and monitoring — [DeepEval GitHub](https://github.com/confident-ai/deepeval); [Confident AI regression testing in CI/CD](https://docs.confident-ai.com/docs/guides-regression-testing-in-cicd)
- Encord Active (multimodal/CV) says it can "uncover failure modes and issues, and export explainability reports to your team". The loop runs: import predictions → find where the model underperforms → surface the data behind those failures → build a collection for re-annotation — [Encord Active](https://encord.com/active/); [Encord curation framework](https://encord.com/blog/ai-data-curation-practical-framework/)

**Public / academic leaderboards**
- Artificial Analysis runs every eval itself "under consistent conditions" instead of collecting lab-reported scores. Its signature chart is Intelligence Index vs **Cost per Task**, with a Pareto line and a shaded "most attractive quadrant". It also reports Time per Task and Tokens per Task. The index is versioned: v4.1 in Jun 2026, v5 in Oct 2026 — [AA methodology](https://artificialanalysis.ai/methodology/intelligence-benchmarking); [AA Intelligence Index v5](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5); [Latent Space write-up](https://latent.space/reading/artificial-analysis-evaluation-service/)
- LMArena Vision Arena has sub-leaderboards by category (captioning, diagram, homework, humor, creative writing). It shows both overall and style-controlled rankings. Confidence intervals are computed by a CLT closed form (formerly bootstrap), which produces more visible ties when votes are few — [arena.ai vision/diagram](https://arena.ai/leaderboard/vision/diagram); [LMArena changelog](https://news.lmarena.ai/leaderboard-changelog); [LMSYS style control](https://lmsys.org/blog/2024-08-28-style-control)
- Epoch AI Benchmarking Hub stores prompts, responses and scores per question and exposes them in an **interactive log viewer (Inspect)** linked from a "log viewer" column. Data comes as CSV download, table view and a Python client (`pip install epochai`) — [Epoch benchmarks](https://epoch.ai/benchmarks); [Epoch use this data](https://epoch.ai/benchmarks/use-this-data); [Benchmarking hub update](https://epoch.ai/blog/benchmarking-hub-update)
- MMMU (11.5K college-level problems, 30 subjects) has a project site with a leaderboard and a Hugging Face dataset. The MathVista site adds a "visualization" dataset browser and a "result explorer" — [MMMU site](https://mmmu-benchmark.github.io); [MathVista GitHub](https://github.com/lupantech/MathVista)
- Critique worth knowing: "Peeking Behind Closed Doors: Risks of LLM Evaluation by Private Data Curators" argues that vendors who both sell training data and run private evals have a conflict of interest — [arXiv 2503.04756](https://arxiv.org/html/2503.04756v1). "The Leaderboard Illusion" critiques arena-style leaderboards — [arXiv 2504.20879](https://arxiv.org/html/2504.20879v2)

### Inferences
- The dominant commercial template is a **free public leaderboard as the shop window, with private data, custom benchmarks and fix-it training data behind a "talk to us" button**. Third Angle can copy this almost literally: the public leaderboard tab plus the paste-a-key live test is the shop window. The "product" is the generator itself, which can create unlimited fresh, private, certified items on demand and sidesteps the "Peeking Behind Closed Doors" conflict-of-interest critique, because every answer comes from a solver, not a curator.
- Surge's Chartography and Turing's VLM-bench show that visual/chart reasoning benchmarks are already a sellable SKU. Third Angle should name its benchmark like a product (a short brand name, a version number, a "Index" composite).

### Gaps
- Galileo, Arize Phoenix, LangSmith, Humanloop, Appen, Kili and Labelbox (labelbox.com/evals returned 404) were not researched in this pass. Their patterns are probably similar to Braintrust/DeepEval (traces, datasets, experiments, CI) but are not cited here.
- HELM was not fetched.
- Pricing is publicly visible only for the dev-tool tier (Braintrust). Every frontier-lab-facing vendor (Scale, Surge, Toloka, Turing, Snorkel, Vals licensing) is "contact sales".

## Q2. Common UI components

### Takeaway
The near-universal kit: a ranked table with ± error bars and tied ranks, category/sub-benchmark tabs, a cost/efficiency axis, a per-item transcript/log viewer, a dataset browser, a downloadable CSV/API, a methodology page, and on dev tools CI PR comments with regression thresholds. "Certificate of correctness" style claims show up as published judge–human agreement or expert verification, never as formal proof. That is an open lane for Third Angle's solver-certified answers.

### Cited Findings
- **Leaderboard with CIs and tied ranks**: Scale ("24.30±7.20", shared rank 2) — [Scale Labs](https://labs.scale.com/leaderboard); LMArena CIs → ties — [LMArena changelog](https://news.lmarena.ai/leaderboard-changelog); Vals SEM error bars — [Vals methodology](https://www.vals.ai/methodology)
- **Category tabs / sub-leaderboards**: Scale (Finance/Legal), LMArena vision (diagram, homework, captioning) — [Scale Labs](https://labs.scale.com/leaderboard); [arena.ai vision/diagram](https://arena.ai/leaderboard/vision/diagram)
- **"NEW" badges and version or date stamps on the index**: Scale "NEW" tags; AA index v4.1 → v5 — [Scale Labs](https://labs.scale.com/leaderboard); [AA v5](https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5)
- **Cost/efficiency scatter with a Pareto frontier**: AA — [AA methodology](https://artificialanalysis.ai/methodology/intelligence-benchmarking); Vals also reports cost and latency — [Vals methodology](https://www.vals.ai/methodology)
- **Robustness controls / alternate views**: LMArena style-control toggle — [LMSYS style control](https://lmsys.org/blog/2024-08-28-style-control)
- **Per-item failure/transcript viewer**: Epoch Inspect log viewer — [Epoch](https://epoch.ai/benchmarks/use-this-data); MathVista result explorer — [MathVista](https://github.com/lupantech/MathVista)
- **Data export / API**: Epoch CSV + Python client — [Epoch](https://epoch.ai/benchmarks/use-this-data)
- **Submit/run your own model**: Toloka Arena "submit your own" — [Toloka Arena](https://toloka.ai/blog/toloka-arena-independent-evaluation-of-agentic-intelligence/)
- **CI integration**: Braintrust PR comments + threshold gating — [Braintrust CI](https://www.braintrust.dev/docs/evaluate/run-in-ci.md); DeepEval pytest — [DeepEval](https://github.com/confident-ai/deepeval)
- **Exportable reports**: Encord "export explainability reports" — [Encord Active](https://encord.com/active/); Innodata dashboard with trend analysis — [Innodata PR](https://www.nasdaq.com/press-release/innodata-unveils-generative-ai-test-and-evaluation-platform-built-nvidia-technology)
- **Validity evidence**: Snorkel publishes 94.5% judge–human agreement — [Snorkel Underwrite](https://snorkel.ai/leaderboard/snorkel-underwrite/); Vals shows that its licensed set correlates with its test set — [Vals](https://www.vals.ai/methodology)
- **Contamination policy shown in the UI**: Scale "FIRST TIME" rule — [Scale Labs](https://labs.scale.com/leaderboard); Toloka hidden test cases — [Toloka Arena](https://toloka.ai/blog/toloka-arena-independent-evaluation-of-agentic-intelligence/)

### Inferences (mapping to Third Angle)
- Already present in Third Angle: leaderboard tab, run-your-own-model (paste key), CLI/Docker, HTML report. **Cheap additions with high product signal:**
  1. ± error bars (Wilson/bootstrap) and tied ranks on the leaderboard, plus a "last run / generator version" stamp.
  2. Family and difficulty tabs (the Scale/LMArena category-tab pattern).
  3. A failure gallery / item viewer in the Epoch-Inspect style: drawing, question, model answer, certified answer, model confidence, plus the solver's derivation shown as a "certificate".
  4. A degradation-dial slider (clean → photocopy → phone photo) with a live accuracy curve, as Third Angle's version of LMArena's style-control toggle.
  5. An accuracy-vs-cost (or vs latency) scatter with a Pareto line, the AA pattern.
  6. Calibration as a first-class chart (reliability diagram / overconfidence rate). None of the cited vendors shows this prominently, so it differentiates.
  7. A "validity" panel: fault-injection gate results, the Snorkel/Vals pattern of publishing evidence that the eval measures what it claims.
  8. A CSV/JSONL export button and a `docker run` / GitHub Action snippet for the CI story.

### Gaps
- Not verified whether any vendor shows calibration/reliability diagrams on a public leaderboard. None was found in this pass.
- Not verified whether any vendor offers an interactive difficulty slider. None was found.

## Q3. Buyer-facing value language (frontier labs vs enterprises)

### Takeaway
Frontier-lab language is about **"private / hidden / never published", "can't be gamed", "expert-verified", "frontier / unsolved", and "training data + RL environments to fix it"**. Enterprise language is about **"your workflows", "trust gap", "pre-launch validation → production monitoring", "pick the right model", and "pilot in a week"**.

### Cited Findings
- "curated private datasets that can't be gamed" — [The Batch on SEAL](https://www.deeplearning.ai/the-batch/private-benchmarks-for-fairer-tests)
- "combining private datasets to prevent overfitting"; "FIRST TIME" rule — [Scale Labs](https://labs.scale.com/leaderboard)
- "Benchmark data can contaminate training sets either directly or through synthetic data" (Vals' stated problem); "remains private at all times" — [Vals methodology](https://www.vals.ai/methodology)
- "Data your model hasn't seen" — [Toloka custom datasets](https://toloka.ai/custom-datasets/); hidden test cases, "only scores released" — [Toloka Arena](https://toloka.ai/blog/toloka-arena-independent-evaluation-of-agentic-intelligence/)
- "expert-verified frontier benchmark"; "Benchmarks for what frontier AI hasn't solved" — [Snorkel](https://snorkel.ai/leaderboard/snorkel-underwrite/), [Snorkel home](https://snorkel.ai/?p=17964)
- "verifiable benchmarks"; RL environments + experts — [Turing](https://turing.com/advance/evaluate)
- Closing the loop: "enabling precise improvements through new training data"; "Trust Feedback Loop" — [Scale Evaluation Enterprise](https://scale.com/evaluation/enterprise). Surge's Evaluate → Improve → Train — [Surge enterprise](https://surgehq.ai/enterprise). Encord failure-mode → re-annotation collection — [Encord](https://encord.com/blog/ai-data-curation-practical-framework/). Toloka "flywheel" — [Toloka](https://toloka.ai/blog/toloka-flywheel/)
- Enterprise framing: "Frontier models are widely available. Your workflows, expertise, standards, and institutional knowledge are not."; "Pilot results in a week" — [Surge enterprise](https://surgehq.ai/enterprise); "bridge the trust gap" — [Scale Evaluation Enterprise](https://scale.com/evaluation/enterprise); "select the ideal model for their specific use case" — [Innodata PR](https://www.nasdaq.com/press-release/innodata-unveils-generative-ai-test-and-evaluation-platform-built-nvidia-technology)
- Licensing held-out data as a product: "privately held dataset, which we license to companies for their own internal validation" — [Vals](https://www.vals.ai/methodology)

### Inferences (suggested Third Angle phrasing)
- Frontier-lab pitch: "Infinite private test sets: every run is freshly generated, so it can't be in anyone's training data." "Answers certified by a solver, not a labeller: zero label noise." "Find the breaking point, then generate unlimited training items at exactly that difficulty", which closes the loop the way Scale and Surge describe, except the generator *is* the training-data factory.
- Enterprise pitch: "Will your vision model read *your* drawings after a photocopy?" "Degradation dials mirror real intake conditions." "Calibration report: when the model is confident and wrong."
- Be careful with "contamination-free" as an absolute. The honest claim is "freshly generated per run / seedable / never published".

### Gaps
- No vendor-published price points for custom benchmarks or licensed eval data were found.

## Q4. What a buyer expects in the first 2 minutes of a demo

### Takeaway
No source states a "first 2 minutes" script directly. From the patterns that recur across vendors, a buyer expects to see within the first minute or two: the headline leaderboard with error bars, one concrete failure example, the proof that the eval is trustworthy (private/fresh plus validity evidence), and the path to action (run your own model / CI / fix-it data).

### Cited Findings (patterns the inference rests on)
- Leaderboard-first front doors: Scale Labs, LMArena, AA and Vals all open on a ranked table or chart — [Scale Labs](https://labs.scale.com/leaderboard); [arena.ai](https://arena.ai/leaderboard/vision/diagram); [AA](https://artificialanalysis.ai/methodology/intelligence-benchmarking)
- Trust/methodology claims sit right next to the scores (the "FIRST TIME" rule, the three-tier datasets, error bars) — [Scale Labs](https://labs.scale.com/leaderboard); [Vals](https://www.vals.ai/methodology)
- Drill into an item: Epoch's log viewer, MathVista's result explorer — [Epoch](https://epoch.ai/benchmarks/use-this-data); [MathVista](https://github.com/lupantech/MathVista)
- Speed-to-value claim ("Pilot results in a week") and a three-step loop (Evaluate/Improve/Train) — [Surge](https://surgehq.ai/enterprise)
- Innodata's own platform emphasizes a dashboard with "actionable insights", adversarial edge cases and model selection, so judges from Innodata will recognize that vocabulary — [Innodata PR](https://www.nasdaq.com/press-release/innodata-unveils-generative-ai-test-and-evaluation-platform-built-nvidia-technology)

### Inferences (proposed 2-minute Third Angle demo order)
1. **0:00–0:20 Hook number**: "Frontier models fail X% on [family] engineering drawings, and they're 90% confident when wrong." Show it as one headline chart with CIs.
2. **0:20–0:50 Live generation**: press a button, and a fresh drawing plus question plus solver-certified answer appears ("this item did not exist 3 seconds ago"). This is the contamination proof.
3. **0:50–1:20 Failure gallery + certificate**: a model's wrong answer next to the solver derivation; flip the degradation dial and watch accuracy drop.
4. **1:20–1:40 Trust panel**: fault-injection validity gates passed, seeds reproducible, and the generator/version stamp.
5. **1:40–2:00 Action**: paste-key "test your model now", the `docker run` / CI snippet, and "generate N training items at the breaking-point difficulty" (closing the loop). End with the buyer ask: a custom family for your drawings, or private batches on demand.

### Gaps
- No primary source (analyst or sales-engineering guide) describing buyer expectations for eval-product demos was found. Section 4 is an inference from observed vendor patterns.
