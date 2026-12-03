# Experiment status (updated 2026-12-03, session 15)

**Unfinished experiments and their consequences: see `docs/unfinished.md`** (it supersedes any "running" or "resuming" wording below).

Exploratory phase: the aim is to find viable avenues, not to finish every experiment. For each experiment: what was
done, why it is incomplete (if it is), what that implies, and whether finishing it is worth it.
Full methods and statistics: `docs/technical_report/technical_report.pdf`. Session history: `PROGRESS.md`.

Legend for "worth finishing": **Yes** (cheap and informative), **Only if** (conditional), **No** (low expected value).

## Provenance

| Experiment | State | Why incomplete | Implication | Worth finishing? |
|---|---|---|---|---|
| Common Crawl presence (`src/cc_fetch.py`) | Done | — | Full LV text is in every crawl 2019–Mar 2026 | — |
| robots.txt history (`src/robots_history.py`) | Done | — | AI opt-out of news only from 2026-03-17 | — |
| FineWeb-2 presence (`src/dataset_presence.py`) | Done (Catalan + Spanish 100%, 2026-11-26, Colab) | — | 310,502 Spanish + 17,947 Catalan LV pages; 82% of our 2020–23 members, 45% of La Contra, 0 controls | — |
| LV URL mentions in FineWeb-2 (`src/m10_url_mentions.py`) | 1 of 146 Spanish files | Enough for an estimate | ~20k written-out LV URLs, all on third-party pages | **No** |

## Extraction and recognition (black-box)

| Experiment | State | Why incomplete | Implication | Worth finishing? |
|---|---|---|---|---|
| M1 verbatim continuation, random sample | Done: Opus/Sonnet 4.5, Gemini 3.1 Flash-Lite (60+60); Gemini 3 Flash 47 members, no controls | Gemini free quota (20/day); Anthropic credit exhausted | No reproduction anywhere (max 7–13 words, generic or quoted) | **No** |
| M1 on La Contra | Haiku 4.5 (100), Sonnet 4.5 (65), Opus 4.5 (70), Sonnet/Opus 5.5 (100/99) | Anthropic credit exhausted | Even the most-reposted series is not reproduced | **No** |
| M9 sentence-by-sentence (Su et al.) | Llama-3.1-8B base only (La Contra 100+41, random 31) | Local compute time; paid APIs declined | No sentence reproduced | **Only if** a triage signal flags a model, then on that model with a paid key (~$100/model at scale) |
| M11 NYT-style extraction (role-play + 110-word opening + best-of-10; supersedes M9 role-play) | Pre-registered (`docs/prereg/m11_nyt_style.md`, 6e3be81). **Salamandra-7B-Instruct complete (200/200)**; Qwen2.5-7B-Instruct 48/200 (resuming in `src/run_colab_session12.sh`); Llama-3.1-8B-Instruct not started (needs HF token). Raw records lost for Salamandra rows 22–199 and Qwen rows 0–47 (Drive full, 2026-11-28); custody re-run 2 reproduced 12/12 exactly, then **stopped** (user decision: rows reported with the gap note, `docs/evidence_gaps.md`) | Qwen running (10:30 UTC), then Llama | **Salamandra: null** (`results/m11_summary.json`): La Contra median 3 vs 3, max 10 vs 8, p=0.43; random median 4 vs 4, max 15 vs 6, p=0.38. The one 15-word run is the article's subtitle, which is inside the prompt (copied from the prompt, not memorized) | Yes: Qwen ~4 h, Llama ~5 h on a T4 |
| M2 DE-COP / M2b pairwise | Done (Claude 4.5 ×3, Gemini 3.1 Flash-Lite) | — | Invalid as evidence: models spot AI rewrites even on unseen text | **No** |

## Answer-time retrieval

| Experiment | State | Why incomplete | Implication | Worth finishing? |
|---|---|---|---|---|
| M4 Gemini URL tool | Done (25 controls × 2 prompts × tools on/off) | — | Fetcher blocked by the site; no reuse; Gemini invents "literal" paragraphs attributed to LV | — |
| M4 search grounding / consumer products | Not run | Billing (Gemini Search), accounts and a counsel-agreed protocol for ChatGPT search, Perplexity, Claude/Gemini web | Untested | **Yes**: low cost (subscriptions), directly observable, separate legal act |

## Token probabilities and collection-level tests (open-weight models)

| Experiment | State | Why incomplete | Implication | Worth finishing? |
|---|---|---|---|---|
| M5 per-article scores + drift calibration | Done (Qwen2.5, Llama-3.1, Mistral, Gemma-2; GPT-2-es and XGLM references) | — | Weak, non-robust signals (AUC ≈ 0.53 after calibration) | — |
| M6 dataset inference (matched, placebos, pre-registered combination) | Done | — | Only Gemma-2 survives matching; explained by knowledge of events (M7) | — |
| M7 neighbour (rewrite) gap | Done (60+60) | — | No wording-specific signal on any model | — |
| M8 Llama-3 vs 3.1 difference-in-differences | Done | — | p = 0.007 in the predicted direction, but knowledge of events can explain it | — |
| M8 + neighbour gap (wording only) | First run done | — | Predicted direction, p ≈ 0.07 (not significant) | — |
| Pre-registered replication of M8 + neighbour (`docs/prereg/`) | Done 2026-11-26 on Colab (transformers nf4; deviations committed before scoring) | — | Same direction/size as run 1 (+0.12 SD) but p=0.097 / 0.067, check clean (0.57): **not confirmed**. 3/811 passages dropped (no 3 valid rewrites). `results/did_neighbour_rep.json` | Done |
| Salamandra-7B base (BSC; `src/run_colab_salamandra.sh`, int8 on T4) | Done 2026-11-26 | — | Probabilities: faint trace (in-FW2 vs post-cutoff calibrated AUC 0.564), as Apertus. Q→A: 2/90 in-FW2, 3/112 not found, 2/76 controls (no recall). URL number: median 65 days, 12/245 ≤7 d vs 0/300 (p=6e-5): URL exposure, weaker than Gemini | Done |
| Larger open-weight models (70B+) | Not run | Do not fit on the laptop; disk nearly full | Memorization grows with size, so all our open-model nulls are on small models | **Yes, if** the collection-level route is pursued (rented GPU, ~$100–300) |
| Dataset inference with same-period never-crawled controls | Not run | Needs the licensed archive | Would remove the time confound that limits M6/M8 | **Yes**: highest-value design once the archive arrives |

## M10 newspaper-only knowledge (triage)

| Experiment | State | Why incomplete | Implication | Worth finishing? |
|---|---|---|---|---|
| URL / byline / box heading / cloze items | Done on Gemini 3.1 Flash-Lite + 4 local models (60 per group) | — | Exact answers at control rate; cloze guessable from context | — |
| URL number as a date | Gemini 3.1 Flash-Lite, 3.5 Flash-Lite, 3 Flash (20 items) + 4 local | Gemini 3.5–3.8 Flash: 20 requests/day; 2.5: closed; 3.1 Pro: no free tier; Gemma-4: thinking model returns empty answers | All reachable Gemini models know LV's article counter to within days; open models do not. Explainable by third-party URL mentions | **No** (triage signal already obtained; more models would cost money or days) |
| Same-period control with other outlets | Collector written; 28 El Periódico titles + 2,693 (date, ID) pairs | Common Crawl index too slow; FineWeb measurement already answered the question | — | **No** |
| **M12 reverse URL test** (number + date → headline; pre-registered `docs/prereg/m12_url_reverse.md`) | **Done on both models**: Gemini 3.5 Flash-Lite and replication on 3.1 Flash-Lite (117 member + 95 control same-day pairs each) | — | **Null, replicated**: 3.5 FL pair score +0.006 p=0.053, vs controls p=0.25; 3.1 FL +0.004 p=0.26, vs controls p=0.50; 0 answers near the true headline. Gemini knows the counter's pattern, not which article has which number. 816 rows lack raw evidence: re-run in progress (free tier quota: 61 + 40 of 852 done) | Re-run: finish after quota reset (`./src/run_colab_rerun_custody.sh api`) |
| **M13 NYT-style extraction of the 20 most-copied articles** (245–1,279 FineWeb-2 copies; windows every 300 words + end; pre-registered `docs/prereg/m13_most_copied.md` cfd73ec, API amendment 228d468) | **Salamandra-7B-Instruct complete** (44 windows + 20 offset controls; base rate M11 controls). **Gemini 3.1 Flash-Lite complete** (paid credit after the free quota): openings vs 40 controls p=0.15 (max 13 vs 9), mid p=0.56, 0/1040 RECITATION. **Claude Opus 4.5 complete**: opening vs 40 controls p=0.052 (α=0.025, n.s.), mid p=0.19, long runs = Pope/Benedict quotes. Gemini resumed with paid credit 10:50 UTC. **Llama-3.1 complete** (null so far: mid windows vs offset controls p=0.59, max 11 vs 12; primary test waits for Llama's M11 controls). **Qwen2.5 complete** (null so far: mid p=0.055, max 9 vs 6; primary waits for Qwen's M11 controls). Follow-up **M13b** (dense Garnier probe, `docs/prereg/m13b_garnier_dense.md`) running on Claude + Gemini | — | **Salamandra: null**: vs M11 controls p=0.57 (max 10 vs 8), vs ordinary members p=0.62, mid windows vs offset controls p=0.31; 0 runs ≥ 25 or ≥ 15 words; top article (1,279 copies) max 4 words. **Gemini (partial, no test yet)**: one 26-word run = Pope Francis's own quote in the 2014 interview ("lata de sardinas, aunque sea de cristal"), widely quoted elsewhere crediting LV → memorized famous quotation, not LV's wording; next 14 (Benedict XVI quote), 13 (name + title). 0/483 RECITATION stops | Yes: Gemini cents/free; Claude ≤ US$10 |
| **M13b dense probe of the Garnier interview** (follow-up of an M13 observation; pre-registered `docs/prereg/m13b_garnier_dense.md`, eb21011) | **Claude Opus 4.5 complete**; Gemini 3.1 FL running | Gemini | **Claude: Garnier > 4 La Contra controls**, median 4 vs 2, max 13 vs 10, p=0.0046 (p=0.0012 dropping runs found in the prompt); 13-word run "permite anticipar el presente a través de la memoria del futuro. En física". Suspicious, not proof: one article, non-independent windows, short runs Gemini (complete): **null**, p=0.41 | Done (M13c below) |
| **M13c dense probe of the next most-copied La Contra interviews** (Gérvas 490, wi-fi 373, L'Ecuyer 247 copies; pre-registered `docs/prereg/m13c_lacontra_dense.md`, 822a8d3) | **Complete** on Claude Opus 4.5 and Gemini 3.1 FL | — | **Claude: null**, article-level p=0.38 (3 vs 8), window p=0.53, max 7 vs 10, 0 runs ≥12; with Garnier p=0.19 (not confirmatory). Quote-flag artifact on L'Ecuyer (odd number of " in crawled text); ignoring the flag: p=0.069 (exploratory). **Gemini: null**, p=0.91 (members below controls). → Garnier signal does not generalize | — |
| URL number in IDs, not days (`src/m10_id_error.py`, exploratory) | Done | — | Gemini = ideal date-only guesser over ~1,500 dated URLs (median 1,325 vs 1,281 IDs); open models 65–900 days. 2 near-exact hits (±3 IDs; p≈0.04, not prereg.). **Suspicious, unproven** | Follow-ups: linked vs never-linked articles, Gemma vs Llama/Qwen same size, GPT/Claude, other outlet, post-opt-out IDs |
| **M13 / M13b on OpenAI** (amendments `m13_amendment2_openai_20261129.md`, `m13b_amendment1_openai_20261129.md`) | **Complete**: GPT-5.4 (cutoff Aug 2025) M13; GPT-4.1 (Jun 2024) M13 + M13b. US$3.29 total | — | **GPT-5.4 refuses all 1,040 attempts** (p=0.99): uninformative. **GPT-4.1**: pre-registered M13 primary p=0.0009 and M13b p=0.0067, but explained by refusing controls far more (openings 96% vs 56%) + facts of famous stories (Helgen, Belmonte, Pope quotes); complied-only (exploratory, `src/refusal_conditioned.py`): M13 mid p=0.42, M13b p=0.51. Garnier not reproduced. 27 GPT-5.4 rows rebuilt from evidence (stash incident) | **No** more OpenAI extraction. Lesson: report refusal rates per set and complied-only scores for every API extraction test |
| **M10 URL number on GPT-4.1** (pre-registered `docs/prereg/m10_amendment_openai_20261129.md`) | **Done** 2026-11-29 (120 items, temp 0, < US$0.10) | — | **Knows the counter, less than Gemini**: median 9 days, 21/49 within a week vs 0/59 controls (p=3e-9); median 8,971 IDs vs ideal guesser 1,281 (Gemini 1,325–1,638); beats guesser 10/49 (Gemini 23–26); 1 within 46 IDs. → Skill not Google-specific | Claude next (cents), if triage continues |
| **M14 word-by-word probabilities on GPT-4o-mini** (pre-registered `docs/prereg/m14_openai_nexttoken.md`, 9e04537) | **Done** 2026-11-29 (685 vs 438 articles × 30 words, US$1.30) | — | **Null**: calibrated AUC 0.49 (p=0.76), uncalibrated 0.49; placebos and section-matched null. No time effect even uncalibrated → measure probably too coarse | **Only if** cheap: GPT-4.1 (~US$10); better with the archive |
| La Contra question → answer recall | Gemini 3.5 Flash-Lite (202+76), Gemma-2 base | Other local models cancelled (weaker in all earlier tests) | No signal (7% vs 7%; hits guessable) | **No** |
| Collection fingerprint (La Contra format, LV house style in generated text) | Designed, not implemented | Session stopped | Cheap (≈30 generations per model per prompt); needs other outlets as controls | **Yes** as a free triage test, if triage continues |

## Not started

| Item | Needs | Worth it? |
|---|---|---|
| ~~Positive control~~ **Done** (see below) | — | — |
| OpenAI models | Recitation tests done (M13/M13b, session 13). URL-number test done on GPT-4.1 (M10, 29 Nov) | **Only if** triage continues: the URL test costs cents |
| Copyright traps | Publisher decision; protects only future content | **Yes** (no direct cost; start now) |

## Deadlines (see paper, "Which models can be tested at collection level, and until when")
- Collection-level (probability) tests: open-weight models only (Llama, Gemma, Mistral open, Qwen, DeepSeek, gpt-oss,
  Phi), or closed models through court-ordered expert access. Archive the exact open-weight versions now (repo
  commit + hashes); hosted services and licences can change.
- OpenAI prompt-probability models (davinci-002, babbage-002, gpt-3.5-turbo-instruct) shut down 2026-09-28: closed.
- Claude Sonnet 4.5 API retirement 2026-11-30 (black-box tests on it are already logged in evidence/). Gemini 2.5
  closed to new users. Consider a litigation hold for model versions relevant to a claim.

## Positive control (done 2026-11-26)
| Experiment | State | Implication |
|---|---|---|
| OLMo 2 (infini-gram lookup, `src/olmo_positive_control.py`) | Discarded after 42 articles | Its data is English-filtered: no LV articles, so unusable as positive control (usable as a known-negative) |
| Apertus-8B base, full FineWeb-2 scan (`src/positive_control_apertus.py`, `src/presence_selection_check.py`) | Re-run 2026-11-26: in-FW2 (563) vs post-cutoff, calibrated loss AUC 0.550 (p=0.003); Q→A 0/90. **Same-period in vs not-found is reversed on every model incl. the 2018 reference, also within year+section → FineWeb-2 membership is a selected split, not usable as an "unseen" control** | Strengthens the case for never-online archive articles as controls |
| Apertus-8B base (first run, 53% scan; superseded) | Done: probabilities on 1,143 + 253 articles, Q→A on 278 | A model trained (almost certainly, via FineWeb-2) on the articles shows no content recall (0/63) and only a faint calibrated collection-level trace (AUC 0.56 vs post-cutoff controls), the same size as Llama/Qwen/Mistral (0.54). Nulls are uninformative about training; faint traces are what training looks like. Caveats: Goldfish loss (no extraction test), FW2 membership assumed through Apertus's filters, same-period split diluted (scan 53%) |

## Added 2026-11-27 (session 11)
| Item | Status | Next |
|---|---|---|
| Evidence gap (VM lost before Drive upload) | Documented in `docs/evidence_gaps.md`; `src/evidence_audit.py` → `results/evidence_audit.json`; 911 rows without raw record | Chain-of-custody re-run under `docs/prereg/amendment_rerun_custody_20261127.md`: M11 done (117/117 identical); M12 partial (61 + 39 of 426, quota-limited) → resume `./src/run_colab_rerun_custody.sh api` |
| Crawlers other than Common Crawl (who fetched the articles, when) | Not started | Ask the publisher for server logs (user agents, dates) |
| AI Act training-content summaries (Art. 53) | **Done** (`docs/ai_act_summaries.md`): none names LV or any domain; OpenAI (GPT-5.2/5.5/6 Astra), Mistral Large 3, DeepSeek-V4 declare Common Crawl; xAI/Meta crawlers and Google-Extended never named in LV robots.txt | Retrieve Anthropic's summaries (trust portal); recheck when Gemini 3.5/3.6, Llama, Qwen summaries appear |
| CATalog (BSC) and other Common Crawl derivatives | Not checked | Scan for the newspaper's URLs, as for FineWeb-2 |
| Most-copied articles (FineWeb-2 `minhash_cluster_size`, all 328k LV pages; `src/fw2_cluster_sizes.py`) | **Done** (328,449 docs, 272,636 distinct articles: median 2 copies, p90 7, p99 43, 232 ≥ 100). Top 30 text-checked (`src/fw2_top_check.py`; 1 error page dropped) → top 20 with 245–1,279 copies in `results/fw2_most_copied.md` / `_checked.json`; top 200 in `results/fw2_most_copied.json` | Next: pre-register an extraction test on them with copy-matched post-cutoff controls |
| Per-article outliers across tests (`src/outlier_articles.py`) | Done: no article stands out (best member = best control: M1 13 vs 11 words, M11 10 vs 8, M9 5 vs 5); near-exact URL numbers not repeated by sibling Gemini models | Selection by past scores = regression to the mean; use copy counts instead |


## Added 2026-12-03 (session 15)
| Item | Status | Next |
|---|---|---|
| M10 URL number on Claude (prereg 23b6609) | **Done**: Opus 4.5 median 4.1 d, 31/46 vs 0/38 within a week (p=5e-12), 0 exact, beats date oracle 5/49; Haiku 4.5 null (p=0.42) | Other newspapers' counters; linked vs never-linked articles |
| M15 page-template markup (prereg a5df4ba) | **Done, negative/uninformative**: GPT-4.1 0.25 vs 0 items (p=0.039, alpha 0.0125), core 0; Opus 4.5 refuses 24/24. Post hoc: real image path scheme, explained by 91 GitHub files | Only with 2024-25 captures (post-cutoff template) and other-outlet pages; collector resumable (`python src/m15_collect_html.py`) |
| M15 amendment 1, names-only prompt (67d2c6d) | **Done, null**: Opus 4.5 1.67 vs 1.67 (p=0.44), GPT-4.1 0.67 vs 0.67 (p=0.36), core 0; no refusals | **No** |
| M15b next-element vs renamed twins (6c21ff8) | **Done, null**: Opus 4.5 18 vs 16 of 120 (p=0.31), GPT-4.1 10 vs 9 (p=0.50); 2026 items 0/4 | **No** (post-hoc `story-leaf-*` hits within chance) |
| M15b positive control (e2a68ea) | **Failed**: Opus 4.5 35 vs 31, GPT-4.1 19 vs 15 of 84 (p=0.14 each) on Wikipedia/Python docs/WordPress → M15b says nothing about LV | **No** (layout line closed) |
| M14 on GPT-4.1 (amendment 1, e2a68ea) | **Done, not significant**: 300 vs 300, calibrated AUC 0.5185 (p=0.22), US$5.28; control placebo not clean (p=0.034); sport AUC 0.70 (1 of 7 sections) | **No** without the archive |
| M16 linked (Wikipedia) vs unlinked article numbers (0caf8b7) | **Opus 4.5 done, null**: exact 0 vs 0, median error 5,018 vs 3,733 IDs (p=0.59). **GPT-4.1 not run** (OpenAI credit exhausted, 115 failed calls) | Only if credit: GPT-4.1 ~US$0.10, `python src/m16_linked.py run --model gpt-4.1-2025-04-14` |
