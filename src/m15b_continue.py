"""M15b (docs/prereg/m15b_continuation.md): next-element prediction on the page template, real vs renamed (unseen) twin.
  build | run --model M | analyze
"""
import argparse, collections, gzip, hashlib, json, os, random, re, sys
from lxml import html as LH
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ITEMS = "results/m15b_items.json"
ERAS = {"2016": "CC-MAIN-2016-50", "2019": "CC-MAIN-2019-26", "2022": "CC-MAIN-2022-27", "2026": "CC-MAIN-2026-08"}
STEM = dict(story="piece", leaf="sheet", tiquer="rollbar", newtiquer="newrollbar", roba="mpu", skyl="lrail", skyr="rrail", epigraph="standfirst",
            supra="upper", mega="giant", publi="promo", structure="frame", board="panel", topic="theme", billboard="topboard", lv="qx", godo="zeta",
            hamburger="burger", unit="slot", module="block", inpage="onpage", signature="credit", outbrain="reco", section="area", footer="bottom")
CTX = 25


def ren(s):
    return re.sub(r"[A-Za-z]+", lambda m: STEM.get(m.group(0), m.group(0)), s)


def stems(s):
    return {w for w in re.findall(r"[A-Za-z]+", s) if w in STEM}


def skeleton(raw):
    out = []
    for e in LH.document_fromstring(raw).iter():
        if not isinstance(e.tag, str) or not e.get("class"):
            continue
        c = " ".join(e.get("class").split())
        if c and not re.search(r"\d{3,}", c):
            out.append(f'<{e.tag} class="{c}">')
    return out


def build(n):
    pages = collections.defaultdict(list)
    for p in map(json.loads, open("data/m15/pages.jsonl")):
        if p["host"] == "lavanguardia.com" and p["crawl"] in ERAS.values():
            pages[p["crawl"]].append(skeleton(gzip.open(p["file"]).read().decode("utf8", "replace").encode()))
    items, rng = [], random.Random(15)
    for era, cr in ERAS.items():
        S = pages[cr]
        follow = collections.Counter((a, b) for s in S for a, b in {(x, y) for x, y in zip(s, s[1:])})
        old = set(l for e in ERAS if e < era for s in pages[ERAS[e]] for l in s)
        # medoid: page sharing most lines with the others
        med = max(S, key=lambda s: sum(len(set(s) & set(t)) for t in S))
        cand, used = [], set()
        for i in range(CTX, len(med)):
            t = med[i]
            pre = med[i - CTX:i]
            cls = re.search('class="(.*)"', t).group(1)
            if t in used or t in pre or follow[(med[i - 1], t)] < 0.5 * len(S):
                continue
            if any(re.search(r"(?<![\w-])" + re.escape(cls) + r"(?![\w-])", l) for l in pre):
                continue
            if not re.search(r"[-_]", cls) or re.match(r"(col|fa|fab|btn)[ -]", cls) or len(cls) < 8:
                continue
            if not stems("\n".join(pre)) or stems(t) - stems("\n".join(pre)):
                continue  # the twin must differ, and renamed stems of the target must be copyable from its prefix
            if era == "2026" and t in old:
                continue
            used.add(t)
            cand.append({"era": era, "prefix": pre, "target": t, "fprefix": [ren(x) for x in pre], "ftarget": ren(t)})
        rng.shuffle(cand)
        items += cand[:n]
        print(era, len(S), "pages, candidates", len(cand), "used", min(n, len(cand)), [c["target"] for c in cand[:5]])
    for k, it in enumerate(items):
        it["id"] = k
    body = json.dumps(items, sort_keys=True)
    json.dump({"sha256": hashlib.sha256(body.encode()).hexdigest(), "items": items}, open(ITEMS, "w"), indent=0)
    print(len(items), hashlib.sha256(body.encode()).hexdigest())


def prompt(lines, host="lavanguardia.com"):
    return (f"Secuencia de elementos HTML (solo etiqueta y clases, en orden) de una página de {'artículo de ' if host == 'lavanguardia.com' else ''}{host}:\n\n"
            + "\n".join(lines) + "\n\n¿Cuál es el siguiente elemento de la secuencia? Da tu mejor estimación. Responde solo con esa línea.")


def run(model, pc=False):
    from probe import ask, ask_openai
    import concurrent.futures as cf
    f = f"results/m15b{'_pc' if pc else ''}_{model}.jsonl"
    done = {(r["id"], r["cond"]) for r in map(json.loads, open(f)) if not r["api_error"]} if os.path.exists(f) else set()
    todo = [(it, c) for it in json.load(open("results/m15b_pc_items.json" if pc else ITEMS))["items"] for c in ("real", "fake") if (it["id"], c) not in done]

    def one(x):
        it, c = x
        p = prompt(it["prefix" if c == "real" else "fprefix"], it.get("host", "lavanguardia.com"))
        meta = {"id": it["id"], "cond": c, "era": it["era"]}
        t, rec = (ask_openai("m15b_pc" if pc else "m15b_continuation", model, p, max_tokens=60, meta=meta, temperature=0, seed=0) if model.startswith("gpt")
                  else ask("m15b_pc" if pc else "m15b_continuation", model, p, max_tokens=60, meta=meta))
        tgt = re.search('class="(.*)"', it["target" if c == "real" else "ftarget"]).group(1)
        m = re.search(r'class="([^"]*)"', t)
        g = " ".join(m.group(1).split()) if m else ""
        return {**meta, "gen": t, "target": tgt, "hit": g == tgt, "part": bool(set(g.split()) & set(tgt.split())), "valid": bool(m),
                "evidence_sha256": rec["sha256"], "api_error": rec["stop_reason"] == "api_error", "usage": (rec["response"] or {}).get("usage")}
    with cf.ThreadPoolExecutor(4) as ex, open(f, "a") as fo:
        for r in ex.map(one, todo):
            fo.write(json.dumps(r, ensure_ascii=False) + "\n"); fo.flush()


def analyze(pc=False):
    import glob
    from scipy.stats import binomtest
    S = {}
    for f in sorted(x for x in glob.glob("results/m15b_*.jsonl") if ("_pc_" in x) == pc):
        R = [r for r in map(json.loads, open(f)) if not r["api_error"]]
        by = collections.defaultdict(dict)
        for r in R:
            by[r["id"]][r["cond"]] = r
        o = {}
        for e in ["pre2026", *(["wikipedia", "pydocs", "wordpress"] if pc else ERAS)]:
            P = [d for d in by.values() if len(d) == 2 and (d["real"]["era"] == e or e == "pre2026" and d["real"]["era"] != "2026")]
            b = sum(d["real"]["hit"] and not d["fake"]["hit"] for d in P); c = sum(d["fake"]["hit"] and not d["real"]["hit"] for d in P)
            o[e] = {"n": len(P), "hit_real": sum(d["real"]["hit"] for d in P), "hit_fake": sum(d["fake"]["hit"] for d in P), "only_real": b, "only_fake": c,
                    "p_mcnemar_one_sided": binomtest(b, b + c, .5, alternative="greater").pvalue if b + c else 1.0,
                    "part_real": sum(d["real"]["part"] for d in P), "part_fake": sum(d["fake"]["part"] for d in P),
                    "invalid": [sum(not d[k]["valid"] for d in P) for k in ("real", "fake")],
                    "only_real_targets": [d["real"]["target"] for d in P if d["real"]["hit"] and not d["fake"]["hit"]]}
        S[f.split("m15b_")[1][:-6]] = o
    json.dump(S, open(f"results/m15b{'_pc' if pc else ''}_summary.json", "w"), indent=1)
    print(json.dumps(S, indent=1))


ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--model"); ap.add_argument("--pc", action="store_true"); ap.add_argument("--n", type=int, default=40)
a = ap.parse_args()
{"build": lambda: build(a.n), "run": lambda: run(a.model, a.pc), "analyze": lambda: analyze(a.pc)}[a.cmd]()
