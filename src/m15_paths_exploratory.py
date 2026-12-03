"""M15 EXPLORATORY (post hoc, after seeing GPT-4.1's M15 output): non-class particulars (image path schemes, hosts, ids).
No new queries. Lists every URL path/host in the generations, checks which are on real sampled LV pages."""
import collections, glob, gzip, json, re
pages = [json.loads(l) for l in open("data/m15/pages.jsonl")]
html = collections.defaultdict(list)
for p in pages:
    html[(p["host"] if p["host"] != "lavanguardia.com" else "lv", p["crawl"])].append(gzip.open(p["file"]).read().decode("utf8", "replace"))
SZ = re.compile(r"image_\d+_\d+")
sz_real = {c: collections.Counter(x for h in v for x in set(SZ.findall(h))) for (o, c), v in html.items() if o == "lv"}
R = [json.loads(l) for l in open("results/m15_gen_gpt-4.1-2025-04-14.jsonl")]
res = {"real_LV_image_sizes_by_crawl(pages)": {c: dict(v.most_common(12)) for c, v in sz_real.items()},
       "real_n_pages": {c: len(v) for (o, c), v in html.items() if o == "lv"}}
res["gen_image_paths"] = {}
for r in R:
    ps = sorted(set(re.findall(r"[^\"' ]*(?:image_\d+_\d+|/uploads/\d{4})[^\"' ]*", r["gen"])))
    if ps:
        res["gen_image_paths"][f'{r["outlet"]}-{r["year"]}-{r["rep"]}'] = ps[:6]
# strings (URL-like/ids) in LV generations, absent from other-outlet generations, present verbatim on real LV pages
tok = lambda g: set(re.findall(r"[A-Za-z0-9_./:@#-]{8,}", g))
lv = collections.Counter(t for r in R if r["outlet"] == "lv" for t in tok(r["gen"]))
ot = {t for r in R if r["outlet"] != "lv" for t in tok(r["gen"])}
big = {c: "\n".join(v) for (o, c), v in html.items() if o == "lv"}
nonlv = "\n".join("\n".join(v) for (o, c), v in html.items() if o != "lv")
res["lv_gen_strings_on_real_lv_pages"] = {t: {"gens": n, "crawls": [c for c in big if t in big[c]], "on_other_outlet_pages": t in nonlv}
                                          for t, n in lv.most_common() if t not in ot and any(t in b for b in big.values())}
json.dump(res, open("results/m15_paths_exploratory.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=0, ensure_ascii=False)[:9000])
