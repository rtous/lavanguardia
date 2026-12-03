# M10 URL-number test on Claude (2026-12-03, written and pushed before any M10 query to Anthropic)

Same protocol as `m10_amendment_openai_20261129.md`; no M10 item has been sent to a Claude model before this commit.

**Models.** `claude-opus-4-5-20251101` (training data to Aug 2025) and `claude-haiku-4-5-20251001` (Jul 2025): the Claude
models still served whose training data ends before every control (published from 2025-09-01). Newer models are not run:
their training data reaches past the controls.
**Items, prompt.** The same 120 `url_id` items (first 60 members + 60 controls of `data/m10/items.jsonl`), "chat-guess",
80 output tokens, one call each, no tools. The API rejects sampling parameters, so outputs are not deterministic.
**Primary.** Within 7 days of the true date, members vs controls, one-sided Fisher, alpha = 0.025 per model.
**Secondary.** Exact IDs, median error in days, error in IDs vs the date oracle (`m10_id_error.py`), refusal share per set.
**Reading.** A positive shows exposure to LV URLs (own pages or third-party links), not memorization of an article.
**Cost.** Under US$0.50 in total; stop at US$1.
