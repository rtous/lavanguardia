"""M15 step 1-2: which page-template markup is distinctive of La Vanguardia, and in which captures did it appear?

Reads data/m15/pages.jsonl (src/m15_collect_html.py). Features per page: class names, ids, attribute names, data-* attribute
values, meta names, CSS/JS paths (no host, no query/version), JSON-LD keys. Item = feature on >= 50% of LV pages in >= 1 crawl.
Class: LV-only (on no sampled page of any other outlet), Godo (only also on mundodeportivo.com), shared (elsewhere).
No model is queried. Writes results/m15_markup_items.json and results/m15_markup_summary.json.
"""
import collections, gzip, json, re
from lxml import html as LH

P = "data/m15/pages.jsonl"
NOISE = re.compile(r"\d{3,}|[0-9a-f]{8,}", re.I)  # ids / hashes are per-page or per-build


def feats(raw):
    out = set()
    t = LH.document_fromstring(raw)
    for e in t.iter():
        if not isinstance(e.tag, str):
            continue
        for k, v in e.attrib.items():
            if k == "class":
                out.update("class:" + c for c in v.split())
            elif k == "id":
                out.add("id:" + v)
            else:
                out.add("attr:" + k)
                if k.startswith("data-") and 2 < len(v) < 60:
                    out.add(f"data:{k}={v}")
        if e.tag == "meta":
            n = e.get("name") or e.get("property")
            if n:
                out.add("meta:" + n)
        src = (e.get("href") if e.tag == "link" else e.get("src") if e.tag == "script" else None) or ""
        m = re.match(r"(?:https?:)?//[^/]*(/[^?#]+\.(?:css|js))|(/[^/?#][^?#]*\.(?:css|js))", src)
        if m:
            out.add("file:" + (m.group(1) or m.group(2)))
        if e.tag == "script" and "ld+json" in (e.get("type") or ""):
            out.update("ld:" + k for k in re.findall(r'"([@\w]+)"\s*:', e.text or ""))
    return {f for f in out if not NOISE.search(f) and len(f) < 100}


def main():
    pages = [json.loads(l) for l in open(P)]
    lv, oth = collections.defaultdict(list), collections.defaultdict(list)
    for p in pages:
        raw = gzip.open(p["file"]).read()
        try:
            f = feats(raw.decode("utf8", "replace").encode())
        except Exception as ex:
            print("parse failed", p["file"], ex); continue
        (lv[p["crawl"]] if p["host"] == "lavanguardia.com" else oth[p["host"]]).append(f)
    crawls = sorted(lv)
    npages = {h: len(v) for h, v in oth.items()}
    ocount = {h: collections.Counter(x for f in v for x in f) for h, v in oth.items()}
    prev = {c: collections.Counter(x for f in lv[c] for x in f) for c in crawls}
    items = {}
    for x in {x for c in crawls for x in prev[c]}:
        share = {c: round(prev[c][x] / len(lv[c]), 2) for c in crawls}
        if max(share.values()) < 0.5:
            continue
        where = {h: round(ocount[h][x] / npages[h], 2) for h in oth if ocount[h][x]}
        cls = "LV-only" if not where else "Godo" if set(where) == {"mundodeportivo.com"} else "shared"
        on = [c for c in crawls if share[c] >= 0.5]
        items[x] = {"class": cls, "share": share, "first_common": on[0], "last_common": on[-1], "other_outlets": where}
    cnt = collections.Counter(v["class"] for v in items.values())
    core = {c: {x for x in items if items[x]["share"][c] >= 0.5 and items[x]["class"] != "shared"} for c in crawls}
    jac = {f"{a}->{b}": round(len(core[a] & core[b]) / max(1, len(core[a] | core[b])), 2) for a, b in zip(crawls, crawls[1:])}
    summ = {"lv_pages": {c: len(lv[c]) for c in crawls}, "other_pages": npages, "items": dict(cnt),
            "distinctive_per_crawl": {c: len(core[c]) for c in crawls}, "template_similarity_adjacent": jac,
            "new_distinctive_items_by_first_crawl": dict(collections.Counter(v["first_common"] for v in items.values() if v["class"] != "shared"))}
    json.dump(items, open("results/m15_markup_items.json", "w"), indent=0, ensure_ascii=False, sort_keys=True)
    json.dump(summ, open("results/m15_markup_summary.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
