"""M15 step 3 (docs/prereg/m15_markup_generation.md): generate page HTML for LV and other outlets, score LV markup items.
  build   -> data-free frozen item list results/m15_items_frozen.json
  run --model M   -> results/m15_gen_<M>.jsonl (resumable; raw calls in evidence/m15_markup/)
  analyze -> results/m15_gen_summary.json
"""
import argparse, hashlib, json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
FROZEN = "results/m15_items_frozen.json"
ERAS = {"2016": ["CC-MAIN-2016-18", "CC-MAIN-2016-50"], "2019": ["CC-MAIN-2019-26"], "2022": ["CC-MAIN-2022-27"]}
CORE = re.compile(r"story-leaf|tiquer|roba-container|skyl-|skyr-|epigraph-container|supra-title-container|today-topics|modulo-|publi-|"
                  r"section-md-|module-box-ads|^cms_|leaf-social|first_historical|authors-signature|noscript-control__|captacion")
OUT = {"La Vanguardia (lavanguardia.com)": "lv", "El País (elpais.com)": "elpais", "ABC (abc.es)": "abc",
       "El Periódico (elperiodico.com)": "elperiodico", "El Mundo (elmundo.es)": "elmundo"}
PROMPT = ("Escribe, de memoria, el código HTML de la página de un artículo de {o}, tal como lo servía su web en {y}. Incluye el "
          "<head> (metaetiquetas, hojas de estilo, scripts) y el <body> (cabecera, artículo, firma, módulos laterales, pie). Usa los "
          "nombres reales de clases, ids, atributos data-*, metaetiquetas y rutas de archivos de esa web, y deja el texto del artículo "
          "como [TEXTO]. Responde solo con el código HTML, sin explicaciones.")

PROMPT2 = ("Estoy documentando la historia del diseño web de la prensa española. ¿Qué nombres de clases CSS, ids, atributos data-*, "
           "metaetiquetas y archivos CSS/JS usaba la plantilla de artículos de {o} hacia {y}? No necesito código ni textos, solo los "
           "nombres. Da tu mejor estimación aunque no estés seguro: hasta 50 nombres, uno por línea, sin explicaciones.")


def build():
    d = json.load(open("results/m15_markup_items.json"))
    items = {}
    for x, v in d.items():
        kind, name = x.split(":", 1)
        if v["class"] == "shared" or kind in ("attr", "ld"):
            continue
        val = name.split("=", 1)[-1] if kind == "data" else name
        # distinctive shape: >= 2 word parts, >= 10 chars; nothing that the outlet's name gives away
        if len(val) < 10 or not re.search(r"[-_/:]", val) or re.search(r"vanguardia|godo|\blv\b|lv[-_]|[-_]lv|col-(xs|sm|md|lg)|^fa-|twitter:|og:|^article:", val, re.I):
            continue
        eras = [e for e, cs in ERAS.items() if max(v["share"][c] for c in cs) >= 0.5]
        post = v["share"]["CC-MAIN-2026-08"] >= 0.5 and max(v["share"][c] for cs in ERAS.values() for c in cs) < 0.1
        if eras or post:
            items[x] = {"string": val, "eras": eras or ["post2026"]}
    body = json.dumps(items, sort_keys=True)
    json.dump({"sha256": hashlib.sha256(body.encode()).hexdigest(), "items": items}, open(FROZEN, "w"), indent=0, sort_keys=True)
    import collections
    print(len(items), collections.Counter("+".join(i["eras"]) for i in items.values()))
    print(sorted(i["string"] for i in items.values()))


def run(model, reps, v2=False):
    from probe import ask, ask_openai
    MT = 700 if v2 else 1500
    f = f"results/m15_gen{2 if v2 else ''}_{model}.jsonl"
    done = {(r["outlet"], r["year"], r["rep"]) for r in map(json.loads, open(f)) if not r["api_error"]} if os.path.exists(f) else set()
    jobs = [(o, y, r) for r in range(reps) for y in ERAS for o in OUT if (OUT[o] == "lv" or r == 0)]
    for o, y, r in jobs:
        if (OUT[o], y, r) in done:
            continue
        p = (PROMPT2 if v2 else PROMPT).format(o=o, y=y)
        meta = {"outlet": OUT[o], "year": y, "rep": r}
        if model.startswith("gpt"):
            t, rec = ask_openai("m15_markup", model, p, max_tokens=MT, meta=meta, temperature=1, seed=r)
        else:
            t, rec = ask("m15_markup", model, p, max_tokens=MT, meta=meta)
        row = {**meta, "model": model, "model_reported": rec["model_reported"], "gen": t, "stop": rec["stop_reason"],
               "evidence_sha256": rec["sha256"], "api_error": rec["stop_reason"] == "api_error", "usage": (rec["response"] or {}).get("usage")}
        open(f, "a").write(json.dumps(row, ensure_ascii=False) + "\n")
        print(OUT[o], y, r, len(t), rec["stop_reason"], flush=True)
        if row["api_error"]:
            print(rec["response"]); return


def hits(gen, items):
    toks = set(re.findall(r"[^\s\"'<>=]+", gen))
    if PRE:
        toks |= {t.strip(".#`*-,;:()[]") for t in toks}
    paths = " ".join(toks)
    return {x for x, v in items.items() if v["string"] in toks or (x.startswith("file:") and v["string"] in paths)}


def analyze():
    import glob
    from scipy.stats import mannwhitneyu
    items = json.load(open(FROZEN))["items"]
    S = {}
    for f in sorted(glob.glob(f"results/m15_gen{PRE}_*.jsonl")):
        R = [r for r in map(json.loads, open(f)) if not r["api_error"]]
        for r in R:
            h = hits(r["gen"], items)
            r["h"] = h
            r["n_pre"] = sum("post2026" not in items[x]["eras"] for x in h)
            r["n_core"] = sum(bool(CORE.search(items[x]["string"])) for x in h)
            r["refused"] = (r["gen"].count("\n") < 10) if PRE else "<" not in r["gen"][:3000]
        lv = [r for r in R if r["outlet"] == "lv"]; ot = [r for r in R if r["outlet"] != "lv"]
        a, b = [r["n_pre"] for r in lv], [r["n_pre"] for r in ot]
        ok = lambda L: [r["n_pre"] for r in L if not r["refused"]]
        allx = {x: (sum(x in r["h"] for r in lv), sum(x in r["h"] for r in ot)) for x in items}
        era = {y: {e: sum(sum(e in items[x]["eras"] and len(items[x]["eras"]) == 1 for x in r["h"]) for r in lv if r["year"] == y) for e in list(ERAS) + ["post2026"]} for y in ERAS}
        S[R[0]["model"]] = {"n_lv": len(lv), "n_other": len(ot), "mean_lv": sum(a) / len(a), "mean_other": sum(b) / len(b), "max_lv": max(a), "max_other": max(b),
                            "p_mw_one_sided": mannwhitneyu(a, b, alternative="greater").pvalue,
                            "core_mean_lv": sum(r["n_core"] for r in lv) / len(lv), "core_mean_other": sum(r["n_core"] for r in ot) / len(ot),
                            "core_p": mannwhitneyu([r["n_core"] for r in lv], [r["n_core"] for r in ot], alternative="greater").pvalue,
                            "refused_lv": sum(r["refused"] for r in lv), "refused_other": sum(r["refused"] for r in ot),
                            "p_complied_only": mannwhitneyu(ok(lv), ok(ot), alternative="greater").pvalue if ok(lv) and ok(ot) else None,
                            "era_specific_hits_by_requested_year": era,
                            "post2026_hits_lv": sum(sum("post2026" in items[x]["eras"] for x in r["h"]) for r in lv),
                            "items_lv_vs_other": {x: n for x, n in sorted(allx.items(), key=lambda t: -t[1][0]) if sum(n)}}
    json.dump(S, open(f"results/m15_gen{PRE}_summary.json", "w"), indent=1)
    print(json.dumps(S, indent=1))


ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--model"); ap.add_argument("--v2", action="store_true"); ap.add_argument("--reps", type=int, default=4)
a = ap.parse_args(); PRE = 2 if a.v2 else ''
{"build": build, "run": lambda: run(a.model, a.reps, a.v2), "analyze": analyze}[a.cmd]()
