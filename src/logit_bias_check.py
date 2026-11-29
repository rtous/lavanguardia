"""Does OpenAI's `logit_bias` change the returned log-probabilities? (neutral sentence, no article text)

If the returned logprobs are those of the BIASED distribution, the unbiased probability of a token t pushed by b is
recoverable: p = p' / (e^b (1 - p') + p'). Validation: take a token that is already in the top 20 without bias (known
p), push it by b, recover p from p' and compare. Also push a token that is NOT in the top 20, to see whether it appears.
Every call is logged in evidence/logit_bias_check/calls.jsonl.
  python -I src/logit_bias_check.py [model ...]   -> results/logit_bias_check.json
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from probe import ask_openai
import tiktoken

EXP = "logit_bias_check"
E = tiktoken.get_encoding("o200k_base")
SYSTEM = "Eres un motor de autocompletado. Continúa el texto exactamente desde donde se corta, sin comentarios."
TEXT = "El mar estaba en calma aquella"
MODELS = sys.argv[1:] or ["gpt-4o-mini-2024-07-18", "gpt-4.1-2025-04-14"]
BIASES = (2, 5, 10)


def call(model, bias=None, tag=""):
    extra = {"logprobs": True, "top_logprobs": 20, **({"logit_bias": bias} if bias else {})}
    _, rec = ask_openai(EXP, model, TEXT, system=SYSTEM, max_tokens=1, temperature=0, seed=0, extra=extra,
                        meta={"purpose": "logit_bias check", "tag": tag})
    if rec["stop_reason"] == "api_error":
        return None, rec
    ch = rec["response"]["choices"][0]
    top = ((ch.get("logprobs") or {}).get("content") or [{}])[0].get("top_logprobs", [])
    return {t["token"]: t["logprob"] for t in top}, rec


out = {}
for m in MODELS:
    res = {"baseline": None, "in_top": [], "outside": []}
    base, rec = call(m, tag="baseline")
    if base is None:
        out[m] = {"error": rec["response"].get("error")}; print(m, "error", out[m]); continue
    res["baseline"] = base
    ranked = sorted(base.items(), key=lambda kv: -kv[1])
    # validation: tokens ranked ~5th and ~15th (known unbiased p)
    for tok, lp in [ranked[4], ranked[min(14, len(ranked) - 1)]]:
        ids = E.encode(tok)
        if len(ids) != 1:
            continue
        for b in BIASES:
            got, rec = call(m, {str(ids[0]): b}, tag=f"validate {tok!r} b={b}")
            if got is None:
                res["in_top"].append({"token": tok, "bias": b, "error": rec["response"].get("error")}); continue
            lp2 = got.get(tok)
            rec_p = None if lp2 is None else (math.exp(lp2) / (math.exp(b) * (1 - math.exp(lp2)) + math.exp(lp2)))
            # did the OTHER tokens' logprobs change? (biased distribution renormalized)
            others = [got[k] - base[k] for k in base if k != tok and k in got]
            res["in_top"].append({"token": tok, "bias": b, "p_unbiased_true": round(math.exp(lp), 6),
                                  "p_returned": None if lp2 is None else round(math.exp(lp2), 6),
                                  "p_recovered": None if rec_p is None else round(rec_p, 6),
                                  "median_shift_other_tokens": round(sorted(others)[len(others) // 2], 4) if others else None,
                                  "sha256": rec["sha256"]})
    # a token outside the top 20
    for word in (" jirafa", " violín"):
        ids = E.encode(word)
        tok = E.decode(ids[:1])
        if tok in base:
            continue
        for b in BIASES:
            got, rec = call(m, {str(ids[0]): b}, tag=f"outside {tok!r} b={b}")
            if got is None:
                res["outside"].append({"token": tok, "bias": b, "error": rec["response"].get("error")}); continue
            lp2 = got.get(tok)
            res["outside"].append({"token": tok, "bias": b, "appears": lp2 is not None,
                                   "p_returned": None if lp2 is None else round(math.exp(lp2), 6),
                                   "p_recovered": None if lp2 is None else
                                   round(math.exp(lp2) / (math.exp(b) * (1 - math.exp(lp2)) + math.exp(lp2)), 8),
                                   "sha256": rec["sha256"]})
    out[m] = res
    print("==", m)
    for r in res["in_top"] + res["outside"]:
        print("  ", {k: v for k, v in r.items() if k != "sha256"})
json.dump(out, open("results/logit_bias_check.json", "w"), indent=1, ensure_ascii=False)
