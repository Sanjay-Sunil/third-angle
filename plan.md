# Third Angle: handover plan (8 Dec 2026 → finale 20 Dec 2026)

Team KKCA, Innodata AI Hackathon 2026 (Hack2Skill), Track 2 "Visual Task Factory".
We were shortlisted as a **Top Performing Team**. Hack2Skill asked for a **deployed link to a working
prototype**, submitted through a Google Form. Its deadline is today, 8 Dec, probably around 9 PM IST, so
treat it as earlier. The finalists then present live in New Delhi on **20 Dec**.

This file tells whoever picks the work up what is done, what was tested (and what wasn't), what is left in
priority order, how to do each task, and the traps we already fell into.

**Contents**
1. Status: what is live
2. Test log: every test so far and its result, plus the gaps
3. Today's schedule (8 Dec)
4. Remaining work: T1 submit · T2 cold start · **U1-U10 evaluator-friendly UX pass** · T3 Innodata panel ·
   T4 finale · T4b UI restyle · T5 optional
5. How to work on it (run, deploy, test checklist)
6. Traps we already fell into
7. Key numbers


## Progress update (8 Dec, about 14:40 IST): read this first

| Task | State |
| --- | --- |
| T1 Submit the form | **Team lead: submit https://thirdangle-study.vercel.app before 16:00.** It's live and tested |
| T2 Cold start | **Done, free option:** `.github/workflows/keepwarm.yml` pings every 10 min, 07:30-23:30 IST, 8-20 Dec. Render Starter ($7) not bought; the account owner decides |
| U1 Start-here guide | Done: 3 steps that tick off, with a closing link to the gallery |
| U2 Plain explanations | Done: "What is this?" intro, plus "?" pop-ups for seed, level, image quality, gates, proof, faults |
| U3 Live pipeline diagram | Done: 6 stages light up during a request; it settles on the real result |
| U4 Waiting with explanations | Done: wake-up bar, rotating tips, a ready-made task to try while waiting; expected time shown for slow tasks; batch progress counter |
| U5 Captions | Done: "What am I looking at?" for all 10 types |
| U7 Verdict card | Done: answer, your guess (with "off by N"), the proof in words, model scores, a takeaway |
| U8 Visual fault test | Partly done: each rejection names its gate and says why. The before/after image pairs are **not built** |
| U9 Friendly errors + Retry | Done for generate, faults and batch |
| T3 Innodata panel | Done: "How a data team would use this" (cost, throughput, adding a skill, export, held-out sets, honest closing-the-loop result) |
| T4 Finale prep | Script and Q&A written: **`docs/FINALE.md`**. Still to do: ask Hack2Skill the slot format, rehearse, record a 60 s screen capture, download the video |
| T4b UI restyle | **Done differently:** the whole site now uses the Artificial Analysis design language (white layout, serif hero, capsule nav, three headline chart cards, pill tabs, vendor colours). The dark "Lab" reference was dropped |
| U6 Picture tiles | Done: 10 square thumbnails with names, single select (keyboard arrows work), 1 row on desktop, 3 per row on phones |
| U10 60-s tour, T5 extras | **Not started** (optional) |

**Full test suite (8 Dec, about 15:00 IST):**
- `python scripts/e2e_live.py` (Playwright against the live site): **51/51 pass.** It covers every tab and
  button, all 10 puzzle types generated live, faults 3/3, a 10/10 batch with the zip, the gallery, the
  leaderboard, every image and link, phone layout, and the server-asleep banner.
- `python scripts/e2e_byok.py` (Playwright, Run-a-model tab with simulated provider replies, against
  `node scripts/dev_server.js`): **32/32.**
- Real keys through the deployed `/api/evaluate`:
  - Anthropic Haiku 4.5 and Opus 5.5 answer correctly. Opus needed the token budget raised from 2000 to
    3500; it had run out before its ANSWER line.
  - Gemini 4 Hydrogen answered, but Google returned many "503 high demand" errors, and Hydrogen often
    runs past the 50 s limit on bolt circles and routing. Each such row is labelled and the run continues.
  - Wrong model name, non-vision model and bad key all give the correct message.
- **Key setup for the next test:** in `.env` (git-ignored) the Gemini key is currently invalid, the Anthropic
  key is stored as `ANTROPIC_API_KEY` (typo; `scripts/byok_live.js` expects `ANTHROPIC_API_KEY`), and
  `GPT_API_KEY` is empty (expected name: `OPENAI_API_KEY`). GPT is untested with a real key.

**Tested live on 8 Dec, after the restyle:** the full flow on the real Vercel + Render servers: generate,
reveal + verdict, glossary, 3/3 faults, guide completes, spot L4, a 10/10 batch, no JS errors. Bad-key handling
on Run-a-model works ("That API key was rejected…"). **Still untested:** a run with a real API key; a
measured cold-start time; Firefox and Safari.

---

## 1. Status: what is live

| Thing | Where | State |
| --- | --- | --- |
| **Prototype link (submit this one)** | https://thirdangle-study.vercel.app | Live and tested end to end |
| Factory API (real pipeline) | https://third-angle-factory.onrender.com (docs: `/api/docs`) | Live; Render free plan, Singapore |
| Repo | https://github.com/Sanjay-Sunil/third-angle (branch `main`) | Everything pushed, including this plan |
| Demo video | https://youtu.be/0AGB5gMMv7U | Final 9:31 cut |
| Research report | `reports/Innodata finale prototype showcase.md` (+ the four source notes in `research_notes/`) | Committed; read it before the finale |

**How the deployed prototype is built**

```
browser ──> thirdangle-study.vercel.app  (static: webstudy/index.html + webstudy/factory.js)
              │  Factory tab: fetch() ──> third-angle-factory.onrender.com  (space/app.py, FastAPI)
              │                              └── imports the real thirdangle/ package (generate, certify, gates)
              ├─ Failure gallery: webstudy/factory_data/gallery.json + gallery/*.png   (static)
              ├─ Leaderboard:     webstudy/metrics_data/summary.json                    (static)
              └─ Run a model:     webstudy/api/evaluate.js (Vercel function, the visitor's own key)
```

- **Both hosts auto-deploy on every push to `main`**: Vercel (root directory `webstudy/`) and Render
  (built from `Dockerfile.api`, health check at `/api/health`).
- **Tabs:** Factory (opens first) · Failure gallery · Leaderboard · Run a model. The header also has a
  "For evaluators" panel that maps each judging criterion to evidence on the page.
- **Factory tab:** pick a family (10), level (1-4), seed and medium (clean, photocopy, phone photo).
  - **Generate:** builds a fresh task on the server, runs gates G1-G3 on it live, and shows the
    certificate, which stays blurred until the visitor reveals the answer.
  - **Try to break it:** injects three faults (wrong answer, swapped image, tampered certificate) and shows
    which gate rejects each one.
  - **Run at scale:** builds a 10- or 40-item set, gates every item, and offers it as a zip.
- **What was verified on 8 Dec:**
  - A headless Chrome session drove the live site: generate, reveal, faults 3/3 rejected, batch 10/10
    passed, zip downloads, gallery shows 15 items, the leaderboard renders, the gallery's "generate one"
    link works.
  - The live server renders byte-identically to local and Docker (count L3 seed 42 → sha `977695c1…`
    everywhere).
- **Speed on the free plan:** typical items take 0.3-2 s; the heaviest L4 items (spot, assembly) take
  15-20 s; a 10-item batch takes about 14 s.

---

## 2. Test log: everything tested so far (8 Dec 2026)

Every row was actually run; the result column is what came back. Re-run the section-5 checklist after
any change.

**A. Factory API, run locally** (`space/app.py` with FastAPI's TestClient and uvicorn)

| Test | Result |
| --- | --- |
| `/api/health` | OK; lists 10 families, 3 media, levels 1-4 |
| `/api/generate`: boltcircle, count, spot, mirror, match, routing at L3 seed 42, clean **and** phone photo | All 12 pass G1-G3; 0.15-1.3 s each |
| Every family at L1 and L4 (generation and gates timed separately) | All 20 pass; slowest is spot L4 (2.4 s generation + 2.35 s gates) |
| `/api/faults` on boltcircle, match, impossible, scale | **3/3 rejected** every time: wrong answer → G2, swapped image → G1, tampered certificate → G3 |
| `/api/batch` (40 items, all families × L1-4, seed 99) | 40/40 passed, 0 duplicates, 15.4 s (about 159 items/min) |
| `/api/download` (seed 99) | 200 OK, 1.07 MB zip |
| `/api/batch` with `levels=2` (10 items) | 10/10 passed; the zip works |
| Bad input (`family=x`, `levels=9`) | HTTP 400 with a clear message |

**B. Docker images**

| Test | Result |
| --- | --- |
| HF-style image (`python:3.11-slim` + cairo + Liberation fonts), count L3 seed 42 | Image sha `977695c1…`, **identical to local** |
| Same image: faults on spot L4 seed 3 | 3/3 rejected |
| `Dockerfile.api` (the Render image), run with `PORT=10000` | Listens on `$PORT`; same sha `977695c1…` |

**C. Live Render API** (https://third-angle-factory.onrender.com)

| Test | Result |
| --- | --- |
| First deploy | `live` after about 80 s of polling |
| Health | OK |
| count L3 seed 42 | sha `977695c1…`: **byte-identical to local and Docker** |
| L2 clean, 8 families | 0.3-1.9 s each |
| L4 phone photo: boltcircle / spot / assembly | 4.3 s / **19.0 s** / **15.9 s** (slow on the free CPU) |
| Faults, routing L3 | 3/3 rejected |
| Batch, 10 items | 10/10 passed, 14.3 s (about 42 items/min) |
| Zip download, 10 items | 200 OK, 335 KB, 12 files, 4.9 s |

**D. Live website, end to end** (headless Chrome driven over DevTools, against the real Vercel and Render)

| Step | Result |
| --- | --- |
| Page loads; factory status | "● Factory online"; the first item auto-generated about 1 s later |
| Reveal | Certified answer shown; the certificate **unblurs only after Reveal** |
| Inject 3 faults | "3 / 3 corrupted copies rejected" in 3 s, with the gate named per row |
| Build a set (10) | 10/10 passed, 0 duplicates, about 65 items/min, 10 thumbnails, zip link built |
| Failure gallery | 15 items render |
| Leaderboard | Charts render |
| Gallery → "Generate a fresh one" | Switches to the Factory, picks that family, generates |
| Screenshots | Desktop (1100 px, dark), mobile (390 px), gallery: layout correct, no sideways scroll |

**E. Frozen data and pipeline**

| Test | Result | File |
| --- | --- | --- |
| Gates on frozen v4 | 200/200 pass (byte-identical in Docker, pixel-identical elsewhere); 594/594 injected faults caught (9 kinds) | `runs/gates_v4.json` |
| Throughput benchmark: 200 items (10 families × 4 levels × 5), generated + fully gated, one laptop core | 144 s, 200/200 passed: **about 83 items/min, 0.72 CPU-s per item** | run on 8 Dec |
| Harbor export of those 200 | 200 task directories (instruction.md, task.toml, environment/, solution/, tests/) | `thirdangle harbor` |

**F. Not tested yet (gaps; close the ones marked ★ before relying on them)**
- ★ **Real cold-start time:** how long the free server takes to wake after 15 minutes idle. Measure it:
  wait 20 minutes, then time `curl -m 120 …/api/health`.
- ★ **The "Run a model" tab with a real API key** after today's changes. Its code was not touched, but
  re-test it once with a cheap model.
- ★ **Light mode** (OS set to light): the new Factory and gallery styles were only checked in dark mode.
- Firefox and Safari (only Chromium was checked); real phones (only a 390 px emulated width).
- **A 40-item batch on the live free server:** expect about 1-2 minutes; check it doesn't time out.
- Two evaluators using it at once: the server queues requests (2 at a time), so the second waits.
- Slow or flaky networks: the page has a 2-minute timeout per request, with error text but no retry
  button yet (see U9).

## 3. Today's schedule (8 Dec)

**Key point: the link never changes.** Every improvement below deploys to the same URL. So **submit the
form early** (T1), then keep improving, merging to `main` only after the section-5 checklist passes on a
Vercel preview.

| Time (IST) | Do | Task |
| --- | --- | --- |
| Now | Submit the form with the live link | T1 |
| +15 min | Decide on cold start: $7 Starter (owner) or the time-limited keep-warm workflow | T2 |
| +2-3 h | Evaluator-friendly UX pass, P0 items first (U1-U5), then P1 | U1-U10 |
| +45 min | "How Innodata would use this" panel | T3 |
| +30 min | Full checklist on the preview (desktop, 390 px, light and dark), then merge to `main` | section 5 |
| Before 21:00 | Final check that the live link works; status line shows "Factory online" | — |
| 9-20 Dec | Finale prep (T4), UI restyle on a branch (T4b) | T4, T4b |

## 4. Remaining work, in priority order

### T1: Submit the Google Form now (the link never changes). Owner: team lead
- Form: https://forms.gle/jzTdUWn6bPRBaW7h9
- Link to submit: **https://thirdangle-study.vercel.app**
- Wake the server first: open the link and wait for "● Factory online", so it is awake when the form's
  checker or an evaluator first opens it.

### T2: Remove the first-visit wait ("cold start"). Do this today
The free Render server sleeps after 15 minutes idle, and the first visitor then waits about a minute. The
page handles it with a countdown and starts on its own afterwards, and the other tabs work without the
server. Still, evaluators may give the link only 30 seconds.

**Pick one option:**
- **Option A, the most reliable (costs money; the account owner must agree):** upgrade the service to
  Render **Starter, $7/month**. It never sleeps and has about 5× the CPU. Dashboard →
  `third-angle-factory` → Settings → Instance type → Starter. Downgrade after 20 Dec.
- **Option B, free:** a scheduled ping that keeps the server awake **only during evaluation hours**.
  - ⚠️ The Render workspace has **three free services** (`third-angle-factory`, `AIC`, `user-matching`)
    sharing **750 free instance-hours a month**. A 24/7 ping uses about 744 hours, so all three would be
    **suspended**. Keep the ping to about 08:00-23:00 IST, 8-20 Dec: roughly 200 hours.
  - Add `.github/workflows/keepwarm.yml`:
    ```yaml
    name: keep factory warm
    on:
      schedule:
        - cron: "*/10 2-17 8-20 12 *"   # every 10 min, 07:30-23:30 IST (02:00-17:59 UTC), 8-20 Dec
      workflow_dispatch:
    jobs:
      ping:
        runs-on: ubuntu-latest
        steps:
          - run: curl -fsS -m 90 https://third-angle-factory.onrender.com/api/health || true
    ```
  - Caveat: GitHub can delay scheduled runs by 5-20 minutes under load, so the server may still sleep
    now and then. Option A is the only guarantee.
- **Done when:** opening the site at a random time during the day shows "Factory online" within
  about 5 s.

### U1-U10: Evaluator-friendly UX pass. Today, before the final check
**Goal:** someone who has never heard of orthographic drawings, CP-SAT or "gates" opens the link and, within
60 seconds and without reading a manual, understands **what the factory does, why its answers can be
trusted, and where AI models fail**. Every wait should teach them something.

**Principles:**
- **One obvious next step at a time.**
- **Plain words first, technical words second.** E.g. "proof", with "certificate" in small text.
- **Show, don't tell:** diagrams that light up as things happen.
- **Never a blank wait:** always a progress stage plus a one-line explanation.
- **Advanced controls are optional:** sensible defaults, power options folded away.

**Where:** `webstudy/index.html` (markup and CSS) and `webstudy/factory.js` (behaviour). Keep the
existing element ids (see T4b constraints). Work on a branch and check on the Vercel preview.

Priority **P0 = must do before the final check today**, **P1 = should do today**, **P2 = before the
finale**.

---

**U1 (P0): a "Start here" guide with three steps that tick off** (about 30 min)
A slim strip at the top of the Factory tab:
```
 START HERE   ① Generate a task  ──>  ② Guess, then reveal the proof  ──>  ③ Try to break it
              ✓ done                    ○                                    ○
```
- Each step ticks (✓) when the visitor does it. Clicking a step scrolls to its card and pulses that card
  for about 1 s.
- After step ③, show a closing line: "That's the factory. Now see where frontier models fail →
  (Failure gallery)".
- Keep the state in memory only (no storage needed).

**U2 (P0): explain every technical term in place** (about 30 min)
- Put a small "?" next to: *seed, difficulty level, medium, certificate, gate G1/G2/G3, CP-SAT, pixel
  recount, fault injection, calibration, confidence interval*. Clicking it opens a two-line plain
  explanation inline (`<details>` works; no library needed).
- Plain-language copy to use:
  - **Seed:** "A number that fixes the random choices. Same seed → exactly the same drawing and answer,
    byte for byte. That's how anyone can re-check our work."
  - **Certificate:** "The proof. Two independent ways of computing the answer that must agree, e.g. the
    count the generator drew vs a recount from the pixels."
  - **Gates:** "Automatic checks every task must pass before it can be used. G1: the image is the one we
    recorded. G2: rebuilding from the seed gives the identical image and answer. G3: the proof holds."
  - **Medium:** "The same drawing as a clean CAD export, a photocopy, or a phone photo. Models get worse
    as the image degrades; humans barely notice."
  - **CP-SAT:** "A constraint solver (Google OR-Tools). It proves no other answer fits the drawing."
- Also add a one-paragraph **"What is this?"** above the guide, for non-engineers: "Engineering drawings
  show a 3D part as flat views. Reading them needs counting, mental rotation and spotting mirror images.
  This factory creates unlimited new drawing puzzles, proves each answer with maths (not with AI), and
  tests whether AI models can read them."

**U3 (P0): a live pipeline diagram that doubles as the progress indicator** (about 45 min)
Replace the static "seed → geometry → …" chips with an inline-SVG diagram whose stages light up during a
request:
```
  [ seed 54889 ] ─> [ build geometry ] ─> [ render drawing ] ─> [ prove answer ] ─> [ gates G1 G2 G3 ] ─> ✓ certified
       ●                  ●                     ◐                    ○                    ○
```
- The API returns only at the end, so drive the stages with a client-side timer based on that family's
  typical time (table below). Snap all stages to ✓ (or ✗) when the response arrives; never claim a stage
  finished before the response.
- Under the diagram, one line saying what the current stage means, e.g. "Rendering: drawing the flange
  with the same font and renderer every time, so the image is reproducible."

**U4 (P0): waiting time with explanations** (about 45 min)
- **Cold start (server asleep):**
  - Replace the bare countdown with a progress bar sized to the measured wake time (measure it first; see
    test gap F★). Label: "Waking the free server (about N s). Meanwhile, here's a real certified item"
    and show a **pre-generated item from `factory_data/gallery.json`**, so the visitor can already guess
    and reveal while waiting.
  - Rotate one "while you wait" card every 6 s, each explaining one idea (seed, proof, gates, why models
    fail, the degradation dial) with a small icon.
  - When the server wakes: "Factory online. Generate your own →", without throwing away what they were
    looking at.
- **Per request:** staged messages timed to typical durations. Measured on the live free server:

  | Family / level | Typical time | Message while waiting |
  | --- | --- | --- |
  | most families, L1-L2 | 0.3-2 s | (stages flash by) |
  | boltcircle L4, phone photo | about 4 s | "Re-photographing the drawing: adding blur, skew and JPEG noise like a real phone photo" |
  | **spot L4** | **15-20 s** | "Rendering two complete three-view drawings and comparing every view pixel by pixel to prove exactly one differs" |
  | **assembly L4** | **about 16 s** | "Exhaustively trying every rotation of every piece to prove exactly one fits" |
  | batch, 10 items | about 14 s | a counter "item 3 / 10 …" (estimated) plus "every item is generated and gated, none skipped" |
  | batch, 40 items | about 1-2 min | same, plus "you can keep exploring other tabs; this runs on the server" |
- Show the expected time **before** the click on slow combinations: "(L4 takes ~15-20 s on the free
  server)" next to the Generate button when spot or assembly L4 is selected.

**U5 (P0): "What am I looking at?" captions per family** (about 20 min)
Under each drawing, one sentence of plain guidance and what makes it hard:
- Bolt circle: "Count the small holes on the named ring. Hard for AI: large counts pull models toward
  round numbers (70, 80)."
- Pipe routing: "Follow the pipe from the named inlet to its outlet. Hard for AI: long paths with many
  crossings."
- Spot the error: "One view in drawing 2 was copied wrong. Which one?"
- Scale: "The drawing is to scale; one length is given. Measure the '?' by proportion."
- Impossible figure: "Could these floating cubes exist in 3D, given which cube is drawn on top?"
- Mirror: "Is B the same part rotated, or its mirror image?"
- Match: "Which 3D picture matches the three flat views?"
- Count: "How many cubes does the part have? Hidden cubes count."
- Section: "Which picture is the slice along the line A-A?"
- Assembly: "Which piece completes the block?"

**U6 (P1): simpler controls, with visual family tiles** (about 45 min)
- Replace the family dropdown with a **grid of 10 tiles**, each with a small thumbnail (reuse one image
  per family from `factory_data/gallery/` or pre-render 10 small PNGs into `webstudy/factory_data/tiles/`)
  and a 3-word label.
- **Simple mode by default:** tiles plus one big **Generate** button. Level, seed and medium sit under
  "More options ▾" (defaults L2, random seed, clean).
- Show a **difficulty hint** on each tile from the frozen results, e.g. "Gemini 1/40". It makes the
  "AI fails here" story visible before any click.

**U7 (P1): a clear verdict after Reveal** (about 20 min)
After Reveal, a short result card:
```
 Certified answer: 73        You said: 70  ✗ (off by 3)
 Proof: generator placed 73 · pixel recount found 73 · they agree ✓
 On items like this: Gemini 1/40 · GPT-6 Luna 3/40 · Claude Opus 30/40
 → "Most models guess a round number here. Count again: the proof doesn't guess."
```
- Show "off by N" only for integer answers.
- Build the proof line from the certificate fields, with one template per family; the CERT_WHY map in
  `factory.js` already holds the wording.

**U8 (P1): make the fault test visual** (about 30 min)
- For each of the three corruptions, show a small **before → after** pair. Wrong answer key: "73 → 74".
  Swapped image: two thumbnails. Tampered proof: the field and its value change.
- Then a red **"REJECTED by G2"** stamp, with one line on why that gate catches it.
- End with: "A bad task can't sneak into the dataset. Across the frozen v4 set: 594/594 caught."
- The `/api/faults` response already has `change` and `by`. For the swapped-image thumbnail, call
  `/api/generate` again with `seed+1` (same family, level and medium) to get the image that was swapped in.

**U9 (P1): friendly errors and retry** (about 20 min)
- Every error gets a plain sentence plus a **Retry** button: "The server took too long (free hosting).
  Retry, or explore the gallery meanwhile."
- On a timeout, re-run the wake-up check automatically before retrying.

**U10 (P2): a "60-second tour" button** (about 1 h)
- One button runs the whole story by itself: generate → highlight the drawing → reveal → highlight the
  proof → inject faults → jump to one gallery item → highlight the model answers.
- Each step gets a caption bubble and a Next button.
- Useful at the finale too, as a fallback demo that clicks through on its own.

**Accessibility and polish (do alongside U1-U9):**
- Alt text on every drawing ("Generated engineering drawing: bolt circle, level 2").
- Every control reachable by keyboard; visible focus outline; tap targets at least 40 px.
- Contrast checked in **both light and dark** mode (test gap F★).

**Done when:**
- A teammate who has not seen the site (or a friend outside engineering) opens the preview and completes
  ①②③ in under 2 minutes without help.
- They can explain in one sentence what a certificate is.
- Every wait of 2 s or more shows a stage plus an explanation.
- The section-5 checklist passes at desktop and 390 px, in light and dark.

### T3: Add a "How Innodata would use this" panel. Before 20 Dec, ideally today
**Why:** Innodata sells training data and model evaluation to frontier labs. Its jury will judge us as a
data business would. The research found it presents its own products as: measure the gap → generate
data → show a before/after number → scale. Its AI Cyber Training Suite is the template: verification
described step by step, 18.4% → 41.2%, called "first stage".

**Where:** a new card at the end of the Factory view in `webstudy/index.html`, after the "03 — Run the
factory at scale" card, before `</div><!-- /view-factory -->`. Reuse the existing classes
(`card`, `statrow`/`stattile`, `table`, `muted`, `note`). No API change is needed.

**Content (every number below has been checked; keep the wording honest):**

| Topic | What to say | Source |
| --- | --- | --- |
| Cost per certified item | **$0 model spend**: no model is called to make or check an item. About **0.72 CPU-seconds per item**, including the full gate rebuild | Benchmark on 8 Dec: 200 items built and fully gated in 144 s on one laptop core, 200/200 passed |
| Throughput | About **83 certified items/min per CPU core**, generation plus every gate. It scales linearly with cores, since every item is independent and seeded. The live free server does about 40-65/min | Same benchmark; live batch timing |
| Cost of evaluating models | The whole project used **$25.40 across 1,188 uncached model calls (about $0.021 per call)**, every call checked for tool use | `docs/TECHNICAL.md` line 96 |
| Adding a new family / domain | One Python module in `thirdangle/families/` (existing ones are 65-228 lines). It has a `make(seed, level, out_dir, idx)` that draws the image and returns an `Item` with its certificate. Then add one G3 branch in `thirdangle/gates.py::check_item` and register the family in `thirdangle/generate.py` (`FAMILIES`, `SIMPLE`) | Code |
| Export formats | `items.jsonl` + PNGs + `manifest.sha256` (zip from the Factory tab or `/api/download`). **Harbor task directories** come from `thirdangle harbor --data <set> --out <dir>` (verified on 8 Dec: 200 tasks exported). The JSONL loads directly as a Hugging Face dataset | Code; tested |
| Keeping test items out of training data | Items are made **fresh from a seed on every run**; keep the seeds private and the held-out set never exists until you build it. `manifest.sha256` proves which exact images were used. Say "freshly generated per run", **not** "contamination-free" | Research recommendation |
| Human check | The hosted human quiz/study (`/quiz`) gives a human baseline on the v2 certified items | `webstudy/quiz.html` |
| Closing the loop (honest) | We tested whether generated worked examples fix the failure. On bolt circles, GPT-6 Luna stayed at 2/24 and Gemini went from 1/24 to 3/24, inside the noise. Both partly copied the examples' numbers. So: **the factory finds the gap and makes the data; showing a training gain is the next stage (fine-tuning, which we could not run)**. Do not invent a before/after number | README "Closing the loop" |

**Done when:** the card renders in light, dark and mobile widths (390 px); `git push`; the live site
shows it.

### T4: Prepare the 20 Dec finale
1. **Ask the Hack2Skill contact** for the slot length, the Q&A length, the jury make-up and the AV setup.
   This is not public. Search summaries suggest 5-7 minute pitch slots plus Q&A, unconfirmed.
2. **Script a 6-minute evidence walk**, with 3- and 10-minute cuts. Rehearse it with a timer.
   1. Hook, 30 s: "Gemini counts bolt holes right 1 time in 40, and was 80%+ sure on almost every wrong
      answer." Show a gallery item.
   2. Live factory, 2 min: a new seed → drawing → gates pass → reveal the certificate → "Try to break it",
      3/3 rejected. (Implementation plus Validity are 50% of the score.)
   3. Variation, 45 s: switch families and levels, flip to phone photo; "40-item set in one click".
   4. Failure gallery plus leaderboard, 1 min: vendors fail differently; the calibration chart.
   5. Honesty beat, 45 s: we caught Gemini's CLI writing Python with tools "off" and excluded those calls;
      the coaching experiment did not help, and we report that.
   6. Innodata fit, 45 s: the T3 panel (cost, throughput, adding a family, Harbor/JSONL export).
3. **Backups:** run the demo offline from Docker (`docker build -t thirdangle . && docker run --rm thirdangle`),
   keep the YouTube video downloaded locally, and record a 60-second screen capture of the live Factory
   flow in case the venue wifi fails.
4. **Q&A prep, with one-line answers ready:**
   - cost per item and throughput (T3);
   - how to add a new domain (T3);
   - how test items stay out of training data (T3);
   - what breaks first at scale (the free server CPU, not the method; items are independent and
     parallelise);
   - why trust the answers (two independent derivations plus gates plus fault injection);
   - why engineering drawings (physical AI and industrial customers; Innodata's new CEO, Rahul Singhal,
     is pushing agents, RL and embodied intelligence);
   - how this differs from Blindspot and other solver-plus-gates entries (frontier models with tool use
     checked, byte-identical rebuilds, the human study, calibration).

### T4b: Restyle the site to match the UI inspiration. Before 20 Dec, after T1-T3
**Reference:** `plan_assets/ui_inspiration.png`, a dark "Lab." product page: an italic-serif hero, a
two-column grid of feature cards, each card a framed preview panel with a white CTA button.

**Why:** the research found that commercial eval vendors (Scale, Vals, Surge, Snorkel) present their
benchmarks as products, not dashboards; the reference screenshot is a product page of that kind. A product look helps the "could Innodata use or sell this" impression at
the finale. The *content* must stay the same: proof first, live factory first.

**Safety rule:** do this on a branch (`git switch -c ui-refresh`) and check it on the **Vercel preview URL**
that every branch push gets. Merge to `main` only after the section-5 test checklist passes on the
preview. Evaluators may open the live link at any time between now and 20 Dec, so never leave `main`
half-restyled.

**Visual spec, taken from the reference:**

| Element | Reference look | Apply to Third Angle |
| --- | --- | --- |
| Page | Near-black background (`#0d0d0d`-`#121212`); content in one large rounded panel (~16 px radius) on a slightly lighter surround | Make dark the default theme. Keep a light variant only if it's cheap; otherwise drop it |
| Hero | Centered **serif** headline with the brand word in *italic* ("*Lab.* Post-train your own self improving agents"); thin weight, big size | "*Third Angle.* Engineering-drawing tasks that prove their own answers". Font: Instrument Serif, Newsreader or Fraunces (Google Fonts) |
| Buttons | Small **uppercase monospace** labels with "→". Primary is white with black text; secondary is dark with a 1 px light border; ~4 px radius | Hero CTAs: `GENERATE A TASK →` (scrolls to the Factory) and `WATCH THE DEMO` (YouTube). Every card gets one primary CTA |
| Feature cards | 2-column grid; each card has a subtle top-light gradient, a 1 px `rgba(255,255,255,.08)` border and ~12 px radius. Inside sits an inset "screen" panel (darker, faint grain or grid), then a serif title with one *italic* word, a small grey paragraph and a CTA | Four cards replace the tab bar: ***Live* Factory**, ***Failure* gallery**, ***Model* leaderboard**, ***Your* model**. Each preview panel shows a real mini-view: the latest generated drawing, one gallery item, the overall-accuracy bars, the provider picker |
| Loop diagram | A diamond with four nodes (INIT, DEVELOP, EVAL, PUSH), each labelled with its CLI command in green monospace (`$ prime env init`) | Our pipeline as the same diamond: **GENERATE** `$ thirdangle generate`, **CERTIFY** `CP-SAT / pixel recount`, **GATE** `$ python -m thirdangle.gates`, **EVAL** `$ thirdangle eval`, with **EXPORT** `$ thirdangle harbor` as an optional fifth label. Use inline SVG (it fits the "factory" card) |
| Card copy | Short sentences with inline running numbers ("11. Built on the open-source Verifiers library. 12. One CLI loop…") | Use it for proof points: "1. Answers derived from geometry, never from a model. 2. Re-derived by an independent solver. 3. 594/594 injected faults caught. 4. 200 items × 3 frontier models." (numbers from section 7 only) |
| Colour | Almost monochrome; colour only for small accents (green CLI text) | Keep it monochrome. Colour only for PASS green, FAIL/accent orange-red and the three model colours in charts |

**Layout plan:**
1. A hero with the two CTAs, and under it the "For evaluators" criteria table as a slim collapsible bar.
2. A 2×2 card grid (tabs become cards). Clicking a card's CTA opens the full section underneath, so the
   existing views keep working; or the sections simply stack below the grid with anchor links.
3. The full Factory section (01 Generate / 02 Break it / 03 Scale) restyled into the same card language:
   inset dark panels, mono uppercase buttons.
4. The T3 "How Innodata would use this" panel as a full-width card in the same style.
5. A footer with the repo, video, API docs and quiz links.

**Constraints, so nothing breaks:**
- **Keep every element `id` that `webstudy/factory.js` and the inline script use** (`f-family`, `f-gen`,
  `f-out`, `f-cert`, `b-run`, `g-list`, `chart-overall`, ...). Restyle the CSS and wrappers; don't rename
  hooks.
- **Keep the behaviours:** the certificate blurred until Reveal; the wake-up countdown; deep links
  (`#factory?family=…`, `#gallery`, `#board`, `#byok`) still open the right section.
- **Mobile:** the 2×2 grid collapses to 1 column below ~760 px, keeps a 16 px side gutter, and nothing
  scrolls sideways at 390 px.
- **Charts:** readable on the dark background (axis and label colours come from CSS variables in
  `index.html`).
- **Keep it plain:** no new JS frameworks. The site is static HTML, CSS and vanilla JS on Vercel.

**Done when:** the preview passes the section-5 checklist at desktop and at 390 px, a screenshot sits
next to `plan_assets/ui_inspiration.png` and reads as the same family, and the branch is merged to
`main`.
- Estimate: 3-4 hours.

### T5: Optional, if time allows
- Publish a frozen copy of v4 as a Hugging Face **dataset** (static repos are free; only Docker/Gradio
  Spaces need PRO).
- Give the benchmark a product-style name on the site (the vendors all do).
- Check LinkedIn (logged in) for posts by other finalists before 20 Dec.

---

## 5. How to work on it

**Run everything locally**
```bash
pip install -e ".[dev]" fastapi "uvicorn[standard]"
PYTHONPATH=.:space python -m uvicorn app:app --app-dir space --port 7860      # the API
(cd webstudy && python -m http.server 8765)                                   # the site
# open http://localhost:8765/index.html?api=http://localhost:7860   (?api= points the page at a local API)
```

**Deploy:** commit and `git push origin main`. Vercel and Render both rebuild automatically; Render takes
about 2-8 minutes.
- Don't run `vercel deploy` from `webstudy/`: the project's root directory is already `webstudy`, so it
  fails.

**Render access:** install the CLI (`render-oss/cli` GitHub release), run `render login`, then
`render workspace set` (My Workspace). Service id: `srv-dcbr54gm7kps73d6iicg`. Logs: `render logs`, or
the dashboard.

**Regenerate the static tab data** (only after new model runs):
`python scripts/build_factory_data.py` writes `webstudy/factory_data/` from `runs/v4.jsonl`, `runs/v2.jsonl`
and `runs/v3.jsonl` plus `data/v4`.

**Manual test checklist before any demo:**
- [ ] Site loads; the status line reads "● Factory online"
- [ ] Generate works on 3 different families; gates show 3× PASS; the certificate is blurred until Reveal
- [ ] "Inject 3 faults": 3/3 rejected
- [ ] "Build a fresh certified set" (10 items): 10/10 passed; the zip downloads and contains `items.jsonl`
- [ ] Failure gallery shows 15 items; the leaderboard charts render
- [ ] Phone width (390 px) looks right, with no sideways scroll
- [ ] Light mode **and** dark mode are both readable (switch the OS theme)
- [ ] After U1-U9: the guide's steps ①②③ tick off; "?" explanations open; the pipeline diagram animates
      during a request; a slow item (spot L4) shows its expected time and waiting message; an error shows
      Retry
- [ ] Cold start: after 20+ min idle, the page shows the wake-up explainer and a pre-made item, then
      "Factory online"
- [ ] "Run a model" tab: one run with a cheap vision model and a real key returns scored rows

---

## 6. Traps we already fell into

- **Hugging Face Docker Spaces now need a paid PRO plan.** That's why the API runs on Render. (`space/` keeps
  only `app.py`; the Docker image is `Dockerfile.api` at the repo root.)
- **The Render CLI cannot set a Dockerfile path**, so the service was created through the Render REST API.
  It already exists; don't recreate it.
- **The Render free tier is a fraction of a CPU.** Keep the batch default at 10 items. Don't make
  40/80-item batches the default.
- **Three free Render services share 750 hours a month.** See T2 before adding any keep-warm.
- **Never report agy/codex (Gemini/GPT) numbers without the tool-use check.** Gemini's v2/v3 runs predate
  the check and are left out of the site on purpose.
- **Never quote a model result we did not record.** Every number on the site comes from files in `runs/`.
- `pkill -f <pattern>` in a shell can kill its own shell if the pattern appears in the command line; use
  PIDs instead.

## 7. Key numbers (all from repo files)

| Fact | Value | File |
| --- | --- | --- |
| v4 accuracy, 200 items | Opus 5.5 146 · GPT-6 Luna 84 · Gemini 4 Hydrogen 73 | `runs/v4.jsonl`, `webstudy/metrics_data/summary.json` |
| Bolt circle | Gemini 1/40 · Luna 3/40 · Opus 30/40 | same |
| Overconfidence | 130 of 297 wrong answers at 80%+ confidence | README |
| Gates on frozen v4 | 200/200 rebuilds pass (byte-identical in Docker); 594/594 injected faults caught (9 kinds) | `runs/gates_v4.json` |
| Degradation dial (Luna) | 45% clean → 25% photocopy → 15% phone photo | `runs/v4m.jsonl` |
| Total model spend | $25.40 / 1,188 uncached calls | `docs/TECHNICAL.md` |
| Factory throughput | ~83 certified items/min/core; 0.72 CPU-s/item | Benchmark, 8 Dec |
