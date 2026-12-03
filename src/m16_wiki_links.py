"""M16: La Vanguardia article URLs cited on Wikipedia (external-link index, articles namespace) -> data/m16/wiki_links.jsonl."""
import json, os, re, sys, time
import requests
OUT = "data/m16/wiki_links.jsonl"
LANGS = sys.argv[1:] or ["es", "ca", "en", "gl", "eu", "fr", "pt", "it", "de"]
done = {json.loads(l)["lang"] for l in open(OUT)} if os.path.exists(OUT) else set()
for lang in LANGS:
    if lang in done:
        continue
    rows, n = [], 0
    for host in ("www.lavanguardia.com", "lavanguardia.com"):
        for proto in ("https", "http"):
            cont = {}
            while True:
                r = requests.get(f"https://{lang}.wikipedia.org/w/api.php", timeout=90, headers={"User-Agent": "research-provenance-check/0.1"},
                                 params={"action": "query", "list": "exturlusage", "euquery": host, "euprotocol": proto, "eunamespace": 0, "eulimit": 500,
                                         "euprop": "title|url", "format": "json", "maxlag": 5, **cont})
                if r.status_code != 200 or "error" in r.json():  # obey Retry-After; never give up mid-list (a truncated list fakes "unlinked")
                    w = int(r.headers.get("Retry-After") or 30)
                    n += 1
                    if n > 60:
                        sys.exit(f"{lang}: too many errors, nothing written for this language")
                    time.sleep(w + 2); continue
                j = r.json()
                rows += [(e["url"], e["title"]) for e in j.get("query", {}).get("exturlusage", [])]
                cont = j.get("continue")
                time.sleep(3)
                if not cont: break
    with open(OUT, "a") as f:
        for u, t in sorted(set(rows)):
            f.write(json.dumps({"lang": lang, "url": u, "page": t}, ensure_ascii=False) + "\n")
    print(lang, len(set(rows)), flush=True)
