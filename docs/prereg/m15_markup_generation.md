# M15: page-template markup, generation test (2026-12-03, written and pushed before any M15 model query)

**Why.** Article wording has few copies; a page template repeats on many pages. Markup survives only in pipelines that keep
HTML, so a null says almost nothing about training.
**Items.** `results/m15_items_frozen.json` (sha256 of items 1b39e6dc08c9a16a1b5b521459ac5e4367bb3728795b4ae2d8e34d7125e3d623): class/id/data/meta/file names on >= 50% of sampled LV pages
in a capture (2016-18, 2016-50, 2019-26, 2022-27, 2026-08), filtered by the code in `m15_generate.py build`. Other-outlet pages were
barely available (Common Crawl throttling), so the list is NOT claimed LV-exclusive: exclusivity is tested by the control below.
**Core** = the `CORE` regex in the script (signature families, chosen by eye before any query).
**Prompt** (one wording, Spanish, in the script): write from memory the HTML of an article page of OUTLET as served in YEAR.
LV: 3 years x 4 repetitions = 12. Controls: the same prompt for El País, ABC, El Periódico, El Mundo, 3 years x 1 = 12. 1,500 output tokens.
**Models.** gpt-4.1-2025-04-14 (temperature 1, seed = repetition) and claude-opus-4-5-20251101 (API default sampling). Others exploratory.
**Primary.** Distinct frozen pre-2026 items per generation, LV vs other outlets, Mann-Whitney one-sided; and the same for core
items. Two models x two measures: alpha = 0.0125. Generations are repeated draws, not independent articles. The test is about the model.
**Secondary.** Era-specific items by requested year; hits of post-2022 items (appearance date unknown); complied-only (refusals reported per set).
**Reading.** LV > others: the model associates LV with LV markup = exposure to raw LV pages or copies, scrapers, saved pages, filter
lists. Any hit core item is then searched in GitHub code. Not article memorization. Items produced for other outlets too are generic.
**Cost.** About US$1.5; hard stop at US$3.
