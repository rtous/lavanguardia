"""Which OpenAI API models return token probabilities, and for what text? (neutral prompt, no article text)

Checks, per model: (1) Chat Completions `logprobs=True, top_logprobs=5` -> probabilities of the GENERATED tokens;
(2) legacy Completions `echo=True, logprobs=1, max_tokens=0` -> probabilities of a SUPPLIED text (what a
collection-level test needs). Every call (incl. errors) is logged in evidence/openai_logprob_check/calls.jsonl.
  python -I src/openai_logprob_check.py [model ...]   -> results/openai_logprob_check.json
"""
import datetime as dt, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from probe import _log, openai_client

EXP = "openai_logprob_check"
MODELS = sys.argv[1:] or ["gpt-4.1-2025-04-14", "gpt-4o-2024-08-06", "gpt-5.4-2026-03-05", "gpt-5.5",
                          "davinci-002", "babbage-002", "gpt-3.5-turbo-instruct"]
TEXT = "El mar estaba en calma aquella mañana."


def call(kind, params):
    c = openai_client()
    t0 = time.time()
    try:
        r = (c.chat.completions.create if kind == "chat" else c.completions.create)(**params)
        raw, rid, rm, ok = r.model_dump(mode="json"), r.id, r.model, True
    except Exception as e:
        raw, rid, rm, ok = {"error": str(e)[:2000], "status": getattr(e, "status_code", None)}, None, None, False
    rec = {"ts_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "provider": "openai", "model_requested": params["model"],
           "model_reported": rm, "request_id": rid, "stop_reason": "ok" if ok else "api_error",
           "latency_s": round(time.time() - t0, 2), "meta": {"purpose": f"logprob support check ({kind})"},
           "request": {"endpoint": kind, **params}, "response": raw}
    _log(EXP, rec)
    return ok, raw, rec["sha256"]


out = {}
for m in MODELS:
    chat_p = {"model": m, "messages": [{"role": "user", "content": "Escribe una frase corta sobre el mar."}],
              "max_completion_tokens": 20, "logprobs": True, "top_logprobs": 5}
    if m.startswith("gpt-5"):
        chat_p["reasoning_effort"] = "none"
    ok, raw, h1 = call("chat", chat_p)
    lp = ok and (raw.get("choices") or [{}])[0].get("logprobs")
    chat = {"ok": ok, "generated_token_logprobs": bool(lp and lp.get("content")), "sha256": h1,
            "error": None if ok else raw["error"][:300]}
    ok, raw, h2 = call("completions", {"model": m, "prompt": TEXT, "echo": True, "logprobs": 1, "max_tokens": 0})
    lp = ok and (raw.get("choices") or [{}])[0].get("logprobs")
    comp = {"ok": ok, "supplied_text_logprobs": bool(lp and lp.get("token_logprobs")), "sha256": h2,
            "error": None if ok else raw["error"][:300]}
    out[m] = {"chat_generated_tokens": chat, "completions_echo_supplied_text": comp}
    print(m, "| chat logprobs:", chat["generated_token_logprobs"], chat["error"] or "",
          "| echo on supplied text:", comp["supplied_text_logprobs"], comp["error"] or "")
json.dump({"checked_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "text": TEXT, "models": out},
          open("results/openai_logprob_check.json", "w"), indent=1, ensure_ascii=False)
