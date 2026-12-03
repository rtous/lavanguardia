# M16: is the article-number precision explained by links on Wikipedia? (2026-12-03, pushed before any M16 query)
**Background.** Claude Opus 4.5 and GPT-4.1 give LV article numbers within days (M10). Links on other sites could teach that.
**Items.** `results/m16_items.json` (sha256 19e0e8b78dffb9473fe299cedf6966e18664ab55f23b1e91287c5bd4e9934a63): 100 pairs, articles of 2021-2022 in FineWeb-2. Linked = cited on at least two Wikipedia articles where available (external-link
index, complete lists of the languages in `data/m16/wiki_links.jsonl`, sha256 cf00da3cdd4ffe62afb76707c132e47d609ce8fee056be3cf7a3493cae8d6136), most-cited first; unlinked = random FineWeb-2 article of the same month and section, cited on none of them.
"Unlinked" means not on those Wikipedias now; other sites may link it. Title is given as the URL slug for both groups. Slugs and dates are in the prompt, the number is not.
**Models.** claude-opus-4-5-20251101 and gpt-4.1-2025-04-14 (temp 0, seed 0). One call per item, 80 tokens. A first version of the link list was truncated and discarded.
**Primary.** Paired log error in IDs, linked smaller than unlinked, Wilcoxon one-sided, alpha = 0.025 per model. Also exact IDs (Fisher) and share beating the date oracle
(median ID of other FineWeb-2 articles of that day).
**Reading fixed in advance.** (a) Linked more precise or more exact numbers -> Wikipedia-type links explain at least part: memorized links, weaker evidence on LV pages.
(b) Equal, no exact numbers -> article-level memory of numbers is absent in both; the counter may come from links or from LV pages, unresolved. (c) Unlinked exact numbers at
a rate far above chance, as high as linked -> suggests LV's own pages or other copies. The counter's few-day precision itself can be learned from a few dated anchors.
**Cost.** About US$0.5; stop at US$1.
