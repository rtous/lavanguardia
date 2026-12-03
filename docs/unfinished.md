# Unfinished experiments and their consequences (state at 2026-12-03, end of session 15)

No job is running. Nothing unfinished changes a stated finding; it limits how widely some nulls apply.

## Incomplete runs
| Experiment | Done / planned | Why it stopped | Consequence | To finish |
|---|---|---|---|---|
| M11 NYT-style extraction, Llama-3.1-8B-Instruct | 72/200 (60 La Contra members, 12 of 60 controls; no random articles) | VM lost 28 Nov; not resumed | **No M11 result for Llama** (12 controls are too few). M11's null rests on Salamandra only | `HF_TOKEN`, `./src/run_colab_session12b.sh` (free T4, hours) |
| M11, Qwen2.5-7B-Instruct | 48/200 (La Contra members only, no controls; those 48 rows have no raw record) | same | **No M11 result for Qwen** | same |
| M13 most-copied articles, Llama-3.1 and Qwen2.5 | 64/64 windows each, but the pre-registered **primary test needs each model's M11 controls** | M11 not finished | Only the secondary test exists (middle windows vs offset controls: p=0.59, 0.055). Claims "M13 done, at control level" on these two are provisional; complete: Salamandra, Claude Opus 4.5, Gemini 3.1 FL, GPT-4.1, GPT-5.4 | finish M11, rerun summary |
| M16 linked vs unlinked article numbers, GPT-4.1 | 0/200 | OpenAI credit exhausted (115 calls failed) | M16's null is for **Claude Opus 4.5 only**; nothing is known for GPT-4.1 | credit, ~US$0.10: `python src/m16_linked.py run --model gpt-4.1-2025-04-14` |
| M15 Common Crawl page collection | 22/83 jobs (251 pages), throttled; stopped on purpose | layout line closed | Item list was frozen on 111 LV pages from 5 captures and is not shown to be LV-exclusive; no 2024-25 template, so **no real post-cutoff control**. Layout tests are uninformative anyway (positive control failed) | `python src/m15_collect_html.py`: not recommended |
| M14 on GPT-4.1 | Complete as amended (300+300 articles, 18 words) | budget | Smaller than the GPT-4o-mini design (685+438, 30 words), no repeatability check, one placebo not clean (p=0.034): does not exclude an Apertus-size effect (AUC 0.55) | not worth it without never-online controls |
| M12 custody re-run (Gemini) and M11 custody re-run 2 | partial | dropped by decision (28 Nov) | Rows without raw records stay reported with the note in `docs/evidence_gaps.md` | no |
| M1 (Gemini 3 Flash; Opus/Sonnet 4.5 La Contra), M9 (one model), M10 on Gemini 3.5-3.8 Flash and Gemma-4 | partial | quota / credit / time | Narrower model coverage; conclusions do not depend on them. Sonnet 4.5 is no longer listed by the API, so it cannot be completed | no |

## Never started
| Item | Consequence |
|---|---|
| Answer-time retrieval on ChatGPT, Claude, Perplexity | **The main gap for OpenAI and Claude**: we can say nothing about this use. Needs accounts and a protocol agreed with counsel |
| Collection test with never-online articles (archive), large open models | Collection-level results stay confounded with time/events; no sound statement of training use |
| Server logs, Anthropic's AI Act summaries, CATalog scan, collection fingerprint, other newspapers' counters, GPT-4.1 bisection | Provenance and triage gaps only |

## Effect on the overall conclusion
Unchanged: no proof of training use; nulls bound memorization, not training. Gaps make the null narrower (M11 on one model), not the positives weaker.
