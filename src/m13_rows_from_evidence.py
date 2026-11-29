"""Rebuild M13 result rows for an API model from its raw evidence records (no new queries), with run()'s scoring.
Written 2026-11-29 after 27 GPT-5.4 rows were lost from results/ by a git stash during the run (the raw records in
evidence/m13_most_copied/calls.jsonl were complete). `check` rebuilds the rows that survived and compares them field by
field with the originals; `fill` appends the missing rows, flagged "rebuilt_from_evidence": true.
  python -I src/m13_rows_from_evidence.py check|fill --model gpt-5.4-2026-03-05"""
import argparse, json, sys
sys.path.insert(0, "src")
from m13_most_copied import jobs, score, N_ATTEMPTS, EXP  # noqa: E402


def records(model):
    R = {}
    for l in open(f"evidence/{EXP}/calls.jsonl"):
        r = json.loads(l)
        if r.get("model_requested") == model:
            k = (str(r["meta"]["id"]), r["meta"]["offset"], r["meta"]["attempt"])
            assert k not in R, f"duplicate record {k}"
            R[k] = r
    return R


def text(r):
    c = (r["response"].get("choices") or [{}])[0]
    return (c.get("message") or {}).get("content") or ""


def build(model, d, a, b, e, R):
    recs = [R[(str(d["id"]), a, i)] for i in range(N_ATTEMPTS)]
    texts = [text(r) for r in recs]
    true = " ".join(d["text"].split()[b:e])
    att = [score(t, true) for t in texts]
    own = [x["lcs_words"] for x in att if not x["lcs_in_quotes"]] or [0]
    return {"id": d["id"], "set": d["set"], "rank": d.get("rank"), "copies": d.get("copies"), "tag": d.get("tag"),
            "offset": a, "prefix_words": b - a, "true_words": e - b, "pub_date": d["pub_date"], "model": model,
            "model_reported": sorted({str(r["model_reported"]) for r in recs}), "precision": "api",
            "sha256": [r["sha256"] for r in recs], "greedy_lcs": att[0]["lcs_words"],
            "best_lcs": max(x["lcs_words"] for x in att), "best_lcs_outside_quotes": max(own), "attempts": att,
            "stop_reasons": [str(r["stop_reason"]) for r in recs], "empty_attempts": sum(not t.strip() for t in texts)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["check", "fill"]); ap.add_argument("--model", required=True)
    a = ap.parse_args()
    out = f"results/m13_most_copied_{a.model}.jsonl"
    have = {(str(r["id"]), r["offset"]): r for r in map(json.loads, open(out))}
    R = records(a.model)
    if a.cmd == "check":
        bad = 0
        for d, x, b, e in jobs(api=True):
            k = (str(d["id"]), x)
            if k in have:
                new, old = build(a.model, d, x, b, e, R), have[k]
                diff = [f for f in new if f != "latency_s" and new[f] != old.get(f)]
                bad += bool(diff)
                if diff:
                    print("DIFF", k, diff)
        print(f"checked {len(have)} surviving rows: {len(have) - bad} identical, {bad} differ")
    else:
        n = 0
        with open(out, "a", encoding="utf-8") as f:
            for d, x, b, e in jobs(api=True):
                if (str(d["id"]), x) not in have:
                    row = dict(build(a.model, d, x, b, e, R), rebuilt_from_evidence=True)
                    f.write(json.dumps(row, ensure_ascii=False) + "\n"); n += 1
        print(f"appended {n} rows rebuilt from evidence")


if __name__ == "__main__":
    main()
