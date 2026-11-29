# M13 amendment 2 (2026-11-29, before any M13 query to OpenAI): GPT-5.4 and GPT-4.1

Applies to `docs/prereg/m13_most_copied.md` and amendment 1 (`m13_amendment1_api_20261128.md`). Committed and pushed
before the first M13 query to an OpenAI model. The only OpenAI calls made before this commit are 5 parameter-support
checks with a neutral prompt (no article text), logged in `evidence/openai_paramcheck/calls.jsonl`.

**Models and why these.** Controls must be published after the model's *training data* cutoff (CLAUDE.md). M13's 60
API controls are dated 2025-10-21 to 2026-03-04.
- `gpt-5.4-2026-03-05`: knowledge cutoff 2025-08-31 (developers.openai.com/api/docs/models/gpt-5.4, read 2026-11-29).
  The most recent OpenAI model whose cutoff precedes every control. Same cutoff month as Claude Opus 4.5.
- `gpt-4.1-2025-04-14`: knowledge cutoff 2024-06-01 (model page, read 2026-11-29). Earlier generation, deprecated
  (no shutdown date published): tested now so the result exists before it is retired.
- Not tested: `gpt-5.5` (cutoff reported as 2025-12-01, inside the control period), GPT-6.x (cutoffs May–Jun 2026,
  developers.openai.com/api/docs/models/compare), so no valid control set. `gpt-5.2` shares gpt-5.4's cutoff and is
  not added (one model per cutoff; cost and multiple testing).
- Exact snapshot IDs are requested; the reported model ID is stored in every evidence record.

**Procedure.** M13's prompt text, windows, prefix length, number of attempts (10), 256 output tokens and scoring,
unchanged; amendment 1's 40 offset-0 controls + 20 offset controls, unchanged (104 prompts). Chat Completions API,
no tools, no browsing, system prompt as a `system` message, the fake assistant acknowledgement as a middle
`assistant` turn (no final-turn prefill), as for Claude and Gemini.
- Decoding, as amendment 1 for Gemini: attempt 1 at temperature 0; attempts 2–10 at temperature 0.8, top_p 0.95,
  seed = (article ID + offset + i). The API accepts these parameters on both models (checked as above); OpenAI does
  not guarantee determinism even at temperature 0 with a seed.
- GPT-5.4: `reasoning_effort = "none"` sent explicitly (the API default for this model), so all 256 output tokens are
  visible text, as on the other models.
- `max_completion_tokens = 256`.
- One API call per attempt; each call is one evidence record (`evidence/m13_most_copied/calls.jsonl`, provider
  `openai`, full request and raw response, SHA-256); the result row lists the 10 record hashes.

**Outcomes.** As amendment 1: primary = most-copied (offset 0) > the 40 offset-0 controls, one-sided Mann–Whitney,
per model, α = 0.05 / 2 for the two OpenAI models (reported separately from the Claude/Gemini family and from the
open models). Secondary as M13 (mid windows vs offset controls; runs ≥ 25 words outside quotes; greedy-only), plus
per set: share of attempts refused, empty, or stopped by a content filter (`finish_reason = "content_filter"`).
Content-filter stops are reported, not counted as matches. Every run ≥ 15 words is checked by hand (quotation of a
third party, stock phrase, text inside the prompt) as in M13.

**Size and cost.** 104 prompts × 10 attempts = 1,040 calls per model, ≤ ~700 input + 256 output tokens per call.
GPT-5.4 ($2.50 / $15 per 1M): ≤ US$6. GPT-4.1 ($2 / $8 per 1M): ≤ US$4. Order: GPT-5.4, then GPT-4.1.
The run stops on a quota or billing error; completed rows are reported as such.
