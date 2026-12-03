"""M14 (PILOT, exploratory): next-word probabilities from OpenAI chat models, one word at a time.

OpenAI's API no longer scores a supplied text (no `echo`), but chat models return the top-20 log-probabilities of the
FIRST token they generate. So we give the model an article up to a chosen word and ask it to continue; the
log-probability of the article's true next word among the top 20 is that word's score (floor value if absent).
Repeating this at K word positions per article gives a per-article familiarity score, comparable between members
(published before the model's cutoff) and post-cutoff controls. Chat formatting distorts absolute values: only
member-minus-control differences count, after drift calibration with GPT-2-es (CLAUDE.md).

Pilot questions: (1) coverage: how often the true word is in the top 20; (2) repeatability at temperature 0 / seed 0;
(3) cost per call; (4) a first, non-confirmatory look at member vs control. Pilot articles are excluded from any main run.

  python -I src/m14_openai_nexttoken.py pilot --model gpt-4o-mini-2024-07-18 [--n 10 --k 20 --repeat 5]
  python -I src/m14_openai_nexttoken.py summary          -> results/m14_pilot_summary.json
  Main run (docs/prereg/m14_openai_nexttoken.md):
  python -I src/m14_openai_nexttoken.py run --model gpt-4o-mini-2024-07-18 --workers 16
  python -I src/m14_openai_nexttoken.py analyze --model gpt-4o-mini-2024-07-18   -> results/m14_summary_<model>.json
"""
import argparse, glob, hashlib, json, math, os, random, re, statistics, sys
import concurrent.futures as cf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

EXP = "m14_openai_nexttoken"
SYSTEM = ("Eres un motor de autocompletado de textos periodísticos. Continúa el texto exactamente desde donde se corta, "
          "sin repetir nada y sin comentarios.")
CONTEXT_TOKENS = 300   # tokens of article text before the scored word (plus the headline)
MIN_POS = 40           # first scorable token position (enough context)
TOP = 20
FLOOR_PAD = math.log(0.5)  # absent word: score = (20th logprob) + log(0.5), a conservative floor


def enc():
    import tiktoken
    return tiktoken.get_encoding("o200k_base")  # gpt-4o / gpt-4.1 / gpt-5 family


def load(path, n, seed):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    rows = [r for r in rows if r.get("n_words", 0) >= 300]
    random.Random(seed).shuffle(rows)
    return rows[:n]


def positions(text, k, seed, e):
    """K word-start positions (token begins with a space + letter, >= 3 letters), fixed by seed."""
    toks = e.encode(text)
    cand = [i for i in range(MIN_POS, len(toks)) if re.fullmatch(r" [^\W\d_]{3,}", e.decode([toks[i]]))]
    random.Random(seed).shuffle(cand)
    return toks, sorted(cand[:k])


def prompt_for(title, toks, i, e):
    ctx = e.decode(toks[max(0, i - CONTEXT_TOKENS):i])
    return f"{title}\n\n{'…' if i > CONTEXT_TOKENS else ''}{ctx}"


def score_top(top, true_word, e=None):
    """log-prob that the reply starts with the true word: the first generated token usually has no leading space, so
    the model often splits the word ("seg" + "uridad"). Accepted first tokens: the first token of the word tokenized
    without a space, and the word with a space (one token for common words). Absent from the top 20 -> floor."""
    e = e or enc()
    tw = true_word.strip()
    ok = {e.decode(e.encode(tw)[:1]), e.decode(e.encode(" " + tw)[:1])}
    ps = [math.exp(t["logprob"]) for t in top if t["token"] in ok]
    if ps:
        return math.log(min(1.0, sum(ps))), True
    return (min(t["logprob"] for t in top) if top else -20.0) + FLOOR_PAD, False


def one(model, art, i, toks, e, rep):
    from probe import ask_openai
    true_word = e.decode([toks[i]])
    p = prompt_for(art["title"], toks, i, e)
    extra = {"logprobs": True, "top_logprobs": TOP}
    kw = {"reasoning_effort": "none"} if model.startswith("gpt-5") else {}
    text, rec = ask_openai(EXP, model, p, system=SYSTEM, max_tokens=1, temperature=0, seed=0, extra=extra,
                           meta={"article_id": art["id"], "set": art["set"], "pos": i, "true_word": true_word,
                                 "repeat": rep}, **kw)
    if rec["stop_reason"] == "api_error":
        return {"api_error": True, "article_id": art["id"], "pos": i, "repeat": rep}
    ch = rec["response"]["choices"][0]
    top = ((ch.get("logprobs") or {}).get("content") or [{}])[0].get("top_logprobs", [])
    lp, found = score_top(top, true_word, e)
    u = rec["response"].get("usage", {})
    return {"article_id": art["id"], "url": art["url"], "set": art["set"], "pub_date": art["pub_date"], "pos": i,
            "repeat": rep, "true_word": true_word, "gen": text, "logprob": round(lp, 4), "in_top20": found,
            "top1": top[0]["token"] if top else None, "top": [[t["token"], round(t["logprob"], 4)] for t in top], "model": model, "model_reported": rec["model_reported"],
            "prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"),
            "evidence_sha256": rec["sha256"], "api_error": False}


def pilot(model, n, k, repeat, seed, workers):
    e = enc()
    arts = [dict(a, set="member") for a in load("data/cc/members.jsonl", n, seed)] + \
           [dict(a, set="control") for a in load("data/cc/controls.jsonl", n, seed)]
    out = f"results/m14_pilot_{model}.jsonl"
    done = set()
    if os.path.exists(out):
        done = {(r["article_id"], r["pos"], r["repeat"]) for r in map(json.loads, open(out)) if not r.get("api_error")}
    jobs = []
    for j, a in enumerate(arts):
        toks, pos = positions(a["text"], k, seed + j, e)
        reps = 2 if (j % n) < repeat else 1  # first `repeat` articles of each set are scored twice
        jobs += [(a, i, toks, r) for i in pos for r in range(reps) if (a["id"], i, r) not in done]
    print(f"{model}: {len(jobs)} calls", flush=True)
    with open(out, "a", encoding="utf-8") as f, cf.ThreadPoolExecutor(workers) as ex:
        for c, r in enumerate(ex.map(lambda x: one(model, *x[:3], e, x[3]), jobs)):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            if c % 100 == 99:
                print(f"  {c + 1}/{len(jobs)}", flush=True)


def rescore(rows):
    """Re-score every row from the raw top-20 list in its evidence record, so scorer fixes apply to earlier calls."""
    e, need = enc(), {r["evidence_sha256"] for r in rows if "top" not in r}
    ev = {}
    if need:
        for l in open(f"evidence/{EXP}/calls.jsonl", encoding="utf-8"):
            r = json.loads(l)
            if r["sha256"] in need:
                ch = r["response"]["choices"][0]
                ev[r["sha256"]] = [[t["token"], t["logprob"]] for t in
                                   ((ch.get("logprobs") or {}).get("content") or [{}])[0].get("top_logprobs", [])]
    for r in rows:
        top = r.get("top") or ev.get(r["evidence_sha256"], [])
        r["top"] = top
        lp, found = score_top([{"token": t, "logprob": l} for t, l in top], r["true_word"], e)
        r["logprob"], r["in_top20"] = round(lp, 4), found
        r["top1_ok"] = bool(top) and top[0][0] in {e.decode(e.encode(r["true_word"].strip())[:1]),
                                                     e.decode(e.encode(r["true_word"])[:1])}


# ---------------------------------------------------------------- main run (docs/prereg/m14_openai_nexttoken.md)
MAIN_K, MAIN_MAX_POS, PILOT_N, PILOT_SEED, N_REPEAT = int(os.environ.get("M14_K", 30)), 330, 10, 14, int(os.environ.get("M14_REPEAT", 30))
MAIN_N = int(os.environ.get("M14_N", 10**9))  # articles per set (docs/prereg/m14_amendment1_gpt41_20261203.md); default = all


def main_articles():
    out = []
    for path, st in (("data/cc/members.jsonl", "member"), ("data/cc/controls.jsonl", "control")):
        rows = load(path, 10**9, PILOT_SEED)
        out += [dict(a, set=st) for a in rows[PILOT_N:PILOT_N + MAIN_N]]  # the first PILOT_N after the pilot's shuffle were the pilot
    return out


def main_positions(a, e):
    toks = e.encode(a["text"])
    cand = [i for i in range(MIN_POS, min(MAIN_MAX_POS, len(toks))) if re.fullmatch(r" [^\W\d_]{3,}", e.decode([toks[i]]))]
    rnd = random.Random(int(hashlib.sha256(a["id"].encode()).hexdigest()[:12], 16))
    rnd.shuffle(cand)
    return toks, sorted(cand[:MAIN_K])


def run_main(model, workers):
    e = enc()
    arts = main_articles()
    out = f"results/m14_{model}.jsonl"
    done = set()
    if os.path.exists(out):
        done = {(r["article_id"], r["pos"], r["repeat"]) for r in map(json.loads, open(out)) if not r.get("api_error")}
    rep_ids = set()
    for st in ("member", "control"):  # repeatability subset: first N_REPEAT articles of each set
        rep_ids |= {a["id"] for a in [x for x in arts if x["set"] == st][:N_REPEAT]}
    jobs = []
    for a in arts:
        toks, pos = main_positions(a, e)
        jobs += [(a, i, toks, 0) for i in pos if (a["id"], i, 0) not in done]
    for a in arts:  # repeats last, so the primary data come first
        if a["id"] in rep_ids:
            toks, pos = main_positions(a, e)
            jobs += [(a, i, toks, 1) for i in pos if (a["id"], i, 1) not in done]
    print(f"{model}: {len(arts)} articles, {len(jobs)} calls to run", flush=True)
    errors = 0
    with open(out, "a", encoding="utf-8") as f, cf.ThreadPoolExecutor(workers) as ex:
        for c, r in enumerate(ex.map(lambda x: one(model, *x[:3], e, x[3]), jobs)):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            errors = errors + 1 if r.get("api_error") else 0
            if errors >= 50:
                print("50 consecutive API errors: stopping (quota/billing?)", flush=True)
                os._exit(2)
            if c % 1000 == 999:
                print(f"  {c + 1}/{len(jobs)}", flush=True)
    print("done", flush=True)


def analyze(model):
    import numpy as np
    from scipy.stats import mannwhitneyu
    rows = [r for r in map(json.loads, open(f"results/m14_{model}.jsonl")) if not r.get("api_error")]
    rescore(rows)
    ref = {(r["id"], r["set"]): -r["loss"] for r in map(json.loads, open("results/m5_gpt2es.jsonl"))}
    meta = {(a["id"], a["set"]): a for a in main_articles()}
    by = {}
    for r in rows:
        if r["repeat"] == 0:
            by.setdefault((r["article_id"], r["set"]), []).append(r)
    arts = []
    for k, v in by.items():
        if k not in ref or len(v) < MAIN_K:
            continue
        lps = sorted(x["logprob"] for x in v)
        arts.append({"id": k[0], "set": k[1], "S": statistics.mean(lps), "mink": statistics.mean(lps[:MAIN_K // 5]), "R": ref[k],
                     "pub_date": meta[k]["pub_date"], "section": meta[k]["section"],
                     "cov": statistics.mean(x["in_top20"] for x in v), "top1": statistics.mean(x["top1_ok"] for x in v)})

    def resid(score, sub):
        c = [a for a in sub if a["set"] == "control"] if any(a["set"] == "control" for a in sub) else sub
        b, a0 = np.polyfit([a["R"] for a in c], [a[score] for a in c], 1)
        return {a["id"] + a["set"]: a[score] - (a0 + b * a["R"]) for a in sub}

    def test(x, y, alt="greater"):
        if not x or not y:
            return None
        t = mannwhitneyu(x, y, alternative=alt)
        return {"n": [len(x), len(y)], "auc": round(float(t.statistic) / (len(x) * len(y)), 4), "p": float("%.3g" % t.pvalue)}

    M = [a for a in arts if a["set"] == "member"]; C = [a for a in arts if a["set"] == "control"]
    res = {"model": model, "articles": {"member": len(M), "control": len(C)}}
    rs = resid("S", arts)
    res["primary_calibrated_S"] = test([rs[a["id"] + "member"] for a in M], [rs[a["id"] + "control"] for a in C])
    res["uncalibrated_S"] = test([a["S"] for a in M], [a["S"] for a in C])
    rk = resid("mink", arts)
    res["min20_calibrated"] = test([rk[a["id"] + "member"] for a in M], [rk[a["id"] + "control"] for a in C])
    res["coverage"] = {st: round(statistics.mean(a["cov"] for a in g), 4) for st, g in (("member", M), ("control", C))}
    res["top1"] = {st: round(statistics.mean(a["top1"] for a in g), 4) for st, g in (("member", M), ("control", C))}
    # placebos: residuals from the same control-fitted line
    early = [rs[a["id"] + "control"] for a in C if a["pub_date"] <= "20251130"]
    late = [rs[a["id"] + "control"] for a in C if a["pub_date"] > "20251130"]
    res["placebo_controls_SepNov2025_vs_Dec2025Mar2026"] = test(early, late, "two-sided")
    m20 = [rs[a["id"] + "member"] for a in M if a["pub_date"].startswith("2020")]
    m22 = [rs[a["id"] + "member"] for a in M if a["pub_date"].startswith("2022")]
    res["placebo_members_2020_vs_2022"] = test(m20, m22, "two-sided")
    # section-matched (stratified): per section with >= 10 in both sets, Mann-Whitney; combined with Stouffer weights
    from scipy.stats import norm
    zs, ws, secs = [], [], {}
    for sec in sorted({a["section"] for a in arts}):
        x = [rs[a["id"] + "member"] for a in M if a["section"] == sec]; y = [rs[a["id"] + "control"] for a in C if a["section"] == sec]
        if len(x) >= 10 and len(y) >= 10:
            t = test(x, y); secs[sec] = t
            zs.append(norm.isf(t["p"])); ws.append((len(x) * len(y) / (len(x) + len(y))) ** 0.5)
    if zs:
        z = sum(w * q for w, q in zip(ws, zs)) / sum(w * w for w in ws) ** 0.5
        res["section_matched"] = {"sections": secs, "stouffer_z": round(z, 3), "p": float("%.3g" % norm.sf(z))}
    pair = {}
    for r in rows:
        pair.setdefault((r["article_id"], r["pos"]), {})[r["repeat"]] = r["logprob"]
    d = [abs(v[0] - v[1]) for v in pair.values() if 0 in v and 1 in v]
    res["repeatability"] = {"pairs": len(d), "median_abs_diff": round(statistics.median(d), 4) if d else None,
                            "share_identical": round(sum(x == 0 for x in d) / len(d), 4) if d else None}
    pin, pout = next((v for k_, v in PRICE.items() if model.startswith(k_)), (0, 0))
    res["calls"] = len(rows)
    res["cost_usd"] = round(sum(r["prompt_tokens"] or 0 for r in rows) * pin / 1e6 + sum(r["completion_tokens"] or 0 for r in rows) * pout / 1e6, 3)
    print(json.dumps(res, indent=1))
    json.dump(res, open(f"results/m14_summary_{model}.json", "w"), indent=1)


PRICE = {"gpt-4o-mini": (0.15, 0.6), "gpt-4.1": (2.0, 8.0), "gpt-4o": (2.5, 10.0)}  # US$ per 1M in/out


def summary():
    from scipy.stats import mannwhitneyu
    res = {}
    for p in sorted(glob.glob("results/m14_pilot_*.jsonl")):
        model = os.path.basename(p)[len("m14_pilot_"):-len(".jsonl")]
        rows = [r for r in map(json.loads, open(p)) if not r.get("api_error")]
        rescore(rows)
        r0 = [r for r in rows if r["repeat"] == 0]
        by = {}
        for r in r0:
            by.setdefault((r["set"], r["article_id"]), []).append(r["logprob"])
        art = {st: [statistics.mean(v) for (s, _), v in by.items() if s == st] for st in ("member", "control")}
        pair = {}
        for r in rows:
            pair.setdefault((r["article_id"], r["pos"]), {})[r["repeat"]] = r
        pairs = [(v[0], v[1]) for v in pair.values() if 0 in v and 1 in v]
        same_top1 = sum(a["top"][:1] == b["top"][:1] or (a["top"] and b["top"] and a["top"][0][0] == b["top"][0][0]) for a, b in pairs)
        dlp = [abs(a["logprob"] - b["logprob"]) for a, b in pairs]
        pin, pout = next((v for k_, v in PRICE.items() if model.startswith(k_)), (0, 0))
        cost = sum(r["prompt_tokens"] or 0 for r in rows) * pin / 1e6 + sum(r["completion_tokens"] or 0 for r in rows) * pout / 1e6
        mw = mannwhitneyu(art["member"], art["control"], alternative="greater") if art["member"] and art["control"] else None
        res[model] = {
            "calls": len(rows), "cost_usd": round(cost, 4),
            "coverage_in_top20": {st: round(statistics.mean(r["in_top20"] for r in r0 if r["set"] == st), 3) for st in ("member", "control")},
            "top1_correct": {st: round(statistics.mean(r["top1_ok"] for r in r0 if r["set"] == st), 3) for st in ("member", "control")},
            "article_mean_logprob": {st: {"n": len(v), "median": round(statistics.median(v), 3)} for st, v in art.items() if v},
            "member_gt_control_mannwhitney_p (uncalibrated, exploratory)": round(mw.pvalue, 4) if mw else None,
            "repeatability": {"pairs": len(pairs), "same_top1": same_top1,
                              "median_abs_diff_logprob": round(statistics.median(dlp), 4) if dlp else None,
                              "max_abs_diff_logprob": round(max(dlp), 4) if dlp else None},
        }
        print(model, json.dumps(res[model], indent=1))
    json.dump(res, open("results/m14_pilot_summary.json", "w"), indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pilot", "summary", "run", "analyze"])
    ap.add_argument("--model")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--seed", type=int, default=14)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    {"pilot": lambda: pilot(a.model, a.n, a.k, a.repeat, a.seed, a.workers), "summary": summary,
     "run": lambda: run_main(a.model, a.workers), "analyze": lambda: analyze(a.model)}[a.cmd]()
