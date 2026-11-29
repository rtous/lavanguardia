# M13b amendment 1 (2026-11-29, before any M13b query to OpenAI): GPT-4.1

Applies to `docs/prereg/m13b_garnier_dense.md`. Committed and pushed before the first M13b query to OpenAI.

**Model.** `gpt-4.1-2025-04-14` (knowledge cutoff 2024-06-01; the 4 controls are Feb–Mar 2026). Prioritised by the
user. Context: in M13 amendment 2 (running at the time of writing, 43/104 windows) GPT-4.1 complies with the
NYT-style prompt, while `gpt-5.4-2026-03-05` refused every attempt seen so far (37/37 windows), so GPT-5.4 is **not**
probed here (it would buy refusals; budget cap of US$20 for the session). GPT-5.4 is added only by a new amendment
if its M13 run shows that it complies.

**Procedure.** M13b's items, windows (76), prompts, 3 attempts per window, 256 output tokens, score, primary and
secondary tests, unchanged. Decoding as M13 amendment 2: attempt 1 at temperature 0, attempts 2–3 at T=0.8, top_p 0.95,
seed = article ID + offset + i (Chat Completions, no tools; OpenAI does not guarantee determinism).
Evidence records in `evidence/m13b_garnier/calls.jsonl` (provider `openai`).

**Test.** Garnier windows > control windows, one-sided Mann–Whitney, α = 0.05, reported as a **third-provider
replication** of the Claude Opus 4.5 result (p = 0.0046), not as a new primary. Every run ≥ 12 words and every echo is
checked against Garnier's public writings, as pre-registered.

**Size and cost.** 76 × 3 = 228 calls; at GPT-4.1 prices ($2 / $8 per 1M) ≈ US$0.30.
