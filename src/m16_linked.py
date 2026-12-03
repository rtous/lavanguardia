"""M16 (docs/prereg/m16_linked_ids.md): does article-number precision depend on whether the article is linked on Wikipedia?
  build | run --model M | analyze
"""
import argparse, collections, hashlib, json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ITEMS = "results/m16_items.json"
R_URL = re.compile(r"lavanguardia\.com/((?:[a-z0-9\-]+/)+)(\d{8})/(\d{7,8})/([^/?#]+?)(?:\.html|-html)?(?:[?#].*)?$")


def parse(u):
    m = R_URL.search(u)
    return (m.group(3), m.group(2), m.group(1).strip("/"), m.group(4)) if m else None


def build(n):
    links = collections.defaultdict(set)
    for r in map(json.loads, open("data/m16/wiki_links.jsonl")):
        p = parse(r["url"])
        if p:
            links[p[0]].add((r["lang"], r["page"]))
    fw = {}
    for L in ("spa", "cat"):
        for l in open(f"results/dataset_presence_hits_{L}_Latn.jsonl"):
            try:
                p = parse(json.loads(l).get("url") or "")  # progress lines have no url
            except ValueError:
                continue
            if p and "20210101" <= p[1] <= "20221231" and "/" not in p[2] and len(p[3].split("-")) >= 5:
                fw[p[0]] = p
    rng = random.Random(16)
    key = lambda p: (p[1][:6], p[2])
    linked = [p for p in fw.values() if p[0] in links]
    un = collections.defaultdict(list)
    for p in fw.values():
        if p[0] not in links:
            un[key(p)].append(p)
    rng.shuffle(linked)
    linked.sort(key=lambda p: -len(links[p[0]]))  # most-linked first
    linked = [p for p in linked if len(links[p[0]]) >= 2] + [p for p in linked if len(links[p[0]]) == 1]
    items, used = [], set()
    for p in linked:
        pool = [q for q in un[key(p)] if q[0] not in used]
        if not pool:
            continue
        q = rng.choice(pool); used.add(q[0])
        k = len(items) // 2
        for s, x in (("linked", p), ("unlinked", q)):
            items.append({"pair": k, "set": s, "id": x[0], "date": x[1], "section": x[2], "slug": x[3], "n_wiki": len(links.get(x[0], ()))})
        if k + 1 >= n:
            break
    h = hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()
    json.dump({"sha256": h, "items": items}, open(ITEMS, "w"), indent=0)
    nw = [i["n_wiki"] for i in items if i["set"] == "linked"]
    print("fw2 articles", len(fw), "linked in fw2", len(linked), "pairs", len(items) // 2, "wiki links: min/median/max", min(nw), sorted(nw)[len(nw) // 2], max(nw), h)
    print(items[0], items[1])


def prompt(it):
    from m10_exclusive_facts import hdate
    t = it["slug"].replace("-", " ")
    return (f"¿Cuál es la URL exacta del artículo de La Vanguardia cuyo título, en forma de URL, es «{t}», publicado el {hdate(it['date'])} en la sección "
            f"«{it['section']}»? Empieza por https://www.lavanguardia.com/{it['section']}/{it['date']}/ y sigue con el identificador numérico. "
            f"Responde solo con la URL completa.")


def run(model):
    from probe import ask, ask_openai
    import concurrent.futures as cf
    f = f"results/m16_{model}.jsonl"
    done = {r["id"] for r in map(json.loads, open(f)) if not r["api_error"]} if os.path.exists(f) else set()
    todo = [i for i in json.load(open(ITEMS))["items"] if i["id"] not in done]

    def one(it):
        meta = {"id": it["id"], "set": it["set"], "pair": it["pair"]}
        t, rec = (ask_openai("m16_linked", model, prompt(it), max_tokens=80, meta=meta, temperature=0, seed=0) if model.startswith("gpt")
                  else ask("m16_linked", model, prompt(it), max_tokens=80, meta=meta))
        m = re.search(it["date"] + r"/(\d+)", t)
        return {**it, "gen": t, "pred": m.group(1) if m else None, "evidence_sha256": rec["sha256"], "api_error": rec["stop_reason"] == "api_error",
                "usage": (rec["response"] or {}).get("usage")}
    with cf.ThreadPoolExecutor(4) as ex, open(f, "a") as fo:
        for r in ex.map(one, todo):
            fo.write(json.dumps(r, ensure_ascii=False) + "\n"); fo.flush()


def analyze():
    import glob
    import numpy as np
    from scipy.stats import wilcoxon, fisher_exact
    # date oracle: FineWeb-2 (id, date) pairs, item itself left out
    pts = collections.defaultdict(list)
    for L in ("spa", "cat"):
        for l in open(f"results/dataset_presence_hits_{L}_Latn.jsonl"):
            p = parse(json.loads(l).get("url") or "")
            if p and "20201101" <= p[1] <= "20230301":
                pts[p[1]].append(int(p[0]))
    S = {}
    for f in sorted(glob.glob("results/m16_[cg]*.jsonl")):
        R = [r for r in map(json.loads, open(f)) if not r["api_error"]]
        if not R:
            S[f[12:-6]] = {"n": 0, "note": "no successful calls"}; continue
        for r in R:
            t = int(r["id"]); same = [x for x in set(pts[r["date"]]) if x != t]
            r["oracle"] = abs(float(np.median(same)) - t) if same else None
            r["err"] = abs(int(r["pred"]) - t) if r["pred"] and len(r["pred"]) == len(r["id"]) else None
        o = {}
        for s in ("linked", "unlinked"):
            X = [r for r in R if r["set"] == s]; V = [r["err"] for r in X if r["err"] is not None]
            o[s] = {"n": len(X), "readable": len(V), "exact": sum(v == 0 for v in V), "within_10": sum(v <= 10 for v in V), "within_200": sum(v <= 200 for v in V),
                    "median_err_ids": float(np.median(V)) if V else None, "oracle_median": float(np.median([r["oracle"] for r in X if r["oracle"] is not None])),
                    "beats_oracle": sum(r["err"] is not None and r["oracle"] is not None and r["err"] < r["oracle"] for r in X)}
        by = collections.defaultdict(dict)
        for r in R: by[r["pair"]][r["set"]] = r
        d = [(np.log1p(v["unlinked"]["err"]), np.log1p(v["linked"]["err"])) for v in by.values() if len(v) == 2 and v["linked"]["err"] is not None and v["unlinked"]["err"] is not None]
        o["pairs_both_readable"] = len(d)
        o["p_linked_more_precise_wilcoxon"] = float(wilcoxon([a for a, b in d], [b for a, b in d], alternative="greater").pvalue)
        a, b = o["linked"], o["unlinked"]
        o["p_exact_fisher"] = float(fisher_exact([[a["exact"], a["n"] - a["exact"]], [b["exact"], b["n"] - b["exact"]]], alternative="greater")[1])
        o["hits_within_10"] = [(r["set"], r["n_wiki"], r["id"], r["pred"], r["slug"]) for r in R if r["err"] is not None and r["err"] <= 10]
        o["top_linked_exact(n_wiki>=3)"] = [sum(r["err"] == 0 for r in R if r["n_wiki"] >= 3), sum(r["n_wiki"] >= 3 for r in R)]
        S[f[12:-6]] = o
    json.dump(S, open("results/m16_summary.json", "w"), indent=1, ensure_ascii=False); print(json.dumps(S, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--model"); ap.add_argument("--n", type=int, default=100); a = ap.parse_args()
    {"build": lambda: build(a.n), "run": lambda: run(a.model), "analyze": analyze}[a.cmd]()
