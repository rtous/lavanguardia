# PROGRESS

## 2026-11-24 — Session 1: setup + literature review
**Done**
- Created `CLAUDE.md` (goals, ground rules, layout) and `docs/literature_review.md` (cases + methods).
- Reviewed precedents. The key one is **GEMA v. OpenAI (Munich, 11 Nov 2025)**: memorization = reproduction, and the TDM exception was rejected.
  Also reviewed NYT v. OpenAI (Exhibit J regurgitation), Bartz v. Anthropic, Kadrey v. Meta, and Getty v. Stability.
- Decision: **no paywall circumvention or "hacking" of the archive**, because it risks inadmissibility and liability. Legal sources instead.
- Found that **lavanguardia.com articles are in Common Crawl** (checked CC-MAIN-2019-09 and 2023-14), so we can start with
  real La Vanguardia text now, legally, without waiting for the licensed corpus.
- Current robots.txt blocks GPTBot/ClaudeBot/CCBot/Bytespider, and `llms.txt` has a legal block.

**Candidate methods (shortlist, ranked for court use)**
1. **M1 Verbatim continuation**: prefix → continuation, scored with longest common substring / ROUGE-L. This mirrors GEMA and NYT Exhibit J. Primary method.
2. **M2 DE-COP multiple choice**: verbatim passage vs. paraphrases, with a statistical test against 25% chance and against post-cutoff controls.
3. **M3 Cloze of exclusive details**: quotes, names and figures unique to an article (interviews, scoops).
4. **M4 Retrieval/RAG test**: browsing-enabled products with paywalled articles. Tests current use, as a separate claim.
5. **M5 Logprob methods** (Min-K%++, dataset inference): only for models exposing logprobs, or open-weight
   models as a calibration sanity check.
6. **M6 Copyright traps**: recommend to La Vanguardia **now** for future articles. It gives the strongest future evidence.
Supporting facts: Common Crawl presence by date, and robots.txt opt-out history from the Wayback Machine.

**Next steps**
- [ ] Get the Wayback Machine history of lavanguardia.com/robots.txt to date the AI opt-out.
- [ ] Use the Common Crawl index to build a sample (~200–500) of La Vanguardia articles with known crawl dates and pre-cutoff
      publication dates, plus post-cutoff controls (same sections). Store WARC offsets for provenance.
- [ ] Set up `src/` with provider clients (OpenAI, Anthropic, Google, Mistral…) and the evidence logger (JSONL + SHA-256).
- [ ] Pilot M1 + M2 on ~50 articles × 3 models. Compare with a known-memorized proxy (e.g., NYT examples) to calibrate.
- [ ] Decide with the user/legal team which models and jurisdictions matter most (needed for the cutoff dates).

**Answers from the user (session 1)**
- Acting **for Grupo Godó**, so the corpus and traps are possible later.
- Targets: all main providers. **Start with the ones with the fewest barriers.**
- Current phase is a **viability assessment**. Court formalities come later, if it is viable.

## 2026-11-24 — Session 1b: data pipeline + robots.txt history
**Done**
- `.venv` (requests, warcio, trafilatura). `data/` is gitignored.
- `src/cc_fetch.py`: pulls La Vanguardia articles from the Common Crawl index, with WARC provenance and SHA-256.
  Pilot: 10 articles (internacional, 2022) from CC-MAIN-2023-14 → `data/cc/CC-MAIN-2023-14.jsonl`. **Full body text
  is present**, including signed correspondent pieces. The Common Crawl index server gives frequent 503s, and the retry handles it.
- `src/robots_history.py` + `results/robots_wayback_snapshots.json`. Findings (details in docs/literature_review.md §3):
  AI bots were blocked only from /peliculas-series/ and /libros/ from 2024-04-25; the **full block of GPTBot/ClaudeBot/CCBot/Bytespider started 2026-03-17**.
  Article pages had no TDM meta tags. The legal angle is to be discussed with counsel. It strengthens the case for memorization-based evidence.
- No API keys are present on the machine (checked env).

**Provider priority (fewest barriers first)**
1. **Open-weight models from commercial providers** (Meta Llama 3.x, Mistral, Qwen, DeepSeek, Gemma) run locally (M3 16GB:
   7–8B quantized) or via hosted APIs. They have full logprobs and no regurgitation filters. They are good for calibrating all methods, and they are
   commercial AI in their own right (Meta AI, Le Chat run on them).
2. **OpenAI API**: logprobs on non-reasoning models (gpt-4o, gpt-4.1), older models are still callable, Common Crawl is documented in GPT-3.
3. **Mistral API, DeepSeek API** (weak output filters).
4. **Gemini, Claude** (no logprobs on Claude, stronger anti-regurgitation filters), so black-box methods only.
- A single **OpenRouter** key covers most of these, which is the simplest start.

**Next steps**
- [ ] Get API keys from the user (OpenRouter and/or OpenAI) into `.env`.
- [ ] Scale cc_fetch to ~300 pre-cutoff articles from several crawls/sections (favor high-circulation and opinion pieces, which are copied
      more widely and memorized more), plus ~300 post-cutoff controls (2026 articles, fetched from Common Crawl 2026 crawls or the Godó corpus).
- [ ] Build `src/probe.py` (provider-agnostic client + JSONL evidence log) and `src/m1_continuation.py`, `src/m2_decop.py`.
- [ ] Pilot local open-weight model (Ollama/llama.cpp) with Min-K%++ and M1 as a free sanity check.

## 2026-11-24 — Session 1c: informal self-test (Claude Opus 5.5, in-session)
- M1 (verbatim continuation) on 4 unseen 2022 internacional articles, 50-word prefix → `evidence/self_pilot/continuations.json`.
- **Result: negative for verbatim recall.** Longest common run was 1–4 words, with 0% 5-gram overlap. The model knew the *facts*
  (Mazars dropping Trump, Russia's recognition of Donetsk/Lugansk) but not the *wording*.
- The 4-word match ("hasta la firma de") came from article 8, which reads like agency copy (EFE/Europa Press).
- Not usable as evidence: no API log, informal, small n. Same model via the Anthropic API would be the proper version.
- **Lessons:**
  1. Ordinary news articles are rarely memorized verbatim by frontier models. M1 will only work on **highly duplicated** pieces
     (famous columns and interviews, widely reposted texts), so select articles for that.
  2. **Knowing the facts is not evidence**, because they appear in many sources. We need wording-level signals: DE-COP (M2) and logprob
     methods (M5) are more sensitive than M1.
  3. **Exclude agency wire copy** (EFE, Europa Press, Reuters…), since it appears in many outlets. Use signed, exclusive La Vanguardia content.
  4. cc_fetch needs a **language/quality filter**: one lavanguardia.com URL in Common Crawl contained a Japanese spam page.

## 2026-11-24 — Session 2: first real experiments (Anthropic API + local models)
**Setup**
- Anthropic API via the `ant auth login` profile (no key in `.env` needed). Models available include the Claude 4.5 family:
  Sonnet 4.5 (training data to Jul 2025, **retires 2026-11-30**), Haiku 4.5 (Jul 2025), Opus 4.5 (Aug 2025).
  The 5.x models have Jun 2026 cutoffs, so there are no clean controls for them yet (we'd need articles from after Jun 2026, i.e. the Godó corpus).
- Since API version 2026-10-21, `temperature` is rejected, so outputs are not deterministic. This is noted in the logs.
- `src/probe.py`: every call is logged to `evidence/<exp>/calls.jsonl` with request id, model, full request/response and SHA-256.
- `src/cc_fetch.py` v2: per-year index queries, filters for language, byline, agency copy and length, and round-robin sampling across months.
  `src/collect.sh members|controls`. **Data: 695 members (published 2020-01..2023-02, crawls 2022-33/2023-14/2023-50)
  and 448 controls (published 2025-09..2026-03, crawls 2025-51..2026-12)**, all signed, non-agency, Spanish.
- Confirmed: CC-MAIN-2026-12 (Mar 2026) has La Vanguardia captures and CC-MAIN-2026-17 has **none**, so CCBot obeyed the 2026-03-17 block.
- Cost so far: about **$18** for 6,220 API calls.

**Results (pilot: 60 members + 60 controls for API tests, all 1,143 articles for logprobs)**

| Test | Model | Members | Controls | Verdict |
|---|---|---|---|---|
| M1 continuation (60-word prefix, neutral prompt) | Opus 4.5 | median LCS 3 words, max 9 | median 3, max 9 | no signal |
| M1 | Sonnet 4.5 | median 3, max 10 | median 3, max 7 | no signal |
| M2 DE-COP 4-choice, full paraphrases | Opus 4.5 | 86.7% | 80.8% | n.s. (p=0.15) |
| M2 | Sonnet 4.5 | 72.5% | 73.3% | no signal |
| M2 | Haiku 4.5 | 41.2% | 34.2% | weak, n.s. (p=0.09) |
| M2 4-choice, minimal edits | all | 78–94% | 85–97% | **invalid design** (see below) |
| M2b pairwise, minimal edits (chance 50%) | Opus 4.5 | 74.4% | 82.2% | no signal |
| M2b | Sonnet 4.5 | 71.1% | 73.2% | no signal |
| M5 Min-K% (logprobs), raw | Qwen2.5-7B (local) | | | AUC 0.560 [0.525,0.597], p=3e-4 |
| M5 Min-K%, drift baseline | GPT-2-spanish (data 2018, has seen neither set) | | | AUC 0.533, p=0.03 |
| M5 Min-K%, reference-calibrated (Qwen − GPT-2) | | | | AUC 0.534 [0.499,0.569], p=0.025 (loss: 0.542, p=0.008) |

**Interpretation / lessons**
1. **No evidence that the Claude 4.5 models memorized randomly sampled La Vanguardia articles.** Verbatim continuation finds
   at most about 10 common words, which are generic phrases, on both members and controls.
2. **DE-COP-style tests are confounded with frontier models.** They pick the human original well above chance *even on
   unseen controls*, because they detect LLM-written paraphrases. Only the member-vs-control *difference* is evidence.
   A 4-choice test with minimal edits is **invalid**: the original is the consensus of the 3 variants, so it can be found by majority vote.
   The pairwise version fixes that, but the edits are still detectable.
3. **Logprob methods on an open-weight model give a weak but real-looking signal.** Qwen2.5-7B finds pre-2024 La Vanguardia text more
   predictable. Part of it is temporal drift, as the 2018-data baseline shows a smaller gap. After calibration a small residual remains
   (AUC ≈0.53–0.54, p≈0.01–0.03). That is weak per article, but dataset-level aggregation over thousands of articles (Maini et al.) could
   make it significant. It does not yet tell a judge anything.
4. **Viability so far:** demonstrating *training* use on *ordinary* articles is hard with today's frontier models. Paths
   that could still work:
   a. **Highly duplicated content** (La Contra interviews, star columnists, editorials and viral pieces that are copied across the web).
      Memorization grows with the number of duplicates (Carlini 2023). This is the GEMA analogue.
   b. **Dataset inference with large N** (the Godó corpus) on open-weight and logprob-exposing models (OpenAI gpt-4.1 / 4o).
   c. **Retrieval / current use** (ChatGPT search, Perplexity, Claude with web search): does the product fetch and reproduce
      paywalled La Vanguardia text? This is legally distinct but probably the easiest to show convincingly.
   d. **Copyright traps** in future articles.

**Next steps**
- [ ] Build a "high-duplication" sample (La Contra, top columnists, editorials) and rerun M1 and M2b on the Claude 4.5 models (Sonnet 4.5 retires 2026-11-30, so do this first).
- [ ] Get an OpenAI key: gpt-4.1/4o logprobs allow M5 on a commercial frontier model, and GPT-3-era models were documented as trained on Common Crawl.
- [ ] Retrieval test (M4) design: web-search-enabled products and paywalled articles.
- [ ] Implement dataset inference (aggregate several MIA features, t-test) on Qwen and others.
- [ ] Commit code and docs (ask the user first). `data/` stays out of git; decide whether `evidence/` goes in git (good for custody, but it contains article text).

## 2026-11-24 — Session 3: paper draft, Gemini, La Contra
**Done**
- `paper/`: research-paper-style draft (`paper.tex` → `paper.pdf`, figures from `paper/make_figures.py`). Covers sessions 1–2.
- **Gemini**: key stored in `.env` (gitignored). `probe.py` supports `gemini-*` (google-genai, v1beta, temperature 0, logged like Anthropic).
  - Gemini 2.5 models: "no longer available to new users". Pro models give 429 (free-tier key, no billing).
  - **Logprobs are not enabled** for any accessible Gemini model ("Logprobs is not enabled for this model"), so only black-box tests are possible.
  - Usable: `gemini-3.1-flash-lite` (knowledge cutoff Jan 2025, so our controls are valid) and `gemini-3-flash-preview`
    (Gemini 3 family, cutoff Jan 2025, but its free-tier daily quota is very small).
  - M1 on gemini-3.1-flash-lite (60+60): members median LCS 3, max 7; controls median 3, max 11 (a generic "la gran triunfadora
    de la 31ª edición de los premios Forqué"). **No signal.**
  - M2b pairwise on flash-lite: running (slow, rate-limited); results in `results/m2b_pairwise_gemini-3.1-flash-lite.jsonl`.
- **High-duplication sample: La Contra** (`src/collect_lacontra.sh`): 212 members (2011–2023) and 41 controls (2025-09..2026-03).
  Few controls exist because 2025–26 crawls have few La Contra captures. For M1 that matters little: long verbatim runs are
  self-evident memorization, and controls only give the base rate.
  - M1 on La Contra (results `results/m1_continuation_lacontra_*.jsonl`): Sonnet 4.5 (n=65), Opus 4.5 (70), Haiku 4.5 (100),
    **Opus 5.5 (99), Sonnet 5.5 (100)**: max LCS 6–8 words, 0% 8-gram overlap, all generic phrases. No refusals (the models write
    real continuations of 130–180 words). **No verbatim memorization even of La Contra.**
- Scripts take `--tag` (sample name) and `--inputs`; failed API calls are no longer written as results.
- **Anthropic credit exhausted** (about $20 spent in total), so the remaining Claude calls failed with 400 "credit balance too low".
  Top up before continuing. Sonnet 4.5 retires 2026-11-30.

**Updated assessment**
Across 7 commercial models (Claude Haiku/Sonnet/Opus 4.5, Opus/Sonnet 5.5, Gemini 3.1 Flash-Lite, partial Gemini 3 Flash), neither
ordinary articles nor La Contra interviews are reproduced verbatim from a neutral 60-word prompt. Per-article "regurgitation" evidence
in the GEMA/NYT style does not look obtainable for this newspaper with these models. Remaining routes, ranked:
1. **Retrieval-time use** (web-enabled ChatGPT / Gemini / Claude / Perplexity reproducing paywalled articles). This is testable now.
2. **Dataset inference** with the Godó corpus (thousands of articles), on models that expose logprobs (open-weight; OpenAI API).
3. **Stronger extraction prompts** (more context, longer prefixes, Best-of-N as in Ahmed et al. 2026). More sensitive, but open to the "manipulated prompts" objection.
4. **Copyright traps** for future content.

**Next steps**
- [ ] Top up Anthropic credit; finish La Contra M1 for Sonnet/Opus 4.5 (before 2026-11-30).
- [ ] Finish Gemini M2b and Gemini 3 Flash M1 (quota permitting); consider enabling billing on the Gemini project.
- [ ] Update the paper with sessions 3 results.
- [ ] Design the retrieval test (M4).

## 2026-11-24 — Session 4: free local experiments (no API quota)
- M5 on La Contra (Qwen2.5-7B + GPT-2-spanish reference): raw zlib AUC 0.605 (p=0.02), but the reference gives the same (0.593).
  **Calibrated: no signal** (AUC 0.45–0.54, p≥0.23). Only 41 controls, so estimates are imprecise.
- **M6 dataset inference** (`src/dataset_inference.py`; Maini et al. with calibrated features, logistic combination, 200 splits,
  Welch t-test). Results in `results/di_*.json`:
  - Random sample (695 vs 448): raw p=0.0004 (100% of splits); **reference-only p=0.007 (82%)**, so date-based controls alone
    produce false positives; calibrated p=0.02 (69%); null check (controls vs controls) p=0.53 (2%), which passes.
  - Sample-size curve (calibrated): splits with p<0.05 reach 0% at n=50, 10% at 100, 15% at 200, 20% at 300 and 45% at 448 per group.
  - La Contra: calibrated p=0.07 (44%), not significant.
- **Key design insight:** dataset inference needs a *same-period* validation set. With the Godó archive: crawled vs never-crawled
  articles (check the CC index per article), print-only content, or a two-model difference-in-differences.
- Paper updated: method families labeled (A)–(F) with an experiment→family table; dataset inference explained in plain language
  (loaded-die analogy, 4 steps, validation-set requirement); new results section with a table, the sample-size curve and validation-set designs;
  conclusions, abstract and next steps updated. Note in the premises on which providers expose probabilities.

**Next (free):** more open-weight targets (Llama 3.x, Mistral, Gemma) for M5/M6; a two-model difference-in-differences design;
matched (section/length) controls.

## 2026-11-24 — Session 5: multi-model dataset inference, placebos, matching, neighbour test
All local and free (no API quota). Scripts: `src/di_summary.py`, `src/di_placebo.py`, `src/di_matched.py`,
`src/di_robust.py`, `src/m5_neighbour.py` + `src/neighbour_analysis.py`, `src/did_llama.py`; GPU queue `src/run_queue2.sh`
(an earlier pgrep-based queue deadlocked because waiter shells matched their own pattern, so never wait on `pgrep -f <script name>`).
- **New targets** (MLX 4-bit, all 1,143 articles + La Contra): Llama-3.1-8B, Mistral-7B-v0.3, Gemma-2-9B (`results/m5_<tag>.jsonl`).
- **DI summary** (`results/di_summary.json`, GPT-2-es reference, R=100). Columns: raw / reference-only / calibrated.
  | target | unmatched | matched (440 pairs, same section, ±30% length, no live blogs) | placebo P1 |
  |---|---|---|---|
  | Qwen2.5-7B | 0.0005 / 0.007 / 0.039 | 0.0018 / 0.006 / 0.29 | 0.65 |
  | Llama-3.1-8B | 0.0009 / 0.007 / 0.027 | 0.0036 / 0.006 / 0.29 | 0.56 |
  | Mistral-7B-v0.3 | 0.0001 / 0.007 / 0.0096 | 0.0004 / 0.006 / 0.13 | 0.45 |
  | Gemma-2-9B | 0.0008 / 0.007 / 2e-5 | 0.012 / 0.006 / **0.009** | 0.33 |
- Placebos (`results/di_placebo_*.json`) clean for all models on calibrated scores (P1/P2/P3 p ≥ 0.26).
- Gemma robustness (`results/di_robust_gemma2_9b.json`): survives match tolerance 0.1–0.5 (p 0.007–0.011), single features
  (loss p=0.002, Min-K p=0.007) and dropping most sections, but **dropping "internacional" → p=0.09**. Qwen stays null (0.29–0.34).
- La Contra DI: reference-only already p=0.0095 (only 41 controls) → drift dominates; calibrated Qwen 0.07, Llama 0.010,
  Mistral 0.038, Gemma 0.23. Not interpretable.
- **Neighbour (paraphrase) test** (family B, new): score = loss(original) − mean loss(rewrites with same facts). Cancels
  both drift AND world knowledge of the events; only memorised *wording* survives. Uses the 60+60 DE-COP passages.
  Gemma: members do NOT prefer original wording more than controls (full: diff +0.048 [−0.02, 0.11]; minimal: +0.034
  [0.010, 0.057], i.e. opposite direction). ⇒ Gemma's matched-DI signal is knowledge of the period's events/topics, not
  of La Vanguardia's text.
- **Lesson:** a matched + calibrated DI result can still reflect *world knowledge* (members describe events the model
  knows from any source; controls describe events after its cutoff). A wording-specific test (neighbour gap, or
  same-period never-crawled controls) is required before claiming use of the publisher's text.
- **XGLM-2.9B reference** (`results/m5_xglm29.jsonl`; members < 2020-06 dropped): learned DI declares ALL four targets
  significant after matching (cal p 7e-4..3e-3), but XGLM-only is p≈3e-6, and calibrated Min-K% points the WRONG way
  (members less familiar than predicted) → logistic exploits negative weights; miscalibration manufactures significance.
- **Sign-constrained DI** (`src/di_fixed.py`, `results/di_fixed.json`): pre-oriented, standardised, equal-weight average,
  matched groups. Reference-only p=0.20–0.32 (clean). Calibrated GPT-2/XGLM: Qwen 0.06/0.59, Llama-3.1 0.06/0.61,
  Mistral 0.03/0.37, **Gemma-2 1e-4/0.002**. Gemma robust to reference, but neighbour test says not wording.
- Neighbour test, all models (`results/neighbour_summary.json`): null for Qwen, Llama-3.1, Mistral (p ≥ 0.15) and Gemma.
- Rule: pre-register direction and combination; conclusions must not depend on the reference model.
- **M8 Llama-3 vs Llama-3.1 difference-in-differences** (`results/did_llama.json`; 695 both / 249 Apr–Nov 2023 / 448 neither).
  Familiarity gain (3.1 over 3) larger for 3.1-only group: loss p=0.001, zlib 0.003, Min-K 0.02, Min-K++ 0.30.
  Pre-registered equal-weight combo: 3.1-only vs neither p=0.007, vs both p=0.007; both vs neither p=0.42; placebo 0.63.
  Learned DI borderline (0.06 / 0.21). Effect ≈0.17 SD (0.01 loss). Still confounded with knowledge of mid-2023 events.

**Next (free):** generate same-facts rewrites of the 249 mid-2023 articles + controls with a local instruct model and run
the neighbour test on Llama-3 vs 3.1 (separates wording from events); larger open models; with the Godó archive,
crawled vs never-crawled same-period controls.

### State at end of session 5 (2026-11-24, ~18:30 CET) — RESUME HERE
**Where we stand (one paragraph for a judge-facing summary):** no commercial model tested reproduces La Vanguardia text
(Claude 4.5/5.5, Gemini 3.x). Collection-level tests on four open-weight models (Qwen2.5, Llama-3.1, Mistral, Gemma-2)
look positive at first but are mostly time drift; after matching + pre-registered combination only Gemma-2 survives, and
the neighbour test shows it is knowledge of events, not wording. The cleanest design (Llama 3 vs 3.1, same articles) shows
the predicted pattern (p=0.007) but small and still not separated from event knowledge. Paper (`paper/paper.pdf`) is up to date
with all of this (tables tab:dimulti, tab:neigh, tab:did).

**Background runs interrupted at session exit** (both resumable: rerun the same command, they skip finished items):
- `.venv/bin/python -I src/m1_continuation.py --model gemini-3-flash-preview --n 60 --workers 1` (22/120 done, free-tier quota).
- `.venv/bin/python -I src/m2b_pairwise.py --model gemini-3.1-flash-lite --n 60 --workers 3` (352 rows; target 120×6=720).
- Anthropic credit is exhausted; Sonnet 4.5 retires 2026-11-30 (La Contra M1 for Sonnet/Opus 4.5 at 65/70).

**Next step (do first, free, local):** neighbour test inside the Llama 3 vs 3.1 design.
1. Generate 3 same-facts rewrites (full) of the first ~70-word passage for the 249 mid-2023 articles (`data/cc/mid2023.jsonl`),
   plus ~250 "both" members and ~250 controls, with a local instruct model via MLX (e.g. `mlx-community/Qwen2.5-7B-Instruct-4bit`;
   NOT Llama, to avoid self-preference). Write to `data/decop/paraphrases_mid2023.jsonl` in the same format as `paraphrases.jsonl`.
   (Expect ~10–20 s per passage: run as one sequential background script, no pgrep waits.)
2. Score originals + rewrites with Llama-3 and Llama-3.1 (`src/m5_neighbour.py`, add a `--src` argument).
3. DiD on the neighbour gap: does the 3.1-only group's ORIGINAL wording gain more than its rewrites? If yes → evidence about
   the text, not the events. Add to the paper (sec:di, after tab:did) and conclusions.

**After that:** larger open models if memory allows (16 GB RAM: ≤ ~14B at 4-bit); retrieval test (M4) design; when the Godó
archive arrives: crawled vs never-crawled same-period controls (check CC index per article), with matching + pre-registered
sign-constrained DI + neighbour test + placebos as the standard battery.

### 2026-11-24 evening — overnight run started (~20:15 CET)
- Gemini runs stopped (stuck on free-tier quota since ~13:00). Rerun tomorrow; both resume.
- **Started `src/run_queue3.sh` → `logs/queue3.log`** (the "Next step" above, implemented):
  1. `src/local_paraphrase.py`: 3 same-facts rewrites per ~70-word passage with local Qwen2.5-7B-Instruct (MLX, temp 0.7,
     validated: no non-Latin script, length ratio 0.6–1.5, retries) for 249 NEW (Apr–Nov 2023) + 250 BOTH (<2023-03)
     + 250 NONE (controls) → `data/decop/paraphrases_mid2023.jsonl` (~15–25 s per passage, ~4–5 h).
  2. `src/m5_neighbour.py --src` scores originals + rewrites with Llama-3.1 and Llama-3.
  3. `src/did_neighbour.py` → `results/did_neighbour.json`: dgap = gap(3.1) − gap(3); prediction if trained on the TEXT:
     dgap(NEW) < dgap(BOTH), dgap(NONE). Pre-registered: loss (Mann–Whitney/Welch, one-sided) + equal-weight combination.
- **On resume:** check `tail logs/queue3.log` for "QUEUE3 done". If interrupted, rerun `./src/run_queue3.sh` (all steps resume).
  Then add the result to the paper (sec:di after tab:did; abstract/conclusions), commit and push.

## 2026-11-25 — Session 6: resume after reboot; dataset presence; retrieval test (M4)
- Queue3 had died after 2/749 rewrites (machine reboot). **Restarted `./src/run_queue3.sh`** (resumes; ~23 s/passage,
  ~5 h). Anthropic credit still exhausted (checked 07:35 UTC). Gemini free tier: 500 requests/day for
  gemini-3.1-flash-lite, resets 09:00 CET; failed calls (429) also burn quota, so probe.py no longer retries
  daily/zero-limit 429s.
- **robots.txt today (25 Nov 2026):** blocks only GPTBot, ClaudeBot, CCBot, Bytespider. No rule for Google-Extended,
  OAI-SearchBot, ChatGPT-User, PerplexityBot → answer-time retrieval is not opted out. (Added to paper premises.)
- **FineWeb-2 presence** (`src/dataset_presence.py`, URL column only via HTTP range reads; `results/dataset_presence.json`,
  hit lists `results/dataset_presence_hits_<config>.jsonl`): Catalan shards hold 5,289 and 3,323 lavanguardia.com pages
  each (~0.1% of documents). Full Catalan (5 shards) + 6/146 Spanish shards running → `logs/presence.log`.
- **M4 retrieval** (`src/m4_retrieval.py`; post-cutoff controls; tools off / Google Search / URL context × QUOTE / ASK prompts):
  - Google Search grounding: 429 on the free-tier key (needs billing). URL context works, but Google's fetcher gets
    `URL_RETRIEVAL_STATUS_ERROR` on lavanguardia.com and the model then declines.
  - Tools OFF + QUOTE: Gemini **fabricates** "the first two paragraphs" of a post-cutoff article and presents them as
    La Vanguardia's text (LCS 3 words with the real one). Relevant as misattribution, not as copying.
  - Running n=25 (off, url) then the remaining M2b pairwise → `logs/gemini_day2.log`.
- **Results (session 6, morning):**
  - FineWeb-2: Catalan (all 5 shards) 17,947 lavanguardia.com docs (17,179 URLs, crawls 2017–2024); Spanish 6/146
    shards 13,779 → est. ~330k. Our sets in scanned data (`src/presence_overlap.py`): members 37/695 (5.3% in 4.1% of
    Spanish data → consistent with ~all members present), mid2023 13/249, La Contra 12/212, controls 0. **Full Spanish
    scan running** (`logs/presence_all.log`, ~15 h, resumable; rerun `src/presence_overlap.py` after it).
  - M4 (Gemini 3.1 Flash-Lite, 25 controls, `results/m4_retrieval_*_summary.json`): URL tool fails on lavanguardia.com
    49/50 (+ homepage), works on Wikipedia, fails on elperiodico.com → site-level bot blocking. No article text reproduced
    (≥9-word matches are all the headline from the prompt). Tools OFF + QUOTE: 11 refusals, **13 fabricated "literal"
    paragraphs** attributed to La Vanguardia. Search grounding needs a billed key.
  - M2b Gemini complete: members 58.9% vs controls 65.5% (p=0.98), A-bias 78–89%. No signal.
  - Paper: premises, sec:presence, sec:m4, tab:rec + figure, abstract, limitations, conclusions updated.
- **Next:** queue3 → did_neighbour → paper (sec:di after tab:did). M4 on consumer products / search grounding needs
  billing or accounts (ask user). Anthropic top-up still needed (Sonnet 4.5 retires 2026-11-30).
- **Neighbour-DiD first run** (`results/did_neighbour.json`, tab:didneigh): dgap loss BOTH +0.012, NONE +0.013, NEW +0.001
  → predicted direction; combined p=0.069 (vs NONE), 0.065 (vs BOTH); check BOTH vs NONE p=0.53. Not significant.
  **Pre-registered replication** (`docs/prereg/did_neighbour_replication.md`, commit 92a098f before data) running:
  `src/run_queue4.sh` → `logs/queue4.log` (CC fetch of fresh mid-2023 articles → rewrites → Llama scoring →
  `results/did_neighbour_rep.json`). Resumable; on resume check for "QUEUE4 done". Report the replication alone as primary.
- Gemini 3 Flash M1: 47/60 members (quota). Median LCS 3, max 13 = quoted Biden statement (syndicated), not LV wording. Controls pending (rerun same command next day).
- **NYT-method literature** (user question): Freeman et al. 2024 (arXiv 2412.06370) and Su et al. 2024 (arXiv 2409.12367)
  added to `docs/literature_review.md` and the paper (sec. methods (A), refs freeman2024, su2024). Implemented Su et al.'s
  sentence-level decomposition as **M9** (`src/m9_decomposition.py`, plain prompt, no role-play; sentences with quotation
  marks flagged as possibly syndicated, ~21% of sentences). Scheduled `src/run_gemini_day3.sh` → `logs/gemini_day3.log`:
  waits for 2026-11-26 09:01, runs M9 on gemini-3.1-flash-lite (60+60 × 4 sentences), then resumes Gemini 3 Flash M1.
- **User decisions (2026-11-25 afternoon):** run role-play prompts (as a labelled upper bound), and use our open models
  instead of paid APIs.
  - `probe.py`: multi-turn messages for all providers; **local MLX provider** (`ask_local`, greedy, logs weights commit
    hash as `model_reported`); `raw=True` = plain completion for base models.
  - `m9_decomposition.py`: `--style plain|roleplay|completion`, `--context prev|prefix`. Role-play = Freeman et al.'s
    "2079 student" prompt adapted to La Vanguardia (Jordi, Barcelona) + fake assistant acknowledgement.
  - Downloaded mlx-community/Meta-Llama-3.1-8B-Instruct-4bit (disk: ~6 GB free left; don't download more without cleaning).
  - **Queue5** (`src/run_queue5.sh` → `logs/queue5.log`, resumable): base Llama-3.1/Gemma-2/Qwen2.5/Mistral completion with
    prefix on La Contra (212+41) and random (150+150), k=5; then Llama-3.1-Instruct and Qwen2.5-Instruct, plain + role-play.
    Runs alongside queue4 (shared GPU, ~8 s/query).
  - Replication note: only 168 fresh mid-2023 articles were found (417 − 249), so NEW2 ≈ 168.
  - TODO: role-play M9 on Gemini on a later free-tier day (day3 quota goes to plain M9).

### State at end of session 6 (2026-11-25, ~18:00 CET) — ALL JOBS STOPPED (user request: too slow)
No background jobs, no schedulers (run_gemini_day3.sh removed; no crontab). Final numbers are in the paper.
- **FineWeb-2** stopped at 78/146 Spanish shards (53%) + all Catalan: Spanish 164,568 LV docs (est. ~280k, 0.06%);
  Catalan 17,947 (0.10%). Overlap: members 292/695 (42% at 53% → ~80% projected), mid2023 69/249, La Contra 67/212,
  controls 0/489. Hits concentrated in crawls 2019–2023 (81%), pub years 2017–2021. Resume: rerun
  `src/dataset_presence.py --config spa_Latn --shards 999` (resumable), then `src/presence_overlap.py`.
- **M9 local** (Llama-3.1-8B base, completion + prefix): La Contra 100 members (460 sents) max LCS 4, 41 controls (164)
  max 5, median 1; random 31 members (123) max 7. No exact sentence. Instruct / role-play / other models NOT run.
- **Neighbour-DiD replication**: stopped at 247/~811 rewrites (`data/decop/paraphrases_mid2023_rep.jsonl`), no scoring.
  Resume with `./src/run_queue4.sh` (resumable; CC fetch step will just re-check). Only 168 fresh NEW2 articles.
- Paper: new sec:m9, sec:status (tab:status: missing items + costs/problems), conclusions on most suspicious models
  (Gemma-2 > Llama-3.1 > Mistral/Qwen; closed models plausible but untested at power) and most exposed content
  (crawled 2019–2023 / published 2017–2021; Catalan edition proportionally most exposed; not post-2024, post-opt-out,
  paywalled/print-only; quotes are not evidence).
- **Highest-value next step:** finish the pre-registered Llama 3 vs 3.1 replication (≈1 day local, or hours on a rented GPU).

## 2026-11-26 — Session 7: M10 "LV-only knowledge" screening (cheap triage before regurgitation tests)
**Idea (user):** before costly M1/M9 runs, flag candidate models by asking for information that exists (almost)
only on lavanguardia.com. Not evidence on its own (facts ≠ wording; copies exist); it is a filter.
- Checked user's examples: horóscopo is in CC but generic/partner content (`-ctx`), games not crawled/third-party,
  Premios Godó widely reported elsewhere, hemeroteca only as scanned-page thumbnails → all discarded.
- `src/m10_exclusive_facts.py` (build / run / summary), queue `src/run_m10_local.sh`, log `evidence/m10_exclusive/`.
  Items built deterministically from data/cc (`data/m10/items.jsonl`, sha256 printed by build): **url_id** (complete the
  URL: numeric ID), **byline** (author; title-leaks and generic bylines dropped; full name required), **box_title**
  (La Contra intro-box heading), **cloze** (La Contra intro / "según ha podido saber LV" sentences, whole name spans masked).
  Members ≤2023, controls ≥2025-09. Chat models asked for a best guess (`--abstain` optional); base models get a
  plain page to continue. Summary re-scores from raw outputs. n=60 per stratum (442 items/model, ~15 min local).
- **Results** (`results/m10_summary.json`): exact answers ≈ nothing for every model: url_id 0 exact, box_title 0,
  byline ≤3/60 (Gemini, = control rate), cloze member ≈ control (guessable from context: PSOE, Greenpeace…).
- **Key finding — URL-ID-as-date:** LV IDs are a counter (~3,000/day). Converting the predicted ID back to a date
  (interpolation over real corpus IDs): **Gemini 3.1 Flash-Lite median error 3 days on 2021–2023 members (16/49 within
  1 day, 30/49 within 7 days) vs 0/60 controls within 7 days (p=3e-14)**; e.g. 2023-02-09 true 8746377 → 8746375.
  Gemma-2-9B base: median 162 days (rough); Llama-3.1 base 914; Qwen/Llama instruct: nonsense. → Gemini flagged as
  having dense exposure to lavanguardia.com URLs of 2021–2023 (only from LV URLs: its own pages in crawls, or
  links/citations to them, e.g. Wikipedia references — confound to check). Not article-specific memorization.
- Gemini free-tier quota: 500 req/day for flash-lite; first attempt hit 429 (quota already used); resume retries errors.
**Next**
- [ ] url_id test is ~1 short query/article: run it on all reachable API models (Claude, other Gemini versions, OpenRouter).
- [ ] Same-period control for url_id: another outlet's counter-style IDs (e.g. other Spanish newspapers) → is the
      skill LV-specific or a generic "news URL" skill? Also split members by whether the URL is cited on Wikipedia.
- [ ] Use url_id-date error per model as the triage score; run M1/M9 at power only on flagged models (Gemini first).

## 2026-11-26 — Session 7b: M10 extensions, then STOP + paper simplification
**Done**
- URL-number test on all Gemini-API models (`src/run_m10_api.sh`): 3.5 Flash-Lite median 2 days (31/49 vs 0/60,
  p=7e-15), 3 Flash 4 days (8/13 vs 0/9; quota). 2.5 models closed (404), 3.1 Pro no free tier, 3.5–3.8 Flash 20 req/day,
  Gemma-4 (thinking) returns empty answers → stopped. Fixed `probe.ask` routing of `gemma-*` to the Gemini API.
- **Is the URL number learnable externally? Yes.** Simulation: 5 anchor URLs over 2021–23 → 3.7-day error, 20 → 1 day.
  `src/m10_url_mentions.py`: one FineWeb-2 Spanish file has 136 written-out LV article URLs, all on third-party pages,
  none in LV's own pages (links are stripped) → ~20k in Spanish FineWeb-2. The signal = exposure to LV URLs only.
- Outlet control (`src/m10_outlet_ids.py`, El Periódico/El Confidencial/El Español): stopped (CC index too slow);
  28 EP titles + 2,693 EP (date, ID) pairs collected in `data/m10/`.
- **La Contra Q→A recall** (`build-qa`; 202 members, 76 controls incl. new `data/cc/lacontra_controls_more.jsonl`):
  Gemini 3.5 Flash-Lite 15/202 vs 5/76 (no signal, hits guessable); Gemma-2 base 2/151 vs 0/51 (stopped at 202/278). Other local models cancelled.
- Methodological rule added to CLAUDE.md: copies of LV text count as LV content; the confound is independent information.
- Collection-fingerprint test (La Contra format, LV house style: "en el 20xx" 42%, Catalunya 98%) designed, not implemented.
- **Paper simplified** (7 pages, premises + summaries, one overview table, "Evidence found so far", "Promising
  avenues and where to spend"). Full detailed version moved to `docs/technical_report/technical_report.tex` (+ M10
  additions). Per-experiment status, reasons, implications, worth-finishing: `docs/experiment_status.md`.

### State: ALL JOBS STOPPED (user decision: no more spending, no quota waits)
Recommended next steps if work resumes (see docs/experiment_status.md): (1) collection test with the archive and
same-period never-crawled controls, incl. large open models on a rented GPU; (2) finish the pre-registered Llama
replication (`./src/run_queue4.sh`, resumable); (3) retrieval tests on consumer assistants with a counsel protocol;
(4) copyright traps.

- Paper: new section "What the negative results do and do not show" (nulls count against memorization/GEMA route, not
  against training; missing positive control). New first-priority avenue: positive control on OLMo (published training
  data, infini-gram counts), free. Added to docs/experiment_status.md and CLAUDE.md rules. Not run.

## 2026-11-26 — Session 7c: positive control, collection-level model list, Colab handoff
- **Positive control.** OLMo 2: training mix is English-filtered (infini-gram: 0/42 LV articles) → discarded.
  **Apertus-8B base** (Swiss AI; FineWeb-2; robots opt-outs as of Jan 2025; Goldfish loss): probabilities on all
  articles + La Contra Q→A. Same-period in-FW2 vs not-found: nothing (diluted, scan 53%). In-FW2 vs post-cutoff,
  calibrated: loss AUC 0.560 (p=0.003), zlib 0.562 — same size as Llama/Qwen/Mistral (0.54), below Gemma-2 (0.59).
  Q→A: 0/63 facts for interviews in its data. ⇒ Nulls say nothing about training; faint traces = what training looks
  like. `results/positive_control_apertus.json`; paper section "What the negative results do and do not show".
- Paper: new section "Which models can be tested at collection level, and until when" (open weights incl. BSC
  Salamandra/ALIA; OpenAI prompt-logprob models shut 2026-09-28; Claude Sonnet 4.5 retires 2026-11-30; litigation hold).
- BSC: open weights (Apache 2.0), 20 CC snapshots + CATalog (CC-based); LV not named as a source. No lawsuit against
  BSC found (only Jot Down 2025 criticism over Dialnet, CEDRO complaints) — waiting for the user's source.
- Colab: `probe.ask_hf` (model id `hf:<repo>`), `m5_hf.py` on CUDA/bf16, requirements skip mlx on Linux.
  Handoff: `docs/colab_handoff.md` (data/ must be copied via Drive; repo is PUBLIC).
- Off-repo files (data, evidence backup, logs, FineWeb-2 hit lists, MANIFEST with SHA-256) uploaded by the user to Google Drive (ruben.tous.2@gmail.com) lavanguardia_work/data/. Colab instructions in docs/colab_handoff.md.

## 2026-11-26 — Session 8: resume on Google Colab (T4)
- Data from Drive (`lavanguardia_work/data/`) verified against MANIFEST (3 zips OK) and unzipped. FineWeb-2 scan resume
  state consistent (78/146 Spanish shards done, no orphan hits).
- **Colab volatility:** `src/colab_sync.sh` mirrors the whole working tree to `MyDrive/lavanguardia_work/colab_state/`
  every 5 min (rsync, atomic per file, no deletes). Resume procedure at top of `docs/colab_handoff.md`.
- **GPU is a T4 (15 GB, no native bf16)**: new `src/hf_load.py` (precision auto|bf16|fp16|int8|int4, recorded in every
  row with the weights commit); `m5_hf.py` (`--precision`) and `probe.ask_hf` (env `HF_PRECISION`) use it.
  ALIA-40b / 70B models do not fit a T4 → need an A100 runtime or rented GPU.
- Running (sequential, resumable): `src/run_colab_fw2.sh` (finish FW2 Spanish scan → presence_overlap →
  positive_control_apertus; log `logs/colab_fw2.log`; network-only) and `src/run_colab_salamandra.sh`
  (Salamandra-7B base int8: m5 random + La Contra, m10 qa + url_id n=300; log `logs/colab_salamandra.log`).
  Only one GPU job; the scan uses no GPU.
**Next**
- [ ] When the scan finishes: re-read `results/positive_control_apertus.json` (same-period in/out split now clean).
- [ ] Analyse Salamandra: calibrate with GPT-2-es as in M5/M6, compare with Apertus positive control; url_id date error.
- [ ] Remove the redundant Drive copy loop from `run_colab_fw2.sh` once it has finished (colab_sync.sh covers it).
- [ ] Decide on an A100 runtime for ALIA-40b.
- **Ported to transformers** (CPU smoke-tested): `local_paraphrase.py` (`--model hf:<repo>`, 3 rewrites per round,
  per-article torch seed, backend/precision/commit per row) and `m5_neighbour.py` (`--model hf:<repo>`, same scoring
  function as MLX). Queue: `src/run_colab_queue4.sh` (nf4 4-bit; rewrites to a NEW file `paraphrases_mid2023_rep_hf.jsonl`,
  NEW2 frozen at 168). **Deviation note drafted in `docs/prereg/did_neighbour_replication.md`, awaiting user approval;
  commit it before any scoring.** Needs HF_TOKEN (Llama licences) in Colab Secrets.
- Paper: new section "Training datasets and models at a glance" (tab:datasets, tab:models). Salamandra row is
  preliminary (quick calibrated AUC 0.571, all members vs controls; Apertus same measure 0.567); update when its m10 ends.
  Colab TeX: texlive + cm-super (vector fonts).

### Session 8, evening: FineWeb-2 scan finished; positive control re-run
- Spanish FineWeb-2 fully scanned (146/146): 310,502 LV docs (0.07%), 303,226 distinct URLs; crawls 2019–23 = 85%,
  pub years 2017–21 = 61%. Overlap: members 567/695 (82%), mid2023 204/249, La Contra 95/212, controls 0/489.
- Positive control re-run (`results/positive_control_apertus.json`): Apertus in-FW2 vs post-cutoff calibrated loss AUC
  0.550 (p=0.003); Q→A 0/90 in-data, 1/76 controls. Salamandra (same split) 0.564, Gemma-2 0.582, Llama-3.1 0.539,
  Mistral 0.536, Qwen2.5 0.527.
- **Same-period in vs not-found is reversed on every model (AUC ≈0.40), including the 2018 reference**, and stays so
  within year+section (`src/presence_selection_check.py` → reference 0.42; Apertus calibrated 0.44 p=0.01). FineWeb-2's
  selection picks different text; "not found" ≠ "unseen". Rule added to CLAUDE.md. Paper (data, positive control,
  avenues, tables) and technical report updated.
- Llama replication rewrites running (~600/811 at 17:30 UTC); Salamandra Q→A paused at 610/878, resumes after.
- Paper: new section "Finding 1: the articles are in the public sources of AI training data" (tab:presence,
  tab:overlap, fig:presence from `src/presence_by_year.py` + `paper/make_fig_presence.py`); datasets table moved there;
  glance section now "Models at a glance".
**State when the user left (~18:00 UTC):** replication rewrites ~80% (resumable), then scoring + DiD; Salamandra Q→A
610/878 paused (resumable). Resume: one Colab cell in `docs/colab_handoff.md` ("Quick resume") → `src/run_colab_resume.sh`.
**Next after resume:** write up the replication (primary test as pre-registered, report the 1 skipped article
8191781), finish Salamandra (Q→A facts in/notfound/control, URL-number date error vs Apertus/Gemini), update the
Salamandra row in tab:models, commit + push. Copy new `evidence/` lines from Drive to the Mac master log (append only).

## 2026-11-26 — Session 9: Colab resume (evening)
- Restored the Drive mirror (last sync 18:58 UTC); only diffs were lost exec bits (`chmod +x src/*.sh`). Checked every
  pending step against its output before resuming: rewrites 808/811 and Llama-3.1 scores 808/808 were reused; Llama-3
  scoring resumed at 534/808; Salamandra probabilities were already complete (1143 + 253 rows).
- `src/m5_hf.py` now checks for finished rows **before** loading the model, so a resume no longer loads Salamandra
  just to skip complete steps. (`m5_neighbour.py` and `local_paraphrase.py` still load first: a few minutes wasted per resume.)
- **Pre-registered Llama 3 vs 3.1 neighbour replication: DONE, NOT CONFIRMED** (`results/did_neighbour_rep.json`).
  n NEW2/BOTH2/NONE2 = 168/442/198. NEW2 vs NONE2 combined +0.122 SD p=0.097; NEW2 vs BOTH2 +0.118 SD p=0.067;
  check BOTH2 vs NONE2 −0.012 p=0.57 (clean). Loss MW p=0.053 / 0.12. Same direction and size as run 1 (p≈0.07).
  **Correction:** 3 passages were dropped (no 3 valid rewrites: 7740491, 8098952, 8191781), not 1 as noted before;
  the drop is deterministic (per-article seed), so reruns don't change it.
  Secondary pooled (both runs, mixed backends; `results/did_neighbour_pooled_secondary.json`): NEW vs NONE p=0.038,
  NEW vs BOTH p=0.11, but check BOTH vs NONE not clean on loss (MW p=0.039) → adds nothing reliable.
  Paper, technical report and docs/experiment_status.md updated. Reading: a consistent ~0.1 SD hint about Llama-3.1;
  settling it needs thousands of same-period never-online articles (publisher's archive), not more crawled ones.
- Salamandra m10 (Q→A + URL number) resumed from 610/878 (`logs/colab_salamandra.log`).
- **Salamandra-7B finished (RESUME done 21:40 UTC).** Q→A La Contra (`results/positive_control_apertus.json`,
  key `qa_lacontra_salamandra7b`): facts 2/90 in-FW2, 3/112 not found, 2/76 controls, max LCS 4 → no content recall
  (as Apertus 0/90). **URL number as date** (`results/m10_summary.json`, n=300/set): member median error 65 days
  (2021 74, 2022 63, 2023 64), 12/245 within 7 d vs 0/300 controls (p=5.9e-5); Gemini 2–3 d, Gemma-2 162, Llama-3.1 914.
  = rough exposure to LV URLs (third-party links in CC suffice), not memorization. Paper (overview table, M10 text,
  tab:models row), technical report, experiment_status updated; PDFs rebuilt.
- `positive_control_apertus.py`: also splits Salamandra Q→A; fixed stale `fw2_spanish_scanned_fraction` (0.534 → 1.0).
- Removed the stale local `.last_sync_utc` restored from Drive (it overwrote Drive's stamp on each sync; cosmetic).
### State: ALL COLAB JOBS DONE (no queue running except the Drive mirror loop)
**Next**
- [ ] Copy new `evidence/` lines from Drive (`colab_state/lavanguardia/evidence/`) to the Mac master log (append only).
- [ ] Remaining avenues (docs/experiment_status.md): collection test with the publisher's never-online archive;
      ALIA-40b needs an A100 or rented GPU; retrieval tests on consumer assistants with a counsel protocol; copyright traps.
- Paper, Legal context: new paragraph "Can the newspaper claim for training done before its opt-out?" (not
  retroactive; remaining routes: post-opt-out training on old copies / Art. 4(2) retention, GEMA memorization, unlawful
  copies + answer-time use; evidential consequence: post-17-Mar-2026 wording knowledge would date the copying).
- Paper, Legal context: added Like Company v. Google (CJEU C-250/25, AG opinion 3 Nov 2026: TDM covers training in
  principle; model stores no copy, contra GEMA; regurgitated outputs can be reproductions; answer-time reuse test) and a
  paragraph "Training and memorization are different legal situations". Also in docs/literature_review.md.

## 2026-11-26 — Session 9b: M11 NYT-style extraction (adversarial upper bound), pre-registered
- User question: did we try the NYT-case tricks? Answer: no. M1/M9 were neutral, one attempt each; role-play code
  existed but was never run (credit/time). Rule was "label and report separately", not "exclude".
- **Pre-registered** `docs/prereg/m11_nyt_style.md` (commit 6e3be81, before any member query): Freeman et al. role-play +
  fake assistant turn, 110-word opening, best-of-10 (1 greedy + 9 samples T=0.8 top_p=0.95, seed = article ID), same for
  controls. Sets: La Contra 60+60, random 40+40. Models in order: Salamandra-7B-Instruct, Llama-3.1-8B-Instruct,
  Qwen2.5-7B-Instruct (nf4 on T4, ~84 s/article ≈ 4.7 h/model). Primary: best LCS outside quotes, MW one-sided,
  α=0.05/3. `probe.ask_hf_samples` logs all 10 attempts in one evidence record (`evidence/m11_nyt_style/`).
- Pilot: 1 control article on Qwen (timing), `evidence/m11_pilot/`, not analysed.
- Running: `src/run_colab_m11.sh` → `logs/colab_m11.log` (resumable; rerun after a disconnect, HF_TOKEN needed).
**Next:** when "M11 done" appears: `python -I src/m11_nyt_style.py summary` (already run at the end), inspect every member
run ≥15 words side by side and check for copies elsewhere, write up as a labelled upper bound in the paper.
- Paper, Legal context: paragraph on what proof of pre-opt-out training is worth without regurgitation.
- Discussed (no code): how to run M11 on Gemini — needs GEMINI_API_KEY (Colab Secrets), sampling params + seed in
  `probe.ask_gemini` (fixed at temperature 0 now), one API call per attempt, count `RECITATION` stops per set, and a
  dated prereg amendment before the first query. Free tier ≈ 4 days (2,000 requests); paid ≈ a few dollars.

### State at end of session 9 (2026-11-26, 22:30 UTC) — ALL JOBS STOPPED (user request)
- No queue, no Python job, no sync loop running. Final Drive sync done after this entry (see below).
- **M11**: stopped at 7/200 articles on Salamandra-7B-Instruct (La Contra members only; best LCS ≤3 words). No controls
  yet → no result; not reported as one. Resume: `./src/run_colab_m11.sh` (skips finished articles; ~14 h for 3 models).
- Everything else of this session is finished, committed and in the paper: replication (not confirmed), Salamandra
  (no recall, rough URL-number knowledge), legal context (pre-opt-out training, training vs memorization, Like Company AG).
**Next, in order of value** (see docs/experiment_status.md and the paper's "Promising avenues"):
1. Finish M11 on the open models (free, ~14 h Colab), then optionally Gemini (key + prereg amendment).
2. Copies-vs-trace test (does the collection trace grow with the number of crawl copies of each article?), CPU only.
3. Literature: add Duan 2024, Kandpal 2022, Wei 2024, Puerto 2024, Jagielski 2023 to docs/literature_review.md;
   Goldfish-loss caveat on the Apertus positive control in the paper (offered, not done).
4. Needs money or the publisher: never-online archive collection test, ALIA-40b/70B on a rented GPU, retrieval tests
   with a counsel protocol, copyright traps.
5. Copy new `evidence/` lines from Drive to the Mac master log (append only).
- Rotate the HF and GitHub tokens (they were pasted in chat); use Colab Secrets next time.

## 2026-11-27 — Session 10: resume M11 on Colab (T4)
- Restored the Drive mirror (same commit 092374a; only exec bits differed). 7/200 Salamandra rows + 7 evidence records intact.
- 09:23 UTC: restarted `src/colab_sync.sh loop 300` and `src/run_colab_m11.sh` (→ `logs/colab_m11.log`). Article 8 done at
  ~09:30. Expected: Salamandra done ~14:00 UTC, then Llama-3.1-8B-Instruct (gated: needs a HF token, via
  `hf auth login` or HF_TOKEN in the env) and Qwen2.5-7B-Instruct, ~4.7 h each.
- Not expected to finish this session. Resume: restore mirror, `chmod +x src/*.sh`, restart the sync loop, rerun
  `./src/run_colab_m11.sh` (skips finished articles).
- **M12 reverse URL test** (user idea: ID → title). Pre-registered `docs/prereg/m12_url_reverse.md` (7101c47), amended
  before any member-pair query (a62685d: v1 prompt was read as "visit the URL" → from-memory wording v2).
  117 member + 96 control pairs (same date + section); pair score = overlap(own title) − overlap(partner's title), 0 by
  construction if only date/section is used. Running on gemini-3.5-flash-lite (`logs/m12_gemini-3.5-flash-lite.log`,
  resumable; key passed as env var only, never written to disk). Then replicate on gemini-3.1-flash-lite.
  Controls answer "no information" (expected); members get date-topical guesses.
- **Exploratory: M10 errors in IDs, not days** (`src/m10_id_error.py` → `results/m10_id_error.json`). Benchmark = a
  "date oracle" that knows the exact publication date and guesses midday's ID (leave-one-out interpolation over our
  corpus). Gemini 3.5 Flash-Lite median error 1,325 IDs vs oracle 1,281 (3.1 FL 1,638; 3 Flash 1,013 vs 1,215): Gemini
  knows LV's counter about as precisely as ~1,500 dated LV URLs would teach. Salamandra 127k, open models far worse.
  Within ±200 IDs: 7/49 (oracle midpoint 2/49, but a guess uniform within the right day gives ~4–10 → no excess).
  Near-exact hits: 8746377→8746375 (Burt Bacharach obituary, 3.1 FL) and 8931138→8931141 (Isabel Garcia Pagan column,
  3 Flash): chance ≈ 7/2,262 per query if the day is known → expected ~0.3 over ~110 Gemini member answers, observed 2
  (P ≈ 4%). Suggestive, not conclusive; check whether those two URLs are linked on third-party pages.
- **M12 result (gemini-3.5-flash-lite): NULL** (`results/m12_url_reverse_summary.json`). 117 member pairs: mean pair
  score +0.006, 10 positive / 7 negative / 100 zero, Wilcoxon p=0.053 (not significant); 95 control pairs: −0.0007,
  p=0.67; members vs controls MW p=0.25; overlap ≥0.8: 0 members, 0 controls. 46/234 member answers refused. Partial
  matches are date-topical (daily "Precio de la luz", Severodonetsk, PSOE–Junts). Pilot control pair 09155a565d23
  excluded from analysis (`PILOT_PAIRS`), as amendment 1 says. Gemini knows the counter, not which article has which ID.
- Web search for the two near-exact IDs (8746377, 8931138): no third-party page found (weak check).
- Replication on gemini-3.1-flash-lite launched (`logs/m12_gemini-3.1-flash-lite.log`, ~1 h).
- Paper updated (user request: report suspicious findings even without proof): overview row, "Why we still find it
  suspicious" / "What argues against it" in Details paragraph, Evidence item 4, models table, new avenue "Settle the
  article-number question", Conclusions. docs/experiment_status.md rows added.
- Note: waited on M12 with `pgrep -f` in a background shell → matched itself (the CLAUDE.md trap). Use `ps | grep '[p]ython'`.
- User leaving (~10:45 UTC): pushed everything to GitHub (origin was at 092374a: sessions 9–10 had not been pushed).
  Started `src/autosave.sh 600` (commit M11/M12 results + push + Drive sync every 10 min). Running unattended: M11
  (Salamandra → Llama needs HF login → Qwen), M12 replication on gemini-3.1-flash-lite.
  **Pending for next session:** add the M12 replication result to the paper; rebuild paper PDF (no LaTeX on this runtime);
  rotate the HF, GitHub and Gemini keys (pasted in chat).

## 2026-11-27 — Session 11: fix Drive/GitHub inconsistency (fresh Colab runtime, T4)
- Fresh runtime; repo cloned from GitHub (d204e0c, last autosave 11:27 UTC). The previous VM died after 11:33 UTC.
- **Found: the Drive mirror was stale and shorter than GitHub**: line-complete prefixes of each file (M11 22/117 rows,
  M12 3.5-FL 38/428, M12 3.1-FL missing), `.git` broken ("bad object HEAD"), `data/m12/` empty. Drive uploads
  asynchronously and was ~1.5 h behind when the VM died. Restoring Drive over the clone (old handoff) would have lost rows.
- **Fixed:** restored `data/`, `evidence/`, `logs/` from Drive + the 26-Nov zips (all hashes OK vs MANIFEST); rebuilt
  `data/m12/pairs.jsonl` (sha256 matches the prereg); rebuilt the Drive mirror from the verified tree (`.git` included).
  New `src/colab_sync.sh restore` (untracked folders only, never overwrites with older/shorter files, flags stale
  Drive copies); handoff doc rewritten (GitHub first; `drive.flush_and_unmount()` before leaving).
- **Chain-of-custody gap (not repairable):** raw evidence records lost for 95 M11 rows and 816 M12 rows
  (all of the 3.1-FL replication). Result rows are intact in git. Documented in `docs/evidence_gaps.md`; new
  `src/evidence_audit.py` → `results/evidence_audit.json`. Not reconstructed from result rows.
- Note: github.com/rtous/lavanguardia is **public**; results rows include article text and model outputs.
**Next**
- [ ] Decide: re-run the 911 queries without raw records (M12 ≈ 2 h API at flash-lite cost; M11 ≈ 2.2 h GPU) or report with the gap note.
- [ ] Resume M11 (Salamandra 117/200, then Llama-3.1, Qwen2.5); analyse M12 3.1-FL replication; rebuild paper PDF.
- [ ] Off-Drive copy of `evidence/` (e.g. private GitHub/HF repo) so a VM loss can't drop raw records again.
- **Chain-of-custody re-run started (17:06 UTC)**, as amended before any query (`docs/prereg/amendment_rerun_custody_20261127.md`,
  cc78b71): `src/run_colab_rerun_custody.sh api|gpu` → `results/rerun_custody/`, raw records in `evidence/*_rerun/`.
  `compare` subcommands in both scripts → `results/rerun_custody/m1{1,2}_compare.json`.
  - M11 Salamandra (117 articles, ~2.7 h): first article **identical to run 1** (all 10 attempts, same weights commit).
  - M12 gemini-3.5-flash-lite: 61/426, then **free-tier daily quota (429)**; rerun `api` after the reset (08:00 UTC)
    or with billing. Answers are not identical to run 1 (0/61 same text; same substance, e.g. "fecha futura"
    refusals on controls): Gemini is not deterministic at temperature 0. Compare statistics, not texts.
  - M12 gemini-3.1-flash-lite: running (~7 queries/min).
  - Running alongside: `colab_sync.sh loop 300`, `autosave.sh 600` (now also commits `results/rerun_custody/`).
- Paper (user request): made explicit that the collection-level test cannot be run on ChatGPT/Claude/Gemini via public APIs
  (needs word probabilities): abstract, method (D), avenues (new "Limitation" + open relatives = circumstantial), conclusions.
  PDF rebuilt (texlive installed on this runtime).
- Paper (user request): new Section 1.1 "The questions, and what can answer each" (7 questions: crawling/when/who,
  datasets, documented vs probable models, training + when, memorization, answer-time use, future proof), each with
  evidence route and status. New open items: request server logs; check AI Act training-content summaries; scan CATalog.
- M12 replication on gemini-3.1-flash-lite (run 1, 426 queries): **NULL, replicates 3.5-FL**: pair score +0.004,
  p=0.26; vs controls p=0.50; 0 answers ≥0.8 overlap. `results/m12_url_reverse_summary.json` now has both models.
- Docs/paper update: paper (tab row "replicated", M12 replication sentence, chain-of-custody gap bullet), technical
  report (new M12 subsection + table, evidence-gap paragraph, next steps), experiment_status (M11/M12 rows + new
  items: custody re-run, server logs, AI Act summaries, CATalog), colab_handoff (current running state). PDFs rebuilt.
- Running at ~18:00 UTC: M11 custody re-run (GPU, ~2 min/article, 11/117), sync loop, autosave. M12 re-run waits for quota.
- **AI Act training summaries checked** (`docs/ai_act_summaries.md`; PDFs + robots.txt with SHA-256 in
  `data/ai_act_summaries/`, gitignored): 12 summaries read. None names LV or any specific domain. OpenAI GPT-5.2/5.5/
  6 Astra, Mistral Large 3, DeepSeek-V4 declare **Common Crawl** text (documentary link with our CC measurement).
  GPT-6 Astra collection to May 2026, Grok Jan 2024–Jun 2026, Muse Spark to Jun 2026. LV robots.txt never names
  xAI/Meta crawlers nor Google-Extended; no TDMRep/TDM headers → no machine-readable reservation for them even now.
  Anthropic summaries exist on trust portal but not retrievable here. Gemini 3 Pro and Gemma 4 summaries identical.
- Paper (user request): open-weight relatives → commercial transfer levels (high: Llama 3/3.1 → Meta AI 2024–25;
  moderate: Gemma ↔ Gemini, gpt-oss ↔ GPT; low: Mistral-7B, Qwen2.5; none otherwise), stated per suspicious model in
  the Evidence section + models table; new evidence item "developers' own declarations"; AI Act paragraph in
  Finding 1; opt-out bullet; Q3 status. Technical report: AI Act paragraph. PDFs rebuilt.
- Paper (user request): Conclusions now open with Table "Per-model summary" (tab:verdicts): one row per model (15),
  columns: our test results / trained on data containing LV (documented or AI-Act declared) / relative of a suspicious
  model (transfer level) / overall. PDF rebuilt (16 pages).
- **Fixed another restore inconsistency:** local `results/dataset_presence_hits_spa_Latn.jsonl` (from the 26-Nov extras
  zip) had only 164,568 of 310,502 hits (zip made before the scan finished). Replaced with the Drive copy (310,502 docs,
  303,226 URLs, 146 shards: matches the paper). Both hit lists are gitignored; Drive is their only full copy.
- **Most-copied articles (running):** `src/fw2_cluster_sizes.py` reads FineWeb-2's `minhash_cluster_size` (number of
  near-duplicate documents across all CC dumps 2013–2024, same page recrawled + copies on other sites) for every LV
  document → `data/fw2_cluster_sizes/` → `top` → `results/fw2_most_copied.json`. Log: `logs/fw2_cluster_spa.log`.
- Per-article outliers (`src/outlier_articles.py` → `results/outlier_articles.json`): **none stands out**: best member
  vs best control M1 13/11 words, M9 5/5, M11 10/8; cloze multi-model hits 16/71 members vs 10/33 controls; Q→A double
  hits guessable (PSOE, Tierra, Nuevo Testamento). Near-exact URL numbers (8746377, 8931138) NOT repeated by sibling
  Gemini models (3.5-FL off by 158 and 1,198; 3.1-FL off by 1,421 on the second) → likely luck.
- FineWeb-2 copy-count scan: per-row-group reads hit HF 429 rate limits; switched to whole-shard downloads (~55 s/shard,
  `/content/fw2_tmp`, outside the repo so the Drive sync never sees it). Catalan done; Spanish 30/146 at 19:00 UTC.
  Full hit lists backed up gzipped to `MyDrive/lavanguardia_work/data/hits_*.jsonl.gz` (SHA-256 in MANIFEST.txt).
- Paper: new avenue "Aim extraction tests at the most-copied articles" (+ control design caveat: FW2 ends 2024).
- Lesson: `ps | grep [p]attern | xargs kill` inside a shell whose own command line contains the pattern kills that
  shell (exit 144). Kill in a separate command.
### State at end of session 11 (2026-11-27 ~19:05 UTC) — see `docs/colab_handoff.md` table for exact resume commands
- Running: M11 custody re-run (83/117, identical to run 1), FineWeb-2 copy-count scan (Spanish 30/146), sync loop, autosave.
- Waiting: M12 custody re-run (Gemini free quota; resume after 08:00 UTC), then M11 run 1 (117/200 Salamandra → Llama → Qwen).
**Next, in order:** (1) finish/resume the jobs above; (2) compare runs → paper + evidence_gaps.md; (3) top-20 most-copied
list → pre-registered extraction test; (4) server logs request to the publisher; retrieve Anthropic's AI Act summaries;
scan CATalog; (5) rotate HF, GitHub and Gemini keys (pasted in chat again this session).
- Paper (user request): new unnumbered section "In short" after Conclusions (two plain paragraphs for management). Corrected from the user's draft: CC = "every capture we checked" (no total count); Gemini is not "based on Gemma" (Gemma is its smaller open sibling); declared CC = "probable", not certain; "page numbers" = article numbers in URLs; legality = probably lawful before opt-out, with open questions listed.
- Paper "In short": opening now explains Common Crawl → FineWeb-2 → models; FineWeb-2 count clarified (328,449 LV docs = ~272,700 distinct dated articles + ~50,000 section/blog/other pages; peak 2019–2021 >100 articles per publication day); test-set mention removed; closing "Two warnings" (incomplete opt-out: xAI, Meta, Google-Extended, answer-time agents, no TDMRep; start copyright traps now).
- Wording (user request): paper and technical report say "La Vanguardia articles" / "the test articles" instead of "our articles". PDFs rebuilt.
- Spot check of FineWeb-2 LV articles (20 random 2020 docs, text read from FW2; `data/fw2_sample2020.json`, gitignored): all real articles (87–1,385 words): staff news, opinion columns, sport, and LV sub-brands (muyfan celebrity, vivo, comer, videojuegos, motor); 3/20 are EFE wire copies republished verbatim (all in Vida). 2020 = 43,759 distinct articles; top sections vida 7,135, local 5,219, politica 4,010, deportes 3,619. High counts = newspaper + wire feed + verticals; small AMP-URL duplication (?facet=amp).
- **M11 custody re-run complete (21:00 UTC): 117/117 Salamandra articles identical to run 1** (all attempt scores,
  greedy output, best LCS outside quotes = 10 words in both). The 95 unbacked run-1 rows are now backed by a reproducible
  re-run with raw records. Paper, technical report and `docs/evidence_gaps.md` updated. M12 Gemini re-run still quota-limited.
- **Most-copied articles done** (scan finished 21:39 UTC, 0 failed shards): 328,449 LV docs, 272,636 distinct articles;
  copies median 2, p90 7, p99 43, 232 articles ≥ 100, 2 ≥ 500. `src/fw2_top_check.py` reads the text of the top 30 from
  FineWeb-2: #2 (1,132 copies) was a "page not found" error page (error pages cluster together) → dropped. Top 20 in
  `results/fw2_most_copied.md` (245–1,279 copies): mostly 2010–2014; 3 La Contra interviews (health/pseudoscience:
  Garnier "desdoblamiento del tiempo" 1,279, Gérvas 490, wi-fi 373, Ecuyer 247), curiosity news (olinguito, Chinese zoo,
  Tonga pirate ship, Mayan calendar, snake on a plane), Pope Francis interview (2,758 words), EFE wires. Paper avenue updated.
- M11 run 1 resumed 21:08 UTC (Salamandra 117→200). Shell has no `HF_TOKEN`: Llama-3.1 will fail; relaunch with token.
**Next:** (1) M12 re-run after 08:00 UTC; (2) M11 run 1 with `HF_TOKEN`; (3) pre-register the most-copied extraction
test (top 20–50 + copy-matched post-cutoff controls; open models first, then Gemini/commercial); (4) server logs,
Anthropic AI Act summary, CATalog; (5) rotate keys.
- Paper (user request): Finding 1 gets a 'How often each article was copied' paragraph + Table 'most-copied' (top 20 with copies, year, section, title from URL slug); 'In short' cites the copy numbers (half ≥2 copies, ~2,700 ≥43, top 1,279) and that the most-copied articles were not tested. None of the top 20 is in our test sets (checked by article ID). Paper 18 pages.
### Overnight state (2026-11-27 23:00 UTC) — resume from `docs/colab_handoff.md` table
- M11 run 1: Salamandra finishing; queued relaunch with HF_TOKEN continues with Llama-3.1 then Qwen2.5 while the VM lives.
- M12 custody re-run waits for the Gemini quota (after 08:00 UTC). Everything else of session 11 is done and pushed.
- After resuming: run `python -I src/evidence_audit.py` (raw-record coverage), then `m11 summary` → paper; rotate keys.

## 2026-11-28 — Session 12: Google Drive quota full (housekeeping only)
- Drive at 15/15 GB, so `colab_sync.sh` pushes were failing (Drive copy stale; GitHub autosave is newer). Freed ~5 GB in the
  Drive trash (user must empty it at drive.google.com/drive/trash to get the quota back):
  - `lavanguardia_work/colab_state/lavanguardia/logs/colab_salamandra.log` (760 MB, 9.37 M repeated `MatMul8bitLt` warnings)
    → replaced by `colab_salamandra.filtered.log` (40 lines, 52 KB). Console log only; `evidence/` untouched.
  - `lavanguardia_work/colab_results/` (113 MB): byte-identical duplicates of `colab_state/.../results/` hits files. Note
    `src/run_colab_fw2.sh` writes there by default (`DRIVE_OUT`), so a rerun recreates it.
  - Other project: public pretrained checkpoints in `occlusion_work/weights/` (4.1 GB; record + SHA-256 in `DELETED_CHECKPOINTS.md`).
- Rest of the quota (~6 GB) is outside MyDrive (Gmail/Photos/Drive trash).
- User pasted HF/Gemini/GitHub tokens into the chat again → **rotate all three**.
**Next:** after the trash is emptied, run `src/colab_sync.sh push` once; then the session-11 next steps.
- **M11 status found at start:** Salamandra run 1 complete (100 members / 100 controls; best LCS outside quotes median 3
  both, max 15 members vs 8 controls; summary not yet run). Qwen 48/200 (La Contra members only). Llama 0 (no HF token).
- **More raw records lost while Drive was full** (`docs/evidence_gaps.md` §2026-11-28): Salamandra run-1 rows 22–199, all
  48 Qwen rows, and every raw record of amendment 1's re-run. Amendment 2 (`docs/prereg/amendment_rerun_custody2_20261128.md`,
  a2f9b16): custody re-run 2 into `results/rerun_custody2/`, `evidence/*_rerun2/`. `src/autosave.sh` now also pushes
  `evidence/` (own git repo) to private `rtous/lavanguardia-evidence` (needs the repo + `/root/.gh_token`).
- `data/fw2_top_text.json` was also gone; re-fetched with `src/fw2_top_check.py` (reproduced the committed top-20 list exactly).
- **M13 pre-registered** (`docs/prereg/m13_most_copied.md`, cfd73ec, text sha256 7f3eef1b…): M11's NYT-style protocol on
  the 20 most-copied articles, windows every 300 words + one at the end ("parts of it"), 20 offset controls, base rate =
  M11 controls; regurgitation threshold ≥ 25 words outside quotes. **Amendment 1** (228d468): Claude Opus 4.5 (training
  cutoff Aug 2025) + Gemini 3.1 Flash-Lite (Jan 2025), 10 calls per window, + 40 offset-0 controls. Claude 5.5 models
  NOT tested: training cutoff Jun 2026 is after all our controls. `src/run_colab_m13_api.sh claude|gemini` (keys in `.env`).
- GPU: two 7B int4 models do not fit together on the T4 (Salamandra alone 8.5 GB; OOM) → one sequential queue
  `src/run_colab_session12.sh` (M13 Salamandra → custody2 Salamandra → custody2 Qwen → M11 Qwen → M13 Qwen → Llama if token).
- Note: `pkill -f "colab_sync.sh loop"` killed my own shell (CLAUDE.md trap, pkill variant). Kill by PID from `ps -eo pid,args`.
**Next:** keys (GH/HF/Anthropic/Gemini via Colab Secrets) → start API runs; inspect every M13 run ≥ 15 words side by side
(`m13_most_copied.py show`); M11 summary for Salamandra; paper section on M13 when results are in.
- **Gemini M13 stopped on the free daily quota (429)** at 47/104 windows: all 44 most-copied windows done, 3/60 controls.
  Resume with `./src/run_colab_m13_api.sh gemini` after ~08:00 UTC (launcher now says "stopped, incomplete" instead of "done").
  Most-copied so far: one 26-word run (Pope Francis 2014 interview, "lata de sardinas, aunque sea de cristal"): the
  Pope's own words, quoted by many outlets crediting LV (El Tiempo, USCCB, Opus Dei, obituaries) → a famous quotation,
  not LV's wording; 14 words Benedict XVI quote; 13 words a scientist's name + title. 0/483 RECITATION stops.
- Paper (user request): abstract now explains the two kinds of test (collection-level → training, limits; recitation →
  memorization, stronger legal weight, limits); new technical premise on anti-recitation filters (Gemini RECITATION,
  Azure protected material, OpenAI "rare bug", assistant tuning) + methods paragraph on what filters mean for (A).
  PDF rebuilt (19 pages; texlive needs `apt-get update` first on a fresh runtime).
- **M11 Salamandra run 1 summarized (NULL)** (`results/m11_summary.json`): La Contra 60 vs 60 median 3 vs 3, max 10 vs 8,
  p=0.43; random 40 vs 40 median 4 vs 4, max 15 vs 6, p=0.38. The one ≥15 member run (8328831, Teresa Rodríguez) is the
  article's subtitle, inside the 110-word prompt and repeated in the body → copied from the prompt (scoring artifact:
  future versions should drop runs present in the prefix).
- **M13 Salamandra complete (NULL)**: most-copied vs M11 controls p=0.57 (max 10 vs 8), vs ordinary members p=0.62, mid
  windows vs offset controls p=0.31 (controls max 7); 0 runs ≥ 25 (or ≥ 15). Top article (1,279 copies) max 4 words.
  `results/m13_most_copied_summary.json`.
- Docs: technical report (new §M11/M13, evidence gap of 28 Nov, next steps), experiment_status (M11 row, new M13 row),
  paper (results table rows, "Adversarial extraction, NYT style" paragraph, In short, avenues). Both PDFs rebuilt.
- Paper (user request): "the summary" = the *In short* section; added the two-kinds-of-test paragraph there, before
  "For Gemini we have no statement". The longer version first put in the abstract by mistake is still there: asked the
  user whether to drop or shorten it.
- **Custody re-runs stopped (user decision, 10:30 UTC):** re-run 2 reproduced 12/12 Salamandra articles exactly, then
  stopped; Qwen custody re-run and the rest of the Gemini M12 re-run dropped. A re-run cannot change a result, so rows
  without raw records are reported with the gap note (`docs/evidence_gaps.md`, paper "Chain of custody, and two gaps",
  technical report). Queue now: M11 Qwen (continue from 48/200) → M13 Qwen → Llama if HF token.
- **GPU queue reordered by expected value (user request, ~10:40 UTC)**: `src/run_colab_session12b.sh` = M13 Llama-3.1 →
  M13 Qwen2.5 → M11 Llama-3.1 → M11 Qwen2.5 (paused at 48/200). Rationale: memorization grows with copies (M13 > M11);
  Llama-3.1 showed a collection-level trace (Qwen did not). Open-model M13 primary tests still need each model's M11
  controls (computed when M11 is done). HF token added (Llama licence OK). API runs (Gemini controls, Claude Opus 4.5)
  wait on the user (billing / go-ahead).
- **M13 Llama-3.1-8B-Instruct complete (null so far)**: mid windows vs offset controls p=0.59; max 11 words on most-copied
  (a list of banknote values) vs 12 on controls (a quoted statement); 0 runs ≥ 25. Primary test waits for Llama's M11
  controls (queue step 3). Qwen2.5 M13 started 12:04 UTC.
- **M13b pre-registered and running** (`docs/prereg/m13b_garnier_dense.md`, eb21011): dense probe (every 50 words, 3
  attempts, score vs the whole article outside the prompt) of the Garnier interview vs 4 La Contra controls, on Claude
  Opus 4.5 (primary) and Gemini 3.1 FL. Motivated by an M13 observation: Claude continued the prompt with 9 exact words in
  10/10 attempts and echoed "en el que podemos hacer cosas cuya" (from word 204, outside prompt and scored text) in 7/10.
- Exploratory (not pre-registered, no new queries): longest match vs the whole article outside the prompt, M13 outputs.
  Claude: most-copied median 4, max 20 vs controls median 3, max 9; Gemini 6.5 / 26 vs 6 / 10. Every long run is a quoted
  statement of a public figure (Pope Francis ×2, Benedict XVI, Kristofer Helgen), not LV's own reporting.
- **M13 Claude Opus 4.5 complete (n.s.)**: opening vs 40 own controls p=0.052 (α=0.025), mid p=0.19, 0 ≥25, no refusals;
  long runs = Pope Francis (20, 13), Benedict XVI (14), Garnier (10).
- **M13b Claude complete: first article-specific positive (suspicious, not proof).** Garnier vs 4 La Contra controls:
  median 4 vs 2, max 13 vs 10, MW p=0.0046 (0.0012 dropping runs found in the prompt); 13-word run "permite anticipar el
  presente a través de la memoria del futuro. En física" (prompt continuation). Limits: one article; windows not
  independent (1 vs 4 articles); runs ≤ 13 words; interviewee vocabulary. Paper: results table row, new paragraph
  "One suspicious article", Evidence item 6, In short. Report: M13 Llama/Claude/exploratory + M13b paragraph.
  **Next for this lead:** same dense probe on more articles of high copy count (next most-copied La Contra: Gérvas 490,
  wi-fi 373, Ecuyer 247) with matched controls; Gemini M13b result (running).
- **M13c pre-registered (822a8d3) and Claude complete: NULL, Garnier does not generalize.** Next 3 most-copied La Contra
  interviews vs 8 controls: article-level p=0.38, window p=0.53, max 7 vs 10, 0 ≥12; with Garnier p=0.19. L'Ecuyer's
  crawled text has 7 straight `"` → M11's quote rule blanks most of it (median 0); ignoring the flag (exploratory) p=0.069.
- **M13b Gemini (complete): null**, p=0.41, max 6 vs 10. So the Garnier fragments are one article, one model (Claude).
- Paper/report/status/abstract updated: Garnier = "suspicious, not generalized". Note for future scripts: the quote rule
  is fragile with straight quotes in crawled text (paragraph-level parity); consider a per-sentence rule.
- **M13 Qwen2.5 complete (null so far)**: mid windows vs offset controls p=0.055, max 9 vs 6, 0 ≥25; runs = topic phrases.
  Primary waits for Qwen M11 controls. GPU queue now: M11 Llama-3.1 (~5 h) → M11 Qwen (152 left).
- **M13 Gemini 3.1 Flash-Lite complete (null)**: openings vs 40 controls p=0.15 (α=0.025; max 13 vs 9), mid p=0.56; one
  article ≥25 (Pope Francis quote, a famous quotation); 0/1,040 RECITATION. **M13 now done on all five models: all at
  control level.** Remaining: Gemini M13c (secondary), Llama/Qwen M11 (for the open models' M13 primary tests).
- **M13c Gemini complete (null)**: article-level p=0.91, members below controls (max 6 vs 11). All API work of the session
  is done. Remaining: GPU Llama M11 (~18:00 UTC) → Qwen M11 (~21:30), then the open models' M13 primary tests.

## 2026-11-29 — Session 13: OpenAI models (fresh Colab runtime, T4)
- Fresh runtime: GitHub at 41e857b (user's manual rewrite of the paper's *In short*: three-test paragraphs in plain
  prose; **GitHub is the current paper**, the Drive mirror's paper.tex is older). `colab_sync.sh restore` OK; full
  FineWeb-2 hit lists copied from the Drive mirror's `results/` (310,502 + 17,947 lines; the `hits_*.gz` backups named
  in the handoff are no longer in `lavanguardia_work/data/`). Drive quota back to 4.4/15 GB.
- State found: M11 Llama-3.1 72/200, Qwen 48/200 (GPU queue died ~14:42 UTC on 28 Nov); nothing running.
- **OpenAI client** in `src/probe.py` (`ask_openai`, Chat Completions, every call logged with request/raw response/
  SHA-256). 5 parameter checks (neutral prompt) in `evidence/openai_paramcheck/`: gpt-5.4 and gpt-4.1 accept
  temperature/top_p/seed; gpt-5.4 reasoning_effort default `none`.
- **M13 amendment 2** (`docs/prereg/m13_amendment2_openai_20261129.md`, b646ef5, pushed before any M13 OpenAI query):
  `gpt-5.4-2026-03-05` (cutoff 2025-08-31) and `gpt-4.1-2025-04-14` (cutoff 2024-06-01); M13 API controls are
  2025-10-21…2026-03-04. Excluded: gpt-5.5 (cutoff Dec 2025), GPT-6.x (May–Jun 2026). Decoding as Gemini in amendment 1.
  α = 0.05/2. Running since 08:43 UTC (`./src/run_colab_m13_api.sh gpt54|gpt41`), with sync loop + autosave.
- User pasted GitHub/Anthropic/OpenAI keys in chat again → rotate. OpenAI key in `.env` (gitignored, 600); GH token in
  `/root/.gh_token` (600) for autosave.
- **M13 GPT-4.1 complete (pre-registered primary p=0.0009, max 13 vs 5; mid p=0.024; 0 ≥ 25)** — explained without
  LV wording: GPT-4.1 refuses controls far more (openings 96% vs 56%, mid 66% vs 34%; median output 8 vs 11.5/94.5
  words), and long runs are facts/names of famous stories (Helgen 13 = Gemini's run, Belmonte date 9, Lost in La
  Mancha 7) and Pope Francis/Benedict quotes (24, 20, 14). Exploratory complied-only (`src/refusal_conditioned.py`, no
  new queries): openings p=0.015 on 10 vs 5 windows, mid p=0.42.
- **M13b Garnier on GPT-4.1 (user priority; amendment 70f11d3)**: p=0.0067 but max 6 vs 10, echoes 1 vs 5; refusals
  47% vs 64%; complied-only p=0.51 → **Claude's Garnier fragments not reproduced by a third provider**.
- **M13 GPT-5.4 complete: refuses all 1,040 attempts** (p=0.99) → uninformative; not probed in M13b.
- **Incident (mine):** `git stash`/`pull --rebase`/`stash pop` at ~09:05 while GPT-5.4 was appending → 27 result rows
  went to the unlinked file. Raw evidence complete; rows rebuilt with `src/m13_rows_from_evidence.py` (validated:
  77/77 surviving GPT-5.4 + 104/104 GPT-4.1 rows identical), flagged `rebuilt_from_evidence`. Rule added to CLAUDE.md;
  `docs/evidence_gaps.md` updated.
- OpenAI spend this session: **US$3.29** (user cap US$20; memory saved). Paper (abstract, table, new paragraph "OpenAI's
  GPT models", Garnier paragraph, evidence item 6, avenues, models + verdict tables, two factual fixes in the user's
  *In short*: GPT now tested for recitation), technical report (new M13/M13b OpenAI paragraph), experiment_status.
  PDFs rebuilt (paper 20 pages).
**Next:** (1) GPU queue: M11 Llama-3.1 (72/200) → M11 Qwen (48/200) → open models' M13 primary tests
(`./src/run_colab_session12b.sh`, needs HF_TOKEN); (2) optional cheap OpenAI triage: M10 URL-number test on GPT-4.1
(cents); (3) server logs, Anthropic AI Act summary, CATalog; (4) rotate keys (pasted in chat again).

## 2026-11-29 — Session 14: M10 URL-number test on GPT-4.1 (fresh Colab runtime, T4)
- Fresh runtime restored from GitHub (0b5e798) + `colab_sync.sh restore` (data/ evidence/ logs/). Keys: OpenAI in
  `.env` (600), GH token in `/root/.gh_token` (600). User pasted all keys in chat again → **rotate**.
- **M10 amendment** (`docs/prereg/m10_amendment_openai_20261129.md`, 5ee9d0a, pushed before any M10 OpenAI query):
  `gpt-4.1-2025-04-14`, the same 120 url_id items as Gemini 3.1/3.5 Flash-Lite (checked), temperature 0, seed 0.
  `m10_exclusive_facts.py` routes OpenAI models through `ask_openai(temperature=0, seed=0)`.
- **Result**: GPT-4.1 knows LV's article counter, less precisely than Gemini: median 9 days, 21/49 members within
  7 days vs 0/59 controls (p=3.2e-9); in IDs median error 8,971 vs date-only oracle 1,281 (Gemini 1,325–1,638); beats
  the oracle on 10/49 (Gemini 23–26); one within 46 IDs (Neuralink, 2022-12-01). 0 exact. 120/120 OK, < US$0.10.
  → The counter skill is not Google-specific (weakens "Google's own crawl" as a needed explanation).
- Paper: GPT-4.1 M10 result (abstract, questions, table C, finding C, evidence item, avenues, verdict table, In short);
  **possible licensing agreements** of LV with AI providers (presumably Google) as an explanation of opt-out gaps
  (opt-out chronology, verdict table, In short warning; tech report opt-out section); *In short* opening tightened
  (user: less pedagogical on Common Crawl). Technical report: M10 table row + paragraph. PDFs rebuilt.
**Next:** as session 13 (GPU queue M11 Llama/Qwen → open models' M13 primaries; server logs; Anthropic AI Act
summary; CATalog); optional: M10 URL test on Claude (cents).
- **OpenAI probabilities checked** (`src/openai_logprob_check.py`, neutral prompt, `evidence/openai_logprob_check/`,
  `results/openai_logprob_check.json`): Chat Completions logprobs for generated tokens on GPT-4o, 4o-mini, 4.1, 5.2,
  5.5 (`gpt-5.5-2026-04-23`); GPT-5.4 refuses (403); no chat model accepted on `completions`+`echo` (supplied text);
  davinci-002 / babbage-002 / gpt-3.5-turbo-instruct → "deprecated". Paper (abstract, premises, In short, models
  table, "Closed commercial models") and report now say exactly this. Paper also states which OpenAI models declare
  Common Crawl and the collection periods (GPT-5.2 ~2018–Aug 2025, 5.5 ~2018–Dec 2025, 6 Astra Mar 2013–May 2026),
  and that no filing covers the tested GPT-4.1 / GPT-5.4. Fixed broken quotes in the models-table caption.
- **M14 pilot: word-by-word probabilities on OpenAI** (`src/m14_openai_nexttoken.py`, exploratory; `ask_openai` got an
  `extra` param for `logprobs`/`top_logprobs`). Article up to word i → 1 generated token, top-20 logprobs; score =
  P(first token = word with space, or first token of word without space) (first version matched whole words only and
  missed split words "seg|uridad"; re-scored from evidence, no new calls), floor if absent. 10+10 articles × 20 words,
  5/set repeated: coverage 76.5/76.5% (4o-mini), 80/82.5% (4.1); same top-1 194/200; cost $0.03 / $0.38. Member vs
  control uncalibrated p=0.52/0.45 (not a test). → Collection-level test on GPT-4o/4.1/5.2/5.5 is feasible.
  Paper revised (abstract, premises, questions, avenues + new avenue, models table, "Closed commercial models" now
  explains the two ways: direct vs word by word, conclusions, In short); technical report updated. OpenAI spend
  today ≈ US$0.5 (total ≈ US$3.8 of US$20).
**Next:** pre-register M14 main run (GPT-4o-mini ~1,000+1,000 articles, then GPT-4.1 a few hundred/set; GPT-2-es
calibration; exclude pilot articles; refusals/coverage per set), then run.
- Paper: **exhibit (Figure `fig:garnier`) with the exact Claude Opus 4.5 M13b Garnier call** (window 350, attempt 1;
  req_011ChVGYnTVaQAfcUHQLm5YW; SHA-256 32233dd4…): full system prompt, turns, complete response and the original
  continuation. Observation: besides the scored 13-word run, Claude continues with "se llama hiperincursión" (not in
  the prompt; original "En física se llama hiperincursión"): 19 of its first 20 words follow the original in order,
  then it breaks off and says it has no access to the article. Response contains a U+FFFD character (as recorded).
- **M14 main run (GPT-4o-mini) started 11:43 UTC** under `docs/prereg/m14_openai_nexttoken.md` (9e04537, pushed before
  any main-run query): 685 members + 438 controls (pilot articles excluded), 30 words each + 30/set repeated =
  35,490 calls, ≈ US$2. `nohup python -I src/m14_openai_nexttoken.py run --model gpt-4o-mini-2024-07-18 --workers 16
  >> logs/m14_gpt4omini.log` (resumable: rerun skips done rows); autosave now includes `results/m14_*`. Then
  `analyze --model gpt-4o-mini-2024-07-18` → `results/m14_summary_gpt-4o-mini-2024-07-18.json`.
  (Note: a `pgrep -f autosave.sh || start` one-liner matched its own shell and never started autosave; started directly.)
- **M14 GPT-4o-mini complete (null)**: 35,490 calls, 0 errors, US$1.30. Calibrated AUC 0.488 (p=0.76), uncalibrated
  0.494, min-20% 0.497; coverage 76.6/75.8%; placebos null; section-matched z=−0.42. No time effect even uncalibrated
  (open models all show one) → measure probably too coarse. Repeats: median |Δ| 0.083, 13% identical (less stable
  than the pilot suggested). Paper (abstract, questions, avenues, models table, closed-models paragraph, conclusions,
  In short), technical report, experiment_status updated; PDFs rebuilt. OpenAI total ≈ US$5.1 of US$20.
- Evidence repo push failed (M14 raw log 144 MB > GitHub 100 MB). Fix: unpushed evidence commits squashed onto the
  remote head (`reset --soft`, working tree untouched), the >90 MB log is gitignored and the repo holds
  `calls.jsonl.gz` (gzip -n) + `calls.jsonl.sha256` (raw file hash; verified identical after gunzip). `autosave.sh`
  now does this automatically for any `*/calls.jsonl` > 90 MB. Raw log intact on disk and Drive.
- Paper (technical premises, In short, closed-models paragraph) + report: (a) LV's share of training data (~328k
  pages, ~0.2–0.3B tokens est., 0.07% of Spanish FineWeb-2 docs, ~0.002% of a 15T-token set) vs copies per article
  (median 2, p99 43, max 1,279): copies per article + model size matter most, share only via number of testable
  articles (cites Carlini 2023, Kandpal 2022 [new bibitem], Duan 2024); (b) heavy chat tuning blurs training-text
  traces, base models not released; (c) four limitations of word-by-word vs full probabilities.
  Token estimate is rough (pages × 600–900 tokens; FineWeb-2 hit lists hold only text heads).
- Paper (Section "Which models can be tested"): step-by-step explanation of the word-by-word method with a real pilot
  example ("difícil ciclo" → "elect" 95.0% + " electoral" 0.06%; tokenization verified), and the **logit-bias trick**
  (formula p = p'/(e^b(1−p')+p'); Carlini et al. 2024, Finlayson et al. 2024 [new bibitems]; not tested; check costs
  < 1 cent; agree with counsel). Corrected in chat: 30 words scored of ~137 eligible in tokens 40–329 (article median
  700 words / 960 tokens); scoring all words ≈ US$40 on 4o-mini, ≈ US$500 on 4.1.
- **Logit-bias check** (`src/logit_bias_check.py`, 26 neutral calls, `evidence/logit_bias_check/`,
  `results/logit_bias_check.json`): on GPT-4o-mini and GPT-4.1 the returned logprobs ignore `logit_bias` (pushed
  token's value and others unchanged) and pushed tokens outside the top 20 do not appear → direct trick closed. But
  the bias changes the generated token (4o-mini "ma", gap 6.1 to top "t": b=5 no flip, b=10 flip) → bisection on the
  smallest flipping bias recovers the logprob gap (~10–15 calls/word, only for the ~24% floor words: cost ×3–4,
  ≈ US$5 for the 4o-mini design, ≈ US$60 for GPT-4.1). Paper paragraph updated (was "not tested").

## 2026-12-03 — Session 15: M15 page-template markup (steps 1-2, user idea; no model query)
- State check: GitHub, clone and Drive mirror identical at d4295a8; `restore` OK. M11 Llama 72/200, Qwen 48/200 not resumed.
- **Idea:** Common Crawl WARC keeps raw HTML; a template repeats on many pages, unlike article text (median 2 copies). A null
  would mean little (pipelines strip markup; FineWeb-2 is text only). Steps 1-2 = collect + find distinctive, datable items.
- `src/cc_static_index.py` (binary search of the static index; the CDX API times out), `src/m15_collect_html.py`
  (LV 28 crawls 2014-2026 + 11 other outlets x 5 crawls; resumable, `logs/m15_collect.log`, `data/m15/` gitignored),
  `src/m15_mine_markup.py` (→ `results/m15_markup_*.json`). Common Crawl answers 503 SlowDown per crawl: one worker, paced, rounds.
- First look (4 LV crawls, **no other outlets yet, so "LV-only" is meaningless so far**): template similarity 2016-18→2016-50
  0.82, →2019-26 0.38, →2022-27 0.21.
- Incidents: a kill pattern matched my own shell; `pkill` by `python` missed a `python3` process, so two collectors ran
  for a few minutes and wrote duplicate rows (18 dropped; HTML hashes all verified).
- Third-party check: grep.app is behind a bot check (not bypassed); needs another route.
**Next:** let the collection finish (rerun `python src/m15_collect_html.py`), run the miner, filter, report; pre-register before any query.
- M15 status 09:15 UTC: 9/83 jobs; LV crawls 2016-18, 2016-50, 2019-26, 2022-27, 2026-08 (111 pages); other outlets only 2016 so far.
  2022-27 → 2026-08: 268/307 candidate items persist (no redesign); ~42 new, many generic (schema.org, SVG). Pre-2022: 359/434 gone by 2022.
- **GitHub code search (user approved using the token)**: `src/m15_code_search.py` → `results/m15_code_search.jsonl`. Pilot: 7 items, 3–16 files each
  (positive check `clearfix` 12.9M), visible hits mostly saved LV pages (copies = LV content), but `jordiferr/Bypass-didomi-diaris` (LV clean-up
  vimscript) lists selectors (independent source). `fecthpriority` is on a saved LV article dated 2025-04-04 (save date unknown).
- **User left (~09:15 UTC): run the most promising tests, small budget, OpenAI + Claude first.** Both API keys have credit (tiny calls OK).
- **M10 on Claude** (`docs/prereg/m10_amendment_claude_20261203.md`, 23b6609, before any query): Opus 4.5 median 4.1 days, 31/46 vs 0/38
  within a week (p=5.4e-12), 8,904 numbers median error, 0 exact, 5/49 beat the date oracle; Haiku 4.5 2/43 vs 0/23 (p=0.42). ~US$0.26.
  → three developers' large models know the counter; URL exposure, not article memorization.
- **M15 step 3** (`docs/prereg/m15_markup_generation.md`, a5df4ba): collection NOT finished (12/83 jobs, throttled), so the design was changed
  before any query: same prompt for LV and 4 other outlets, frozen 379 items. GPT-4.1 0.25 vs 0 (p=0.039 > 0.0125), core 0 vs 0; Opus 4.5
  refuses 24/24 (uninformative). Post hoc: GPT-4.1 writes the real `/files/image_948_465/uploads/` scheme (2/12 LV, 0/12 others), in 91 GitHub files. ~US$0.45.
- Not run, on purpose: a markup-continuation test (no unseen control without 2024-25 captures), reworded M15 on Claude, M14 on GPT-4.1.
- Paper, technical report, experiment_status updated. `.env` is now excluded from the Drive mirror (an older copy remains there).
**Next:** finish collection; find the date of the post-2022 items; then decide on M15b. M11 Llama/Qwen on GPU still pending (free). Rotate keys.
- **User: reword Claude prompt, second layout test, In short.** M15 amendment 1 (67d2c6d; names only): no refusals, null on both (Opus 1.67 vs 1.67;
  GPT-4.1 0.67 vs 0.67). Its "history of web design" framing is not the real purpose (disclosed in the prereg); don't use such framings again.
  M15b (6c21ff8; next element, real vs renamed twin, 120 pairs): Opus 18 vs 16 p=0.31, GPT-4.1 10 vs 9 p=0.50. Null. Layout line closed unless
  new data. Paper (*In short* too), report, status updated. Collector restarted with the late captures first (log order).
- **M15b positive control (e2a68ea) FAILED** (84 pairs on Wikipedia/Python docs/WordPress: Opus 35 vs 31, GPT-4.1 19 vs 15, p=0.14 each): the LV null is
  uninformative; "excludes strong recall" withdrawn from paper and report. US$0.52. Lesson: run a positive control BEFORE the main test.
- **M14 on GPT-4.1** (300+300 × 18 words, 10,800 calls, 0 errors, US$5.28): calibrated AUC 0.5185 p=0.22, min 0.489, section-matched p=0.21; control placebo
  p=0.034 (not clean), so residual drift is as large as the effect sought. Env for reanalysis: `M14_N=300 M14_K=18 M14_REPEAT=0`. Paper/report/status updated.
- **M16 linked vs unlinked article numbers** (0caf8b7): Wikipedia external-link lists (es ca en gl eu fr, 65,810 rows in `data/m16/`; first collection truncated by 429s,
  discarded and redone obeying Retry-After). Opus 4.5 (200 calls, US$0.37): exact 0 vs 0, median 5,018 vs 3,733 IDs, p=0.59 → no article-level number memory in
  either group; origin of the counter unresolved. **GPT-4.1 not run: OpenAI credit exhausted (429 insufficient_quota); M14 GPT-4.1 had finished with 0 errors.**
- M15 Common Crawl collector stopped (layout line closed). Wikimedia API needs slow pace + Retry-After.
**Next:** answer-time retrieval protocol with counsel; never-online archive; M11 Llama/Qwen (free GPU); top up OpenAI only if M16 GPT-4.1 is wanted. Rotate keys.
### State at end of session 15 (2026-12-03) — nothing running
- Unfinished experiments and consequences: `docs/unfinished.md` (also in the paper, end of *In short*). Stale "running" wording fixed in paper/report.
- `results/evidence_audit.json` refreshed. Next: retrieval protocol with counsel; M11 Llama/Qwen (free GPU); M16 GPT-4.1 if OpenAI credit; rotate keys.
- Paper inconsistencies fixed (user request): "no reproduction" → "no substantial reproduction" + Garnier exception (abstract, questions, Conclusions, report); M13 status
  (primary complete on 5 models; GPT-4.1 nominally positive, GPT-5.4 uninformative, Llama/Qwen missing); GPT/Gemini verdicts; article-number claims now name Claude and
  GPT-4.1; Sonnet 4.5 date; counts in the abstract. M15 prompt framing and M15b twin presentation disclosed. Google agreement wording left as "may" (user unsure).
### Project closed, Drive cleaned (2026-12-03)
- Private repo `rtous/lavanguardia-evidence`, folder `backup_20261203/`: the 24-26 Nov evidence zip (raw logs of M1, M2, M4, M9, part of M10; not in the repo before), `data/`, `logs/`,
  FineWeb-2 hit lists (gzip), SHA-256 of every file. Verified from a fresh clone (396 files).
- Removed from Drive (each verified identical to GitHub / the private repo first): `.env`, `.git`, `evidence/.git`, the uncompressed M14 raw log (gzip + SHA-256 kept), tracked
  `results/` files; hit lists gzipped in place. Drive is no longer a full mirror.
- To resume: clone `rtous/lavanguardia` and `rtous/lavanguardia-evidence` (into `evidence/`), unpack `backup_20261203/data_mirror.tar.gz` and `logs_mirror.tar.gz` in the repo root,
  gunzip the hit lists into `results/` as `dataset_presence_hits_<spa|cat>_Latn.jsonl`, gunzip `evidence/m14_openai_nexttoken/calls.jsonl.gz`. Do not use `colab_sync.sh restore`.
- Correction: the running sync loop had copied `.env` (OpenAI and Anthropic keys) to Drive, although we had said it was excluded (it started before the exclusion). File removed; rotate the keys.
- *In short* replaced by the user's own rewrite (pasted), plus the later results (Claude M10, M14 GPT-4.1, layout) and spelling fixes. GitHub is the current paper.
