"""M15 step 2: is a markup string present in public GitHub code (scrapers, filter lists)? Read-only code search.

Usage: python src/m15_code_search.py STRING...   (token from /root/.gh_token, sent to api.github.com only)
Appends to results/m15_code_search.jsonl: time, query, total_count, incomplete flag, up to 10 repo/path hits.
"Not found" is weak: the API indexes default branches and small files only. Own repo hits are listed and flagged.
"""
import datetime, json, sys, time
import requests

T = open("/root/.gh_token").read().strip()
for s in sys.argv[1:]:
    for suffix in ("", " lavanguardia"):
        q = f'"{s}"{suffix}'
        while True:
            r = requests.get("https://api.github.com/search/code", params={"q": q, "per_page": 10}, timeout=60,
                             headers={"Authorization": f"Bearer {T}", "Accept": "application/vnd.github+json"})
            if r.status_code in (403, 429) and r.headers.get("X-RateLimit-Remaining") == "0":
                time.sleep(max(2, int(r.headers["X-RateLimit-Reset"]) - time.time() + 1)); continue
            break
        j = r.json()
        row = {"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "query": q,
               "status": r.status_code, "total_count": j.get("total_count"), "incomplete": j.get("incomplete_results"),
               "error": None if r.ok else j.get("message"),
               "hits": [i["repository"]["full_name"] + ":" + i["path"] for i in j.get("items", [])]}
        row["own_repo_hits"] = sum(h.lower().startswith("rtous/") for h in row["hits"])
        open("results/m15_code_search.jsonl", "a").write(json.dumps(row) + "\n")
        print(row["status"], row["total_count"], q, row["error"] or row["hits"][:3], flush=True)
        time.sleep(7)
