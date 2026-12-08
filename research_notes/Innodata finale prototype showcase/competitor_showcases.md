# How competitors in the Innodata AI Hackathon 2026 showcase their prototypes

Research date: 8 Dec 2026. Method: GitHub search API (queries `innodata created:>2026-10-15` [305 hits], `hack2skill innodata`, `visual task factory`, `coding task factory`, `harbor task factory`, `innodata hackathon`, plus multimodal/verifiable variants), giving 388 unique repos. I downloaded the README of every repo (248 were over 2.5 KB), scanned them for showcase features, then read the strongest ones by hand and checked their live URLs with HTTP requests. I also ran web searches for shortlist and finalist announcements (Hack2Skill, LinkedIn, X, Innodata). Star counts come from the GitHub API on 8 Dec 2026. Almost every repo has 0 to 3 stars, so stars say nothing about quality here.

Legend: **[V]** means I checked it myself (README text or HTTP status). **[I]** means my inference.

## Q1. Public GitHub repos and what they ship as a showcase

### Takeaway
There are a few hundred public repos (about 130 or more on Track 2 alone). Most are thin, but roughly 10 to 15 Track 2 entries have serious showcases. That tier has converged on one bundle: a live hosted app (task explorer or playground, often with a "Benchmark a model / ask a model" button), a one-command Docker check that ends in PASS/FAIL, a "For judges" table mapping each deliverable to evidence, a 2 to 3 minute YouTube or mp4 demo, headline-number tables with confidence intervals, mutation or fault-injection results, and often a small human baseline. Third Angle already has each piece of that bundle. Where the best entries beat it is depth in particular areas: a dedicated judges page, a motion-graphics "film", an HF dataset release, a "hunt mode" for adversarial tasks, a real-photo transfer set, and a 3D interactive lab.

### Cited Findings

**Population (verified)**
- The GitHub search `innodata created:>2026-10-15` returned 305 repos. Across all my queries there were 388 unique repos, including some unrelated ones (for example SLIIT "Innodata AI Catalyst '26", a separate Sri Lankan university track). Most were created between 25 Nov and 7 Dec 2026, and the highest star count is 3 — [GitHub search API](https://api.github.com/search/repositories?q=innodata+created:>2026-10-15) [V]
- Most Track 2 repos are named a generic `visual-task-factory` (more than 60 repos), and many have empty READMEs. Charts are by far the most common domain: ChartTrap, MISREAD, Kestrel, PixelProof, PlotProof, BarChartQA, Legend Blindness, SplitSignal, chartbench-nifty and others — [GitHub search API](https://api.github.com/search/repositories?q=visual+task+factory+created:>2026-10-15) [V]

**Direct domain competitors to Third Angle (engineering drawings)**
- `georgemandal/datum-drawing-task-factory` (0★): "Drawing Task Factory: generates engineering drawings with verified answers". Windows GUI with a Docker headless mode and difficulty levels. The README is about 8 KB, with no live site and no video — [repo](https://github.com/georgemandal/datum-drawing-task-factory) [V]
- `Prithvirajketco/orthoforge-visual-task-factory` (0★): OrthoForge, "Parametric CAD & Engineering Drawing Visual Task Factory with zero-VLM mathematical verification". It runs only 24 stratified tasks × 72 evals on Gemini Flash-Lite models (87.5% and 83.3%; blind text-only 29.2%). It claims "100% of all multimodal failures" are a 3D-to-2D spatial bottleneck. There is a local dashboard at localhost:8000, but no hosted site and no video — [repo](https://github.com/Prithvirajketco/orthoforge-visual-task-factory) [V]
- [I] Neither comes close to Third Angle's scale or showcase. Both are domain-overlap risks only.

**Strongest Track 2 showcases (catalogue)**

| Repo (stars) | Domain | Live showcase (HTTP check 8 Dec) | Other showcase assets |
|---|---|---|---|
| [Zugzwang-world/hrishikesh-visual-task-factory](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory) (0★) | Photoreal Blender 3D robot workcell, spatial Qs | [vtf-task-explorer.vercel.app](https://vtf-task-explorer.vercel.app) (200) with `/judges/` page, `/explore/` (rotate the 3D scene, switch cameras, see each model's answer), `/film/`, `/report/` | Docker `docker run --rm vtf` → one PASS/FAIL in 9 to 12 min; rerun on GitHub Actions; 3,181 tasks on Hugging Face; 4 Claude configs with bootstrap CIs; human baseline (founder, 95/130 = 73%, CI 65 to 80%); "Hunt mode" that generates the tasks a model fails; "what a wrong answer costs a robot" section [V] |
| [matricphase-dot/pixelproof](https://github.com/matricphase-dot/pixelproof) (0★) | 7 families (charts, documents/invoices…) | [pixelproof-axxg.onrender.com](https://pixelproof-axxg.onrender.com) (200): Home with leaderboard, Playground (generate from a seed, see pixel checks, answer it yourself, ask a model), "Benchmark a model" (bring your own key for Gemini/OpenAI/Claude/Grok/OpenRouter/Groq…, get accuracy + CI) | Docker `reproduce.py` runs 13 checks offline in about 3 min; mutation test 105/105; "naive generator" ablation (28.7% of unverified labels wrong → 0%); counterfactual probes; offline SmolVLM via ONNX; demo mp4 + pitch pptx/pdf in repo; an "Official submission checklist (Hack2skill · Challenge 02)" table [V] |
| [TusharTechs/needlepoint](https://github.com/TusharTechs/needlepoint) (0★) | Gauges/instrument panels + wiring diagrams | [HF Space "Studio"](https://huggingface.co/spaces/TechTush/needlepoint) (200) | Badge row (live, 3-min video, Docker offline, Harbor 0.25 compatible); "For judges: everything in one place" table; 456 certified tasks × 5 models from 3 vendors, frozen 27 Nov; planted-defect recall 100% across 6 classes; blind human audit 27/30 that found a generator bug, which became gate G8; difficulty curves; eval cost about $18; [YouTube demo](https://youtu.be/3xCQ09cFSQw) [V] |
| [SoumyadeepRoyKarmakar/gaugebench](https://github.com/SoumyadeepRoyKarmakar/gaugebench) (0★) | Gauge reading with photo degradations | [gaugebench-studio.onrender.com](https://gaugebench-studio.onrender.com) (timed out on my check, free Render cold start; the README warns of about 1 min first load) | Studio with three modes: **Bench** (turn condition knobs, generate a validated task in about 1 s), **Challenge** (you vs. the model, same tolerance, see its reasoning; local-storage record, rank, Daily streak), **Archive** (every answer browsable). Server-side key, per-visitor caps. "Inspection rounds" multi-gauge job task. 40% candidate rejection rate reported [V] |
| [UniquePratham/opsight](https://github.com/UniquePratham/opsight) (0★) | Industrial ops dashboards | [opsight-benchmark.vercel.app](https://opsight-benchmark.vercel.app) (200) | One-command `opssight demo`; mutation testing; counterfactual sensitivity; Wilson/bootstrap; held-out set 12/69 (17.4%) below the 25% random baseline; a "Submission deck — no 'Click to add' boxes" note; human review implemented but "no reviews recorded yet" [V] |
| [MOHDUBES/ChartTrap-Visual-Task-Factory](https://github.com/MOHDUBES/ChartTrap-Visual-Task-Factory) (1★) | Charts: 8 types × 11 traps | [chart-trap-visual-task-factory.vercel.app](https://chart-trap-visual-task-factory.vercel.app) (200), Next.js dashboard | Dual verification (spec re-derivation + OpenCV pixel calibration); Wilson CIs; the leaderboard is 1 live Gemini run on 40 tasks plus "dry-run" synthetic baselines [V] |
| [shreyas974/fitcheck](https://github.com/shreyas974/fitcheck) (0★) | Robot gripper clearance | [fitcheck-workbench.vercel.app](https://fitcheck-workbench.vercel.app) (200), Next.js + Three.js R3F + FastAPI | 1:53 motion-graphics video, PDF deck; **real-camera transfer set** (BOP YCB-V, 46 verified tasks); cost-weighted error (unsafe "yes" weighted 5×); a written **"3-Minute Live Judge Demo Script"** with timestamps in the README; 3D Clearance Lab with sliders [V] |
| [MrNK2107/blindspot](https://github.com/MrNK2107/blindspot) (0★) | Flowcharts/diagrams, counterfactual twins | No live site; [YouTube 2:57](https://youtu.be/bOTX_SvEIvM) | Badges (207 tests, mutants 30/30, 480 tasks · 240 twins); "60-second tour for judges"; big-number stat tiles (twin accuracy 8.75% vs 32.3% plain) [V] |
| [vedanshmathur7/misread](https://github.com/vedanshmathur7/misread) (1★) | Chart minimal-pair traps (medical/finance) | [Static "live console"](https://vedanshmathur7.github.io/misread/) (200) | Teaser GIF linking to a 3.5-min demo (YouTube + mp4 in repo); 5 open-weight models on free Kaggle T4s; Δ with bootstrap CIs; perceptual-robustness certificate (±5 px Monte Carlo) [V] |
| [1012aaditya/ecg-measure-bench](https://github.com/1012aaditya/ecg-measure-bench) (1★) | Synthetic 12-lead ECGs | [GitHub Pages leaderboard](https://1012aaditya.github.io/ecg-measure-bench/) (200) | 445 MB benchmark zip in Releases; 2:45 intro mp4; public/private test split (70/15/15); human audit by two blind raters; trap items (copying the printed machine value) [V] |
| [RayonBiswas/visual-task-factory](https://github.com/RayonBiswas/visual-task-factory) (0★) | Circuits | [GitHub Pages dashboard](https://rayonbiswas.github.io/visual-task-factory/) (200): "Evaluate any AI live on the website" (drag in Claude or any OpenAI-compatible model on the Eval tab) | Docker one-command; [YouTube](https://youtu.be/n1K9A7r4Unk); minimal pairs (Qwen2-VL-2B 0/20) [V] |
| [BrawlerXull/innodata](https://github.com/BrawlerXull/innodata) (0★) | Charts, tables, clocks, crowds, graphs, wires | [visual-task-factory.vercel.app](https://visual-task-factory.vercel.app) (200): "certificate-style summary", task explorer, full report, label audit | [3-min demo](https://youtu.be/eDwBUAnHsMU) plus [8.5-min walkthrough](https://youtu.be/qGHS2aA8a7Y) [V] |
| [shro-2002/switchsight-visual-task-factory](https://github.com/shro-2002/switchsight-visual-task-factory) (0★) | Substation single-line diagrams | [switchsight-report.netlify.app](https://switchsight-report.netlify.app) (200) | Pre-registered hypotheses (H1 to H3), `docker run --network none`, checked on arm64 and amd64; states "this is not a model leaderboard"; openly says there was no human audit (AI-assisted review 58/60) [V] |
| [AkankshaParija/navprobe](https://github.com/AkankshaParija/navprobe) (0★) | Robot navigation maps | none; [YouTube](https://youtu.be/vXrnP57O5gg) | Human audit on 60 tasks: 95% (about 8 s/task) vs. best of 7 open models 54% (Qwen3-VL 32B); failure gallery; human audit page [V] |
| [swayamsgit/kestrel](https://github.com/swayamsgit/kestrel) (0★) | Charts | [kestrel-vtf.pages.dev](https://kestrel-vtf.pages.dev/) (not checked) | [YouTube](https://youtu.be/HSMrzRF-N7E); admits "This adapter was not run for the shipped results (no key was available)" [V] |
| [devtcu/Visual-Task-Factory](https://github.com/devtcu/Visual-Task-Factory) (0★) | Team 6 merged multi-pipeline (SPC, EEG, tennis 3D…) | [site-two-rho-31.vercel.app](https://site-two-rho-31.vercel.app/) (200) + local dashboard (generate live, ask Claude Haiku 5.5 and GPT-6 Luna via OpenRouter) | [V] |
| Others with hosted demos | | `Shreyash463/pixelproof-visual-task-factory` (Render + Drive video), `dhaanish597/visual-task-factory` VeriVis (Streamlit app, 303 redirect = sleeping), `Divyaraj0001-design/visual-task-factory` (Gradio on Render), `jaysompura95/visual-task-factory` (Render), `geethatigulla/planproof` (GH Pages, 13 images), `starlord-93/h2s-innodata-visual-task-factory` (GH Pages dashboards), `Jeswanthsurya-debug/visual-ai` (Vercel), `prince-maurya9151/Visual-Task-Factory` (Vercel), `Noufalthecoder/innodata` (spatialgrid.vercel.app) | [GitHub search API](https://api.github.com/search/repositories?q=innodata+created:>2026-10-15) [V] |

**Track 1 (Coding Task Factory) showcases, for comparison**
- [rohanjha48/click-bench-gen](https://github.com/rohanjha48/click-bench-gen) (2★, the most-starred Track 1 repo): live site on Cloudflare Workers ([click-bench-gen.thecompactor.workers.dev](https://click-bench-gen.thecompactor.workers.dev)), 19 AST-grounded Harbor v0.25 tasks, Drive demo video [V]
- [Darshilmodi15/kiln-task-factory](https://github.com/Darshilmodi15/kiln-task-factory) (1★): GitHub Pages task explorer + [YouTube](https://youtu.be/N1PNW9S9vJg), calibration, mutation [V]
- [vj-io/crucible](https://github.com/vj-io/crucible) (0★): GitHub Pages site + `dashboard.html`, CI, calibration, human, mutation [V]
- [gmraj11132-tech/innodata-click-task-factory](https://github.com/gmraj11132-tech/innodata-click-task-factory) (0★): GitHub Pages with `demo.html`, `demo_walkthrough.mp4` and `Innodata_Solution_Deck.pdf` hosted on the site [V]
- [Rahulchaube1/taskforge-ai-coding-task-factory](https://github.com/Rahulchaube1/taskforge-ai-coding-task-factory) (0★): [taskforge-benchmark-workbench.vercel.app](https://taskforge-benchmark-workbench.vercel.app/) [V]
- [shivangsaxena1011/Innodata-AI-Hackathon](https://github.com/shivangsaxena1011/Innodata-AI-Hackathon) (0★): "CodeForge" dashboard on Render with a "Live Demo" badge [V]
- [atharva-awade/Innodata-Team-Synora](https://github.com/atharva-awade/Innodata-Team-Synora) "Taskwright" (0★): heavy README design (capsule-render banner, 28 images) [V]
- Most Track 1 showcases are GitHub Pages task browsers or dashboards plus a YouTube or Drive video. Very few have interactive model runs, because Harbor tasks need containers — [GitHub READMEs above] [I]

### Inferences
- [I] The judges-facing pattern is now standard in the top tier: a "For judges" table mapped one-to-one to the official deliverables list, a Docker command that ends in PASS/FAIL, and a live link at the very top of the README. Third Angle has a live link, Docker and a video. The question is whether its README leads with a judges table/page, as hrishikesh, needlepoint, pixelproof and blindspot do.
- [I] Live model runs in the browser are no longer unique. PixelProof (bring your own key, multi-provider), GaugeBench ("Ask Gemini" after you answer), RayonBiswas (drag-in model) and devtcu (OpenRouter) all have them. Third Angle's in-browser model run plus leaderboard plus calibration charts puts it in the top group, but it no longer stands out on that alone.
- [I] Few entries have a human baseline: hrishikesh (n=130, one person), navprobe (n=60), needlepoint (30-item audit), ECG (two blind raters). A hosted multi-participant human study like Third Angle's (Vercel + Supabase, one response per email) appears to be rarer. I found no other repo with a hosted public human study.
- [I] Calibration (ECE, confidently-wrong rate) shows up in many READMEs as a keyword, but mostly in the sense of pixel or OpenCV calibration. Model-confidence calibration charts look rare, and I did not see them on any live site I checked.

### Gaps
- I did not open every live site interactively (only HTTP status). Feature claims come from the READMEs.
- Repos on GitLab or Hugging Face that are not mirrored on GitHub, and private repos, are not covered.
- I could not determine which of these repos belong to shortlisted teams (see Q2).

## Q2. Who has been announced as shortlisted, top performers or finalists

### Takeaway
I found no public list of shortlisted, top-performer or finalist teams for the Innodata Frontier AI Hackathon 2026 in web search (Hack2Skill, LinkedIn, X, Innodata). The Hack2Skill event page is a JavaScript single-page app and returned no content to my fetch.

### Cited Findings
- Official facts: hosted by Innodata, powered by Hack2skill; virtual build phase, with selected finalists presenting at an in-person Grand Finale in New Delhi; ₹10 lakh pool (₹5L / ₹3L / ₹2L); judging Implementation & repeatability 25%, Validity & validation evidence 25%, Meaningful variation 20%, Original approach & engineering judgement 15%, Practical impact & communication 15%; extras include AI model credits, mentorship, a Demo Day pitch and Innodata talent community — [HireToday listing](https://www.hiretoday.in/competitiondetails/40000278)
- Hack2Skill promoted registration on X ("₹10 lakh prize pool… Google AI Pro Credits") — [Hack2skill on X](https://x.com/hack2skill/status/2129466035355173077)
- The [Hack2Skill event page](https://hack2skill.com/event/innodata) returned only the site name (client-rendered). No shortlist was extractable.
- Search turned up only GitHub team names that appear in READMEs (for example SoloNex, Team Nexus, Team 6, Team OBSIDIAN, Quantum Coders, Global Gang, ENTITY "Acuity"), with no shortlist status — [Web search results incl. rajamit98/VisualTaskFactory](https://github.com/rajamit98/VisualTaskFactory)
- Hack2Skill's practice in other events: Gen AI Exchange shortlisted the top 100 of more than 4,400 prototypes for an offline showcase in front of 31 jury members — [Hack2skill blog](https://blog.hack2skill.com/gen-ai-exchange-hackathon-finale)
- Unrelated "Innodata Hackathon 2026" pages (a 14 Nov single-day in-person event with an $8,750 prize) are a different event and should not be confused with this one — [Innodata event page](https://innodata.com/events/innodata-hackathon-2026/)

### Inferences
- [I] Shortlist emails were probably sent privately (KKCA learned of its own status that way). Public LinkedIn posts from shortlisted teams may appear closer to the finale. They were not indexed by search on 8 Dec.
- [I] Based on Hack2Skill precedent, the prototype evaluation round is likely a live demo to a jury panel. That supports preparing a scripted 3-minute live walkthrough (as fitcheck already wrote out).

### Gaps
- No verified shortlist. LinkedIn content is mostly not indexed or needs a login. Re-check later with a logged-in browser, or ask the organizers.

## Q3. Recurring features of the most polished showcases, and what exceeds ours

### Takeaway
The top tier's shared ingredients are: a hosted interactive explorer, a playground that generates a task live, an in-browser "ask a model" button, a leaderboard with CIs, Docker that ends in PASS/FAIL, mutation or fault-injection numbers, a short demo video, and a judges checklist. Third Angle has nearly all of these. The specific features that go beyond it are listed below.

### Cited Findings
- **Dedicated judges page + motion film + public dataset**: hrishikesh has `/judges/` ("the organizers' guide, every row ticked, with its proof and a way to check it yourself"), `/film/`, and a 3,181-task HF dataset — [repo](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory)
- **"Hunt mode" / adversarial generation**: it generates only tasks where the 2D shortcut conflicts with the 3D truth, and reports a hard split — [repo](https://github.com/Zugzwang-world/hrishikesh-visual-task-factory)
- **Bring-your-own-key benchmarking of any provider in the browser** with CI and comparison to reference models — [PixelProof](https://github.com/matricphase-dot/pixelproof)
- **Naive-generator ablation** (shows that verification matters: 28.7% of labels wrong without it) — [PixelProof](https://github.com/matricphase-dot/pixelproof)
- **Gamified human-vs-model Challenge** with streaks and rank (local storage) — [GaugeBench](https://github.com/SoumyadeepRoyKarmakar/gaugebench)
- **Job-level task** (multi-gauge "inspection rounds", not single questions) — [GaugeBench](https://github.com/SoumyadeepRoyKarmakar/gaugebench)
- **Real-world transfer set** (real camera images, BOP YCB-V) and **cost-weighted errors** — [FitCheck](https://github.com/shreyas974/fitcheck)
- **Human audit that changed the pipeline** (the audit found a bug, which became gate G8), and reported eval cost (about $18) — [NEEDLEPOINT](https://github.com/TusharTechs/needlepoint)
- **Public/private held-out split** to resist contamination — [ECG-Measure Bench](https://github.com/1012aaditya/ecg-measure-bench)
- **Pre-registered hypotheses and honest limitations** — [SwitchSight](https://github.com/shro-2002/switchsight-visual-task-factory)
- **Third Angle's own showcase (for comparison)**: live site with in-browser model runs and a leaderboard tab "with charts by family, by level and by calibration"; Docker run "generate all 10 families -> gates + fault injection -> tests -> report"; demo video; hosted human study (Vercel + Supabase); deck + portal text — [local README, /home/zxnj/Projects/Innodata-Hackathon/README.md](https://github.com/Sanjay-Sunil/third-angle)

### Inferences
- [I] Things that exceed ours, ranked by likely judging leverage: (1) a single judges page/table at the top of README and site mapping each criterion to evidence (hrishikesh, needlepoint, pixelproof); (2) a "generate a fresh task live" playground with visible gate checks (PixelProof, GaugeBench), if Third Angle's site only shows pre-generated tasks; (3) an adversarial "hunt" mode that targets a model's failure region; (4) a public dataset release (HF) with a frozen version; (5) a real-world transfer slice; (6) a written live-demo script.
- [I] Things where ours seems ahead of most: a hosted multi-participant human study, model-confidence calibration (ECE/confidently-wrong) shown on the live site, frontier-model coverage at 200 items × 3 models, and 10 families.
- [I] Weak spots seen in competitors that judges may punish, and that we should avoid: synthetic "dry-run" baselines presented in a leaderboard (ChartTrap), adapters "not run for shipped results" (Kestrel), small n (OrthoForge's 24 tasks), human review "implemented but not recorded" (OpsSight).

### Gaps
- I did not verify whether the hrishikesh or GaugeBench sites actually work live end to end (GaugeBench timed out because of a cold start).

## Q4. How teams are preparing for the finale presentation

### Takeaway
There is little direct public evidence. The repo artifacts show teams preparing decks in the repo (pptx/pdf), short demo videos, and in one case a timed live-judge demo script. All the top repos were still being pushed on 7 to 8 Dec, after the 6 Dec deadline.

### Cited Findings
- FitCheck's README has a "3-Minute Live Judge Demo Script" (0:00–0:45 overview with a same-image pair the judge clicks, 0:45–1:45 3D lab slider, 1:45–2:30 results) — [FitCheck](https://github.com/shreyas974/fitcheck)
- PixelProof ships `docs/PixelProof_Pitch.pptx`/`.pdf` and a demo mp4 in the repo — [PixelProof](https://github.com/matricphase-dot/pixelproof)
- gmraj hosts its solution deck PDF and walkthrough mp4 on GitHub Pages — [repo](https://github.com/gmraj11132-tech/innodata-click-task-factory)
- OpsSight's README has a "Submission deck" section that stresses real screenshots and "No 'Click to add' boxes" — [OpsSight](https://github.com/UniquePratham/opsight)
- `pushed_at` dates for many top repos (for example vishwa724, aravind-showcasemetech, IamKishan08/crucible, vedanshmathur7/misread) are 8 Dec 2026, so work continues after submission — [GitHub search API](https://api.github.com/search/repositories?q=innodata+created:>2026-10-15&sort=updated)

### Inferences
- [I] Expect finalists to demo live sites, with a recorded fallback for cold-start-prone free hosts (Render/Streamlit sleep). Third Angle on Vercel avoids cold starts. Its live model run still depends on API latency, so a cached fallback is worth having.

### Gaps
- I found no LinkedIn, X or Instagram posts from teams about finale preparation.
