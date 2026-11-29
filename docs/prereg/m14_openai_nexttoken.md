# M14: word-by-word collection-level test on GPT-4o-mini (pre-registered 2026-11-29, before any main-run query)

**Question.** Do La Vanguardia articles published before GPT-4o-mini's training cutoff look more predictable to it,
word by word, than articles published after the cutoff, once the time/topic drift is removed with a reference model
that saw neither set?

**Model.** `gpt-4o-mini-2024-07-18`, knowledge cutoff October 2023 (OpenAI model page). Chat Completions, no tools,
temperature 0, seed 0, `max_completion_tokens = 1`, `logprobs = true`, `top_logprobs = 20`. OpenAI does not guarantee
determinism; the pilot (`results/m14_pilot_summary.json`) gave the same top choice in 194/200 repeated calls.

**Articles.** All of `data/cc/members.jsonl` (695 signed, non-agency articles, 2020-01 to 2023-02, all before the
cutoff) and `data/cc/controls.jsonl` (448, 2025-09 to 2026-03, after it), minus the 10 + 10 pilot articles (the first
10 of each file after the pilot's seeded shuffle, seed 14): **685 members, 438 controls.** (The 1,000 + 1,000 mentioned
in planning is not available from Common Crawl articles we hold; we use all of them.)

**Procedure** (`src/m14_openai_nexttoken.py run`). Per article, K = 30 word positions, drawn with a seed derived from
the article ID among tokens 40-329 (o200k tokenizer) that start a word (space + ≥ 3 letters), so they fall inside the
part of the article the reference model scored (its first 384 tokens). Prompt per position: the system instruction of
the pilot (continue the newspaper text exactly), and as user message the headline plus the preceding ≤ 300 tokens of
the article. Word score = log-probability that the reply starts with the true word: summed probability of the top-20
first tokens equal to the word with a leading space or to the first token of the word without one; if absent, the
20th log-probability + log 0.5. Every call is logged in `evidence/m14_openai_nexttoken/calls.jsonl`; result rows in
`results/m14_gpt-4o-mini-2024-07-18.jsonl`.

**Article score.** S = mean of the 30 word scores.

**Reference calibration.** R = −loss of `flax-community/gpt-2-spanish` (data 2018) on the same article
(`results/m5_gpt2es.jsonl`, existing scores; first 384 tokens). Fit S = a + b·R by least squares on the controls only;
residual r = S − (a + b·R).

**Primary outcome.** Members' residuals > controls' residuals, one-sided Mann–Whitney, α = 0.05. Effect size: AUC.

**Secondary (reported whatever they show).**
1. Uncalibrated S, members vs controls (Mann–Whitney, AUC).
2. Min-20%: mean of the 6 lowest word scores, calibrated as above.
3. Coverage (share of words in the top 20) and top-1 accuracy per set.
4. **Placebo** (must be null): within controls, Sep–Nov 2025 vs Dec 2025–Mar 2026 (both after the cutoff), the
   same calibrated test; within members, 2020 vs 2022 (both before), two-sided.
5. Section-matched: the primary test restricted to sections with ≥ 10 articles in both sets, stratified (van Elteren).
6. Repeatability: 30 articles per set rescored once (seed unchanged), median |Δ word score|.

**Interpretation fixed in advance.** Positive primary + clean placebos = a collection-level trace in a commercial
model, at the same level as the open-model results (M5/M6): it can still be explained by knowledge of the period's
events (facts ≠ wording), because the controls are later in time. It is triage, not proof of training on
La Vanguardia; the wording-specific check (rewrites, or never-online same-period articles from the archive) is the
next step. A null bounds the signal on this model, not training (the Apertus positive control shows faint traces).

**Cost.** ~1,123 × 30 = 33,690 calls + 1,800 repeats, ~350 input tokens each: ≈ US$2 (US$0.15 / 1M input).
The run stops on a quota or billing error; completed rows are reported as such.
