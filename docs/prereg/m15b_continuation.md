# M15b: next-element prediction on the page template (2026-12-03, pushed before any M15b model query)

**Items.** `results/m15b_items.json` (sha256 3bc36a6fd4cbae0123e76eb781ca9ea06a840e8ad1fd0671990cd07bf77ae60a): 40 each from the 2016, 2019 and 2022
captures + 4 new in Feb 2026. Each = 25 consecutive class-bearing elements of a real LV article page; the target is the next element (on >= 50% of
sampled pages after the same element; its class string not in the prefix).
**Control (paired twin).** The same sequence with distinctive name stems renamed consistently (story -> piece, leaf -> sheet...), so it never
existed; renamed stems of the target always occur in its prefix. A model guessing from structure scores the same on both; one that has absorbed
the template scores higher on the real one. Both are presented as lavanguardia.com (for the twin this is not true; test only).
Known weakness: real names are natural words, twins slightly odder, which favours "real" a little even without exposure. So a positive needs the
same contrast on other outlets' templates before it is read as exposure; a null is not affected. Only 4 items are 2026-new: no post-cutoff power.
**Models.** gpt-4.1-2025-04-14 (temp 0, seed 0), claude-opus-4-5-20251101. One call per item and condition (248 per model), 60 tokens.
**Primary.** Exact class string, 120 pre-2026 pairs, McNemar one-sided (exact), alpha = 0.025 per model. Secondary: by era, partial class match.
**Reading.** As M15: exposure to raw pages or copies/scrapers, not article memorization. **Cost.** About US$1.4; stop at US$2.5.
