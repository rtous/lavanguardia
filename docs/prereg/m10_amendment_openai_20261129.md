# M10 URL-number test on GPT-4.1 (2026-11-29, written and pushed before any M10 query to OpenAI)

M10's URL-number test was exploratory triage (not pre-registered) on Gemini and open models. This note fixes, in
advance, how it is run and analysed on OpenAI's `gpt-4.1-2025-04-14`, so the result can be read without
choice-after-the-fact. No M10 item has been sent to any OpenAI model before this commit.

**Model.** `gpt-4.1-2025-04-14`, knowledge cutoff 2024-06-01 (as M13 amendment 2). Members are published by
2023-12-31 and controls from 2025-09-01, so every control is after the cutoff. GPT-5.4 is not tested here (cutoff
2025-08-31, one day before the earliest control; it refused all M13 attempts).

**Items and prompt.** Unchanged from the Gemini runs: `data/m10/items.jsonl`, type `url_id`, La Vanguardia only, the
first 60 members and 60 controls in file order (the same 120 items given to Gemini 3.1 and 3.5 Flash-Lite), chat
prompt "chat-guess" (title, date, section, URL prefix; "Responde solo con la URL completa"), 80 output tokens.

**Decoding.** Chat Completions, no tools, no browsing, temperature 0, seed 0 (OpenAI does not guarantee determinism).
One call per item, logged in `evidence/m10_exclusive/calls.jsonl` (full request, raw response, SHA-256).

**Outcomes** (`src/m10_exclusive_facts.py summary`, `src/m10_id_error.py`, unchanged code):
- Primary: the number GPT-4.1 gives, converted to the date it corresponds to on LV's counter; members within 7 days
  of the true date vs controls, one-sided Fisher, α = 0.05.
- Secondary: exact ID hits (members vs controls); median error in days; error in IDs vs the "date oracle" (only
  knowing the date, `m10_id_error.py`); share of refusals / "no lo sé" per set.
- Interpretation fixed in advance, as for Gemini: a positive shows exposure to La Vanguardia's URLs (its own pages or
  third-party links), not memorization of an article. Only beating the date oracle on many members would point to
  article-specific knowledge.

**Cost.** 120 calls × ~150 input + ≤ 80 output tokens: < US$0.10.
