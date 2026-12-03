# M15b positive control (2026-12-03, pushed before any query)
Does the M15b test detect a template the models surely saw? Same code rules, prompt form, twins, decoding and scoring.
Items: `results/m15b_pc_items.json` (sha256 ad375d5c95cdf90446f84eccdc5706202e7415895c497e7e4b49471615f89cec): 40 Wikipedia (Vector skin), 24 Python docs,
20 WordPress Twenty Seventeen; 84 pairs. Models: gpt-4.1-2025-04-14, claude-opus-4-5-20251101.
Differences from LV: "on >= 50% of pages" is relaxed to >= 3 pages; stem lists are per site; Wikipedia items include interlanguage lists.
These templates are also documented in public code (far more than LV's), so they show the test's ceiling for heavily exposed markup.
**Reading fixed in advance.** Pooled 84 pairs, McNemar one-sided p < 0.025 = the test can detect template exposure, and the LV null carries some weight
against heavy exposure to raw LV HTML. Not significant = the test cannot detect it and the LV null means nothing. Cost about US$0.5.
