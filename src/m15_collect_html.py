"""M15 step 1: sample raw article HTML from Common Crawl, for La Vanguardia and other outlets, with provenance.

Output: data/m15/html/<host>/<crawl>/<n>.html.gz  and data/m15/pages.jsonl (url, crawl, capture ts, WARC location, SHA-256).
Resumable: a (host, crawl) pair listed in data/m15/done.jsonl is skipped. No model is queried.
"""
import collections, gzip, hashlib, io, json, os, random, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from warcio.archiveiterator import ArchiveIterator
from cc_static_index import blocks, read_block, rget

OUT = "data/m15"
LV_CRAWLS = ["CC-MAIN-2014-23", "CC-MAIN-2015-18", "CC-MAIN-2016-18", "CC-MAIN-2016-50", "CC-MAIN-2017-26", "CC-MAIN-2017-51",
             "CC-MAIN-2018-26", "CC-MAIN-2018-51", "CC-MAIN-2019-26", "CC-MAIN-2019-51", "CC-MAIN-2020-24", "CC-MAIN-2020-50",
             "CC-MAIN-2021-25", "CC-MAIN-2021-49", "CC-MAIN-2022-27", "CC-MAIN-2022-49", "CC-MAIN-2023-23", "CC-MAIN-2023-50",
             "CC-MAIN-2024-10", "CC-MAIN-2024-26", "CC-MAIN-2024-51", "CC-MAIN-2025-13", "CC-MAIN-2025-26", "CC-MAIN-2025-38",
             "CC-MAIN-2025-51", "CC-MAIN-2026-04", "CC-MAIN-2026-08", "CC-MAIN-2026-12"]
OTHER_CRAWLS = ["CC-MAIN-2016-50", "CC-MAIN-2019-26", "CC-MAIN-2022-27", "CC-MAIN-2024-26", "CC-MAIN-2026-08"]
OTHERS = {"elpais.com": "com,elpais)/", "elmundo.es": "es,elmundo)/", "abc.es": "es,abc)/", "elperiodico.com": "com,elperiodico)/",
          "elconfidencial.com": "com,elconfidencial)/", "eldiario.es": "es,eldiario)/", "20minutos.es": "es,20minutos)/",
          "elespanol.com": "com,elespanol)/", "ara.cat": "cat,ara)/", "lavozdegalicia.es": "es,lavozdegalicia)/",
          "mundodeportivo.com": "com,mundodeportivo)/"}  # mundodeportivo.com = same publisher (Godó)
LV_RE = re.compile(r"lavanguardia\.com/([a-z0-9\-]+)(?:/[a-z0-9\-]+)*/(\d{8})/(\d+)/[^/?]+\.html$")
GEN_RE = re.compile(r"https?://[^/]+/.*(?:[a-z0-9]+-){4,}[a-z0-9]+", re.I)


def sample(crawl, prefix, lv, n, rng):
    bl = blocks(crawl, prefix)
    pick = bl if len(bl) <= 8 else [bl[int(i * len(bl) / 8)] for i in range(8)]
    by, seen, total = collections.defaultdict(list), set(), 0
    for ent in pick:
        for r in read_block(crawl, ent):
            u = r.get("url", "")
            if not r["surt"].startswith(prefix) or r.get("status") != "200" or "html" not in r.get("mime", "") or u in seen:
                continue
            m = LV_RE.search(u) if lv else GEN_RE.match(u.split("?")[0])
            if not m or "?" in u or int(r["length"]) > 900000:
                continue
            seen.add(u); total += 1
            by[m.group(1) if lv else u.split("/")[3]].append(r)
    for v in by.values():
        rng.shuffle(v)
    # sections weighted by size (random draw over all sampled pages), max 4 per section
    allr = [r for v in by.values() for r in v[:4]] if lv else [r for v in by.values() for r in v[:3]]
    rng.shuffle(allr)
    return allr[:3 * n], {"blocks": len(bl), "blocks_read": len(pick), "article_urls_seen": total,
                      "article_urls_est": round(total * len(bl) / max(1, len(pick)))}


def fetch(r):  # few tries: throttled WARC files are skipped and another candidate page is used
    off, ln = int(r["offset"]), int(r["length"])
    raw = rget(r["filename"], off, off + ln - 1, tries=2)
    for rec in ArchiveIterator(io.BytesIO(raw)):
        if rec.rec_type == "response":
            return hashlib.sha256(raw).hexdigest(), rec.content_stream().read()
    return None, None


def job(host, crawl, prefix, n):
    rng = random.Random(f"{host}|{crawl}")
    d = f"{OUT}/html/{host}/{crawl}"
    try:
        recs, info = sample(crawl, prefix, host == "lavanguardia.com", n, rng)
    except FileNotFoundError:
        return [], {"host": host, "crawl": crawl, "error": "no static index"}
    os.makedirs(d, exist_ok=True)
    rows = []
    for i, r in enumerate(recs):
        if len(rows) >= n:
            break
        try:
            sha, html = fetch(r)
        except Exception as e:
            print("fetch failed", host, crawl, e, file=sys.stderr); continue
        if not html or len(html) < 5000:
            continue
        with gzip.GzipFile(f"{d}/{i}.html.gz", "wb", mtime=0) as f:
            f.write(html)
        rows.append({"host": host, "crawl": crawl, "file": f"{d}/{i}.html.gz", "url": r["url"], "capture_ts": r["timestamp"],
                     "warc_filename": r["filename"], "warc_offset": r["offset"], "warc_length": r["length"],
                     "warc_record_sha256": sha, "html_sha256": hashlib.sha256(html).hexdigest(), "html_len": len(html)})
    return rows, {"host": host, "crawl": crawl, "pages": len(rows), **info}


def main():
    os.makedirs(OUT, exist_ok=True)
    done = set()
    if os.path.exists(f"{OUT}/done.jsonl"):
        done = {(d["host"], d["crawl"]) for d in map(json.loads, open(f"{OUT}/done.jsonl"))}
    jobs = [("lavanguardia.com", c, "com,lavanguardia)/", 25) for c in LV_CRAWLS]
    jobs += [(h, c, p, 6) for c in OTHER_CRAWLS for h, p in OTHERS.items()]
    jobs = [j for j in jobs if j[:2] not in done]
    pri = set(OTHER_CRAWLS)  # shared crawls first, so a partial run is already comparable
    late = {'CC-MAIN-2024-51', 'CC-MAIN-2025-13', 'CC-MAIN-2025-38', 'CC-MAIN-2025-51', 'CC-MAIN-2026-04', 'CC-MAIN-2026-12', 'CC-MAIN-2023-50', 'CC-MAIN-2024-10', 'CC-MAIN-2017-26', 'CC-MAIN-2018-26'}
    jobs.sort(key=lambda j: (not (j[0] == 'lavanguardia.com' and j[1] in late), j[1] not in pri, j[0] != 'lavanguardia.com', j[1]))
    for rnd in range(12):  # Common Crawl throttles per crawl (503 SlowDown): cycle, retry failed crawls in later rounds
        left = []
        with open(f"{OUT}/pages.jsonl", "a") as fp, open(f"{OUT}/done.jsonl", "a") as fd:
            for j in jobs:
                try:
                    rows, info = job(*j)
                except Exception as e:
                    print("retry later", j[:2], str(e)[:90], flush=True); left.append(j); continue
                if not info.get("error") and not rows:
                    left.append(j)
                    print("no pages", info, flush=True)
                    if rnd < 11:
                        continue
                for r in rows:
                    fp.write(json.dumps(r) + "\n")
                fp.flush(); fd.write(json.dumps(info) + "\n"); fd.flush()
                print(info, flush=True)
        jobs = left
        if not jobs:
            break
        print(f"round {rnd} done, {len(jobs)} left", flush=True); time.sleep(300)
    print("COLLECT done", flush=True)


if __name__ == "__main__":
    main()
