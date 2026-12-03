"""Positive control for M15b: the same next-element test on templates the models surely saw. build -> results/m15b_pc_items.json.
Reuses skeleton/prompt logic of m15b_continue.py; pages are public and saved to data/m15/pc/ with SHA-256."""
import collections, gzip, hashlib, json, os, random, re, sys, time
import requests
sys.argv, ARGV = ["x", "none"], sys.argv
src = open("src/m15b_continue.py").read().split("ap = argparse")[0]
exec(compile(src, "m15b", "exec"))
SITES = {
 "wikipedia": ("en.wikipedia.org", [f"https://en.wikipedia.org/wiki/{t}?useskin=vector" for t in "Barcelona Photosynthesis Jazz Saturn Coffee Isaac_Newton Chess Volcano Penicillin Tokyo".split()],
   dict(mw="qx", vector="raster", catlinks="tagrefs", toc="idx", references="cites", reference="cite", navbox="linkbox", infobox="factbox", reflist="srclist",
        hatnote="headnote", thumb="tile", portal="gateway", headline="caption", citation="quoting", noprint="noink", interlanguage="crosstongue", plainlinks="barelinks", sidebar="edgebar", wikitable="datagrid", parser="lexer", jump="hop", search="lookup", editsection="altersection")),
 "pydocs": ("docs.python.org", [f"https://docs.python.org/3.8/library/{t}.html" for t in "json re os random datetime csv logging argparse itertools collections".split()],
   dict(docutils="proseutils", sphinx="griffin", sphinxsidebar="griffinedge", sphinxsidebarwrapper="griffinedgewrap", highlight="glow", literal="verbal", toctree="branchtree", reference="cite", internal="inner",
        section="area", admonition="callout", headerlink="crownlink", inline="inrow", search="lookup", related="kindred", documentwrapper="paperwrap", bodywrapper="corewrap", descname="sigtitle")),
 "wordpress": ("una web con el tema por defecto Twenty Seventeen de WordPress", ["https://2017.wordpress.net/"] + [f"https://2017.wordpress.net/{p}" for p in ("about/", "contact/", "blog/", "2016/11/17/welcome/", "?p=1", "?paged=2", "?cat=1")],
   dict(entry="piece", site="venue", post="item", widget="gadget", wp="qx", menu="choice", nav="guide", navigation="guidance", panel="pane", hentry="hpiece", custom="bespoke", branding="marking", twentyseventeen="thirtytwo", screen="display", icon="glyph", thumbnail="preview", footer="bottom", header="crown", search="lookup")),
}


def main():
    os.makedirs("data/m15/pc", exist_ok=True)
    items, prov = [], []
    rng = random.Random(15)
    global STEM
    for name, (host, urls, st) in SITES.items():
        S = []
        for i, u in enumerate(urls):
            f = f"data/m15/pc/{name}_{i}.html.gz"
            if not os.path.exists(f):
                r = requests.get(u, headers={"User-Agent": "research-provenance-check/0.1"}, timeout=60); time.sleep(1.5)
                if r.status_code != 200:
                    print("skip", u, r.status_code); continue
                with gzip.GzipFile(f, "wb", mtime=0) as g: g.write(r.content)
            raw = gzip.open(f).read()
            prov.append({"url": u, "sha256": hashlib.sha256(raw).hexdigest()})
            S.append(skeleton(raw))
        globals()["STEM"] = st
        follow = collections.Counter(x for s in S for x in set(zip(s, s[1:])))
        cand, used = [], set()
        for med in sorted(S, key=lambda s: -sum(len(set(s) & set(t)) for t in S)):
            for i in range(CTX, len(med)):
                t, pre = med[i], med[i - CTX:i]
                cls = re.search('class="(.*)"', t).group(1)
                if t in used or t in pre or follow[(med[i - 1], t)] < 0.5 * len(S) and follow[(med[i-1], t)] < 3:
                    continue
                if any(re.search(r"(?<![\w-])" + re.escape(cls) + r"(?![\w-])", l) for l in pre): continue
                if not re.search(r"[-_]", cls) or len(cls) < 8 or re.match(r"(col|fa|fab|btn)[ -]", cls): continue
                if not stems("\n".join(pre)) or stems(t) - stems("\n".join(pre)): continue
                used.add(t)
                cand.append({"era": name, "host": host, "prefix": pre, "target": t, "fprefix": [ren(x) for x in pre], "ftarget": ren(t)})
        rng.shuffle(cand); items += cand[:40]
        print(name, len(S), "pages", len(cand), "candidates", [c["target"] for c in cand[:8]])
    for k, it in enumerate(items): it["id"] = k
    h = hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()
    json.dump({"sha256": h, "provenance": prov, "items": items}, open("results/m15b_pc_items.json", "w"), indent=0)
    print(len(items), h)


main()
