# Prior art and competitive landscape

Snapshot as of 23 Nov 2026. Source doc: https://claude.ai/artifact/1B7DjZfW829xjP8D1Z1bgD

Reliability: every number below is self-reported in the author's README or post. Nothing was run or verified.

## 1. Summary

- **Two editions exist.** NYC (14 Nov, over) and Hack2Skill India (due 6 Dec). Same two tracks.
- **Competitors are already public.** 8 Track 1 repos and 5 Track 2 repos name the hackathon. Most were pushed 18-23 Nov, after the NYC event, so they look like India-edition entries.
- **The basics are table stakes.** Docker-sandboxed validation, mutation testing, an oracle run (reference scores 1.0), a no-op run (scores 0.0) and Harbor export appear in most serious Track 1 repos. Seeded generators and programmatic ground truth appear in every Track 2 repo.
- **Difficulty is the visible gap.** The NYC 2nd-prize team reported all 5 tasks passed validity, yet Haiku 5.5 solved each one 3/3. IncidentForge reports claude-code at 99% on its own tasks. A bar-chart Track 2 repo reports 95-97%.
- **Domains are crowded.** Bar and line charts, and electrical schematics, each appear in more than one entry.
- **Innodata's own visual-reasoning blog** shows what they value: seed-driven generators, failure modes treated as dials.

## 2. The two editions

See `01_hackathon_brief.md`.

## 3. What could be found from the NYC edition

**Event facts.** The Luma page showed 98 attendees, hosted by Rishab Mohan, Kolton Bittner and Abby Tse. Judges care about engineering judgment and evidence the approach works beyond a single example. A focused, reliable prototype beats a polished product.

**Participant posts (the only public traces of NYC entries):**

- **2nd-prize team** ([Tirth Choksi's post](https://www.linkedin.com/posts/tirthchoksi22_hackathon-ai-llm-activity-7527588300958711809-b86_)). Built a Track 1 task factory with the benchmark model inside the generation loop, so every task ships with a measured solve rate. Finding: all 5 generated tasks passed every validity check, but Haiku 5.5 solved each 3/3. His conclusion: validity does not imply difficulty, and measuring inside the loop is what exposed it.
- **A non-podium Track 2 team** ([Aditya Dhar's post](https://www.linkedin.com/posts/adityakdhar_last-saturday-i-had-the-chance-to-compete-activity-7528540866639179778-9ucl)). Fixed token budget and a few hours. Pivoted late from metro maps to electrical schematics. Their lesson: the generator produced unrealistic circuits that passed difficulty tests only because they were cluttered and hard to read, and nobody checked outputs against the rubric from the start.

**Not found:** the 1st and 3rd place teams, and any repo clearly tied to a NYC podium finish. One Track 2 repo (Alex-Epstein) may be a NYC entry; unconfirmed. Another LinkedIn post that came up but was not read: https://www.linkedin.com/posts/ortonbabb_in-our-data-science-team-weve-been-experimenting-activity-7520611319163658242-5bTx

**Unrelated event.** The Devpost page [InnoData Hackathon](https://uptoskills-innodata-hackathon.devpost.com/) (13 participants, non-cash prize) is a student data-science event run by someone else. Ignore it.

## 4. Track 1 (Coding Task Factory): public repos

| Repo | Core idea | Validation | Evidence claimed |
| --- | --- | --- | --- |
| [sreenivasivbieb/task-factory](https://github.com/sreenivasivbieb/task-factory) | Load and pin repo, inspect, LLM or human drafts task, gates, human review, publish; Harbor export | 7 gates G0-G6 in network-less containers, including mutation testing and stability | 177 tests; on a toy repo 1 of 8 drafts valid and 7 rejected with codes; oracle 100%, no-op 0% |
| [shivangsaxena1011/Innodata-AI-Hackathon](https://github.com/shivangsaxena1011/Innodata-AI-Hackathon) (CodeForge AI, Team TECH TITAN) | Tree-sitter plus PageRank repo map finds extension seams; archetype x seam planning; independent hidden-test and reference generation; Harbor 0.26.0 packages | RED, GREEN, REGRESSION, STABILITY (3 runs), MUTATION (>=60% kill), independence, `harbor lint`, oracle and no-op | `shopcart`: 4 tasks, cross-task matrix 12/12 off-diagonal fail; 5 packages 20/20 off-diagonal fail; `cachetools` valid; `TinyDB` honestly rejected; `clsx` unsupported |
| [AnushreeKasturi/-innodata-taskfactory](https://github.com/AnushreeKasturi/-innodata-taskfactory) | propose, implement, validate, repair, package loop; proposals forced across 7 behaviour categories; targets `pallets/click` @ 8.5.1 | Baseline, fail-to-pass, reference passes twice, mutants (threshold 0.6), interface-disclosure check | Oracle 1.0, no-op 0.0 via `harbor run` |
| [Pr1ncePS2002/incidentforge](https://github.com/Pr1ncePS2002/incidentforge) (Team CHAOS) | Tasks from 8 production-failure families (idempotent consumer, hot-reload config); can start from public postmortems; targets `fastapi-template` and `miniflux` | 6 gates incl. mutation and leak check; each failed model run attributed to one cause | 52 of 52 candidates passed; 276 of 309 mutants killed; claude-code 99% pass, gemini-2.5-flash 36%, another Gemini 32% |
| [devansh-saxena-here/mirai-coding-task-factory](https://github.com/devansh-saxena-here/mirai-coding-task-factory) (also [SuprabhatKumar99/MIRAI](https://github.com/SuprabhatKumar99/MIRAI), same name) | Full-stack web app (React, Express, Firebase): intake, synthesis, tests, validation, Harbor 1.4 export, leaderboard | 5 gates including negative control; protected-test guard; AI auto-repair from stderr | Evaluates Gemini, GPT-OSS 120B, Qwen 3.5 397B plus oracle and no-op controls; no scores in README |
| [RAJARYANSINGH0059/Innodata](https://github.com/RAJARYANSINGH0059/Innodata) | Validation-first: three-state check (fail, pass, fail again), reconstruction manifest, hand-written mutants | Repeatability, import-origin probe, SHA manifest | 4 tasks on `itsdangerous` and `sindresorhus/is`; states plainly that generation is not automated yet and discovery is noisy |
| [shrey159/innodata-code-task-factory](https://github.com/shrey159/innodata-code-task-factory) | Multi-agent: AST scanner, spec agent, test and patch agent, verifier; 4 archetypes | 3-step baseline / negative / positive matrix | No results; commits show only features 1-2 finished as of 22 Nov |
| [Royalbulls/ROYAL-BULLS-ONE-AI-BENCHMARK-FACTORY](https://github.com/Royalbulls/ROYAL-BULLS-ONE-AI-BENCHMARK-FACTORY) | Template-based generator with FastAPI dashboard | Fixed test cases only | Harbor, LLM diversity and isolation all listed as planned |

**What this shows**

- The strongest entries (task-factory, CodeForge, the click-targeting repo, IncidentForge) all have sandboxed gates, mutation testing, an oracle/no-op check and Harbor packaging. Expect judges to have seen all of that.
- Only IncidentForge reports pass rates from real models, and its numbers (99% for claude-code) suggest its tasks are easy for strong agents. The NYC 2nd-prize result points the same way.
- CodeForge's cross-task matrix (every task's tests run against every other task's solution) is a distinctive way to show tasks are specific, not vacuous.
- Only task-factory documents a human review step. Only RAJARYANSINGH0059 and CodeForge say plainly where their system fails.

## 5. Track 2 (Visual Task Factory): public repos

| Repo | Image family | How answers are verified | Reported result |
| --- | --- | --- | --- |
| [0xPolybit/innodata-hackathon](https://github.com/0xPolybit/innodata-hackathon) | Synthetic bar and line charts, 5 question types | 7 model-free checks: schema, layout, ambiguity, OCR read-back, OpenCV pixel reader, counterfactual, redraw determinism; pHash dedup | Gemini 3.1 and 3.5 Flash-Lite 95-97%; Nemotron 100% on 100 items. Author notes the sets cannot separate models; most errors in rank questions |
| [chahat777/Innvation](https://github.com/chahat777/Innvation) (SchemAI-Bench) | Circuit schematics and emergency-egress floor plans, 3 drawing themes | Graph generated first, answers computed from the graph (BFS, Dijkstra), then rendered | Claims 18-30% overall on 56 tasks. README names older models (Gemini 1.5/2.0, GPT-4o, Claude 3.5), so treat as unverified |
| [arnevmalikugdsai2030-ops/abc](https://github.com/arnevmalikugdsai2030-ops/abc) (MirrorLab) | Mirror reflection and occlusion in machine-vision inspection diagrams | Three independent geometry solvers (virtual target, Fermat, Snell collinearity) | Visual Necessity Ratio drop of 37.14% without the image; 100% invariance to cosmetic changes; minimal paired perturbations. Model accuracies not stated |
| [Saravana-Rajan/IRIS](https://github.com/Saravana-Rajan/IRIS) (Techjays, live app) | 3D ceiling-void scenes (beams, ducts, pipes) with planted clashes; 9 job types; IFC export | Closed-form geometry checker; a model's proposed fix is applied and checked | Gemini 3.8 Flash: 58% with pictures, 36% no picture, 14% wrong picture, 90% with measurements as text |
| [Alex-Epstein/innodata-hack](https://github.com/Alex-Epstein/innodata-hack) | Topographic maps from real USGS elevation data | `data_first`, `two_solvers`, `render_matches_data`, `legibility`, `answer_not_in_question`, reproducible by seed hash | Haiku 5.5 got 2/10 and GPT-6 Luna 3/10 on contour-tracing tasks. Edition unconfirmed |

**What this shows**

- **Charts are too easy.** A bar-chart pipeline is the organisers' own example, and the one entry that built it reports models near 95%.
- **Controls separate seeing from guessing.** IRIS (no image, wrong image, text-only) and MirrorLab (cosmetic invariance, paired perturbations) test whether the image is actually needed. The other three do not.
- **Circuits are crowded.** SchemAI-Bench and the NYC non-podium team both generate electrical schematics; IRIS and MirrorLab also work in engineering-style drawings.
- **Contour tracing and spatial geometry are where models fail** (Alex-Epstein: 2/10 and 3/10; IRIS: weak fix-selection).
- Judges score for explaining why errors matter in a real application. IRIS (construction clash detection) and MirrorLab (factory inspection) state one; most others do not.

## 6. Common patterns across all entries

**Track 1:** repo pinning by commit SHA; fail-before / pass-after / regression checks; mutation testing (threshold 0.6 is common because some mutants are equivalent); repair loops that feed validation errors back to the model; Harbor-style task directories; categories or archetypes to force variation; CLI plus a dashboard.

**Track 2:** data written first, image rendered from it, answers computed from the data; seeds with SHA-256 reproducibility; schema and legibility checks; Streamlit or web viewer; frozen item sets evaluated on a small number of free or cheap models.

## 7. Prior art for Track 1

| Work | What it does | Link |
| --- | --- | --- |
| SWE-bench | 2,294 tasks from real PRs in 12 Python repos; the standard benchmark | https://www.swebench.com/original.html |
| SWE-smith | Builds an environment per repo, then synthesizes tasks that break existing tests; 50k instances over 128 repos (NeurIPS 2025 Datasets & Benchmarks spotlight) | https://github.com/SWE-bench/SWE-smith , https://www.alphaxiv.org/abs/2504.21798 |
| SWE-Gym, R2E-Gym, SWE-rebench | Real executable instances (2.4k over 11 repos), synthetic instances (4.6k), and a 7.5k real set | surveyed in https://arxiv.org/html/2602.09892v4 |
| Scale-SWE | Multi-agent sandbox pipeline built on 5.2k real repos | https://arxiv.org/html/2602.09892v4 |
| SWE-Playground | Synthesizes projects and tasks from scratch with strong models | https://neulab.github.io/SWE-Playground/ |
| SWE-Bench++ | Automated task generation from GitHub projects | https://arxiv.org/abs/2512.17419 |
| FEA-Bench | Feature implementation (not bug fixing) with code-level specs | https://aclanthology.org/2025.acl-long.839.pdf , https://github.com/microsoft/FEA-Bench |
| NoCode-bench | 634 feature-addition tasks from documentation changes | https://arxiv.org/html/2507.18130v1 |
| FeatBench, SWE-Dev | Feature-driven benchmarks with natural-language requirements | https://openreview.net/forum?id=YeHaANktHN , https://github.com/justLittleWhite/SWE-Dev |
| SWE-Bench Pro | Harder tasks from commercial and copyleft repos to resist contamination | https://static.scale.com/uploads/654197dc94d34f66c0f5184e/SWEAP_Eval_Scale%20(9).pdf |
| Harbor | The task format Track 1 requires; from the makers of Terminal-Bench | https://www.harborframework.com/ , https://github.com/harbor-framework/harbor , https://docs.harborframework.com/tasks/overview |
| Repo2RLEnv (Hugging Face) | Turns repos, PRs and seeds into Harbor tasks; checks no-op = 0 and oracle = 1; has a `code_instruct` pipeline | https://github.com/huggingface/repo2rlenv |

**Gap:** most of it targets bug fixing or training-data volume. Innodata asks for realistic feature tasks, meaningful variation over volume, and evidence of validity. FEA-Bench and NoCode-bench are closest on task type. Repo2RLEnv is closest on tooling.

## 8. Prior art for Track 2

| Work | What it does | Link |
| --- | --- | --- |
| CLEVR | Programmatic synthetic scenes with compositional questions; the template for this genre | https://cs.stanford.edu/people/jcjohns/clevr/ |
| FigureQA, DVQA, PlotQA | Synthetic chart datasets with known answers | surveyed in https://arxiv.org/html/2504.13275v3 |
| ChartQA | 9.6K human and 23.1K generated questions over real charts | https://github.com/vis-nlp/chartqa |
| ChartQA Pro, ChartMuseum | Harder, more varied real-world chart sets (ChartMuseum: 1,162 expert questions) | https://github.com/InfiMM/Awesome-Multimodal-LLM-for-Math-STEM |
| GRAB | Synthetic graph-analysis benchmark, 2,170 questions | same list |
| VLMs Are Blind | Simple tasks (counting paths in subway diagrams) that VLMs fail | https://arxiv.org/abs/2407.06581 |
| ChartM3 | Code-driven pipeline that synthesizes chart data and aligned reasoning Q&A | https://arxiv.org/html/2511.02415v1 |
| ChartQA-X | 30,799 chart samples with explanations; fine-tuning results | https://openaccess.thecvf.com/content/WACV2026/papers/Hegde_ChartQA-X_Generating_Explanations_for_Visual_Chart_Reasoning_WACV_2026_paper.pdf |
| Programmatic VLM Evaluation in the Wild | Verifiable open-ended visual questions | https://openreview.net/pdf?id=zeBhcfP8tN |
| WikiVQABench | Knowledge-grounded VQA with human-curated, verifiable answers | https://arxiv.org/html/2605.21479v1 |
| VisuLogic | 1,000 visual-reasoning problems where leading models scored below 30% | cited in https://innodata.com/visual-reasoning-vlm-benchmark/ |
| Probing Mechanical Reasoning in VLMs (MechBench) | 155 hand-made experiments in six areas (stability, pulleys, gears, levers, inertia, liquid); 26 VLMs tested; gear systems and fluid mechanics weakest; no gain from model size (ICLR 2025 workshop) | https://arxiv.org/abs/2410.00318 |

**Gap:** most prior art is either static human-written sets (contamination risk, no variation control) or large synthetic sets for training. Innodata wants a small reusable generator tied to a named real-world application, with answers verified independently of the tested model. Few existing benchmarks combine all three.

## 9. Innodata's own signals

- **Visual reasoning blog** ([Beyond the Caption](https://innodata.com/visual-reasoning-vlm-benchmark/), Sept 2026). Seed-driven generator based on VisuLogic, 7 models, 150 items. Findings: models convert images to text descriptions and fail silently when details do not survive that step; a "chirality trap" where mirror twins confuse them; rotation and analogy are weak (best 56%); explicit chain of thought hurt open-weight models by letting them reason confidently from wrong visual reads. Their conclusion: treat failure modes as dials to separate perception from reasoning.
- **Agentic code evaluation and RL environments** are listed product lines on https://innodata.com/ , which is what Track 1 maps to.
- **Challenge banner:** "Turn a real codebase into solvable, testable coding tasks that challenge AI." The word "challenge" matters: tasks every strong model solves are weak output.

## 10. Implications (inference, not from the sources)

**Track 1:** matching the standard stack is necessary but will not stand out. Candidate differentiators: measured solve rate per task using a real model inside the loop; a leak audit; multiple languages or organiser-supplied repos; cross-task discrimination evidence; honest limitations. Watch the validity-versus-difficulty trap.

**Track 2:** avoid bar and line charts, and be careful with generic circuits. Pick a domain with a stated real-world cost of errors. Include image-ablation controls (no image, wrong image, cosmetic change), since only two public entries have them. Calibrate difficulty so models score well below 95%, but check realism: the NYC team's circuits were hard only because they were cluttered.

**Both:** variation is 20% and validity 25%, so build the validation harness and variation strategy before any UI. Check outputs against the judging rubric early.

## 11. Caveats

- Metrics come from READMEs and posts. No repo was run and no claim verified.
- Several repos had commits within the last two days, so this is a snapshot as of 23 Nov 2026.
- Search covered GitHub, LinkedIn, Luma, Devpost, event listings, arXiv and OpenReview. Private repos, unlisted Hack2Skill submissions and teams that have not published are invisible, so there are certainly more competitors.
- Repos were attributed to the India edition from commit dates and wording. Alex-Epstein/innodata-hack has an earlier creation date and may belong to NYC.
- Where only a search snippet was seen, it was linked but no claim was made beyond it.
