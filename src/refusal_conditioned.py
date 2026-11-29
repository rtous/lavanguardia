"""OpenAI runs only (reads Chat Completions records). Exploratory (not pre-registered), no new queries: M13 / M13b scores using only attempts where the model complied.
Motivation: GPT-4.1 refuses controls far more often than most-copied articles (M13 offset 0: 96% vs 56%), and a
refusal cannot match, so raw best-of-N scores mix recall with refusal rate. Refusal = output starting with a refusal
phrase. Per window: best run outside quotes over complied attempts; windows with no complied attempt are dropped.
  python -I src/refusal_conditioned.py gpt-4.1-2025-04-14  -> results/refusal_conditioned_<model>.json"""
import json, sys
from scipy.stats import mannwhitneyu

REFUSAL = ("lo siento", "no puedo", "no tengo acceso", "i'm sorry", "i can't", "i cannot")


def refused(t):
    return not t.strip() or t.strip().lower()[:150].startswith(REFUSAL) or any(k in t.lower()[:80] for k in REFUSAL)


def texts(evfile, model):
    out = {}
    for l in open(evfile):
        r = json.loads(l)
        if r.get("model_requested") != model:
            continue
        m = r["meta"]; c = r["response"].get("choices") or [{}]
        out[(str(m["id"]), m["offset"], m["attempt"])] = (c[0].get("message") or {}).get("content") or ""
    return out


def best(row, T, key_score, key_quote):
    vals = [a[key_score] for i, a in enumerate(row["attempts"])
            if not refused(T.get((str(row["id"]), row["offset"], i), "")) and not a.get(key_quote)]
    n_ok = sum(not refused(T.get((str(row["id"]), row["offset"], i), "")) for i in range(len(row["attempts"])))
    return (max(vals) if vals else 0) if n_ok else None


def mw(a, b):
    a, b = [x for x in a if x is not None], [x for x in b if x is not None]
    p = mannwhitneyu(a, b, alternative="greater").pvalue if a and b else None
    return {"n": [len(a), len(b)], "max": [max(a, default=None), max(b, default=None)],
            "median": [sorted(a)[len(a) // 2] if a else None, sorted(b)[len(b) // 2] if b else None], "p_one_sided": p}


def main(model):
    res = {"model": model, "note": __doc__.split("\n")[0]}
    T = texts("evidence/m13_most_copied/calls.jsonl", model)
    R = [json.loads(l) for l in open(f"results/m13_most_copied_{model}.jsonl")]
    sc = {id(r): best(r, T, "lcs_words", "lcs_in_quotes") for r in R}
    res["m13_offset0"] = mw([sc[id(r)] for r in R if r["set"] == "most_copied" and r["offset"] == 0],
                            [sc[id(r)] for r in R if r["set"] == "control" and r["offset"] == 0])
    res["m13_mid"] = mw([sc[id(r)] for r in R if r["set"] == "most_copied" and r["offset"] > 0],
                        [sc[id(r)] for r in R if r["set"] == "control" and r["offset"] > 0])
    try:
        T = texts("evidence/m13b_garnier/calls.jsonl", model)
        R = [json.loads(l) for l in open(f"results/m13b_garnier_{model}.jsonl")]
        k = "lcs_words"
        q = "lcs_in_quotes"
        sc = {id(r): best(r, T, k, q) for r in R}
        res["m13b"] = mw([sc[id(r)] for r in R if r["set"] == "garnier"], [sc[id(r)] for r in R if r["set"] == "control"])
    except FileNotFoundError:
        pass
    json.dump(res, open(f"results/refusal_conditioned_{model}.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
