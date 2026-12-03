"""Look up Common Crawl captures through the static index files on data.commoncrawl.org (no CDX API server needed).

cluster.idx is sorted by SURT key; each line points to one gzip block (3,000 captures) of a cdx-*.gz shard. We binary-search
cluster.idx with HTTP range reads, then read the blocks covering the wanted host prefix.
"""
import gzip, json, random, time
import requests

DATA = "https://data.commoncrawl.org/"
UA = {"User-Agent": "research-provenance-check/0.1"}
S = requests.Session()


LAST = [0.0]


def pace(gap=1.2):
    time.sleep(max(0, LAST[0] + gap - time.time()))
    LAST[0] = time.time()


def rget(path, a=None, b=None, tries=4):
    h = dict(UA)
    if a is not None:
        h["Range"] = f"bytes={a}-{b}"
    for i in range(tries):
        pace()
        try:
            r = S.get(DATA + path, headers=h, timeout=90)
            if r.status_code in (200, 206):
                return r.content
            if r.status_code in (403, 404):
                raise FileNotFoundError(path)
        except requests.RequestException:
            pass
        time.sleep(min(60, 1.5 * 2 ** i) * (0.7 + 0.6 * random.random()))
    raise IOError(f"gave up: {path}")


def size(path):
    for i in range(9):
        pace()
        try:
            r = S.head(DATA + path, headers=UA, timeout=60)
            if r.status_code == 200:
                return int(r.headers["Content-Length"])
            if r.status_code in (403, 404):
                raise FileNotFoundError(path)
        except requests.RequestException:
            pass
        time.sleep(min(60, 2 * 2 ** i))
    raise IOError(path)


def blocks(crawl, prefix):
    """[(cdx shard, offset, length)] of every block that may hold keys starting with `prefix`."""
    path = f"cc-index/collections/{crawl}/indexes/cluster.idx"
    n = size(path)
    lo, hi, step = 0, n, 8192

    def first_key(pos):  # first complete line at or after pos
        d = rget(path, pos, min(n, pos + step) - 1)
        lines = d.split(b"\n")
        line = lines[0] if pos == 0 else lines[1]
        return line.split(b"\t")[0].split(b" ")[0].decode("utf8", "replace")
    while hi - lo > step:
        mid = (lo + hi) // 2
        if first_key(mid) < prefix:
            lo = mid
        else:
            hi = mid
    start = max(0, lo - step)
    out, prev, buf, pos = [], None, b"", start
    skip = start > 0
    while pos < n:
        buf += rget(path, pos, min(n, pos + 65536) - 1)
        pos += 65536
        lines = buf.split(b"\n")
        buf = lines.pop()
        if skip:
            lines, skip = lines[1:], False
        for l in lines:
            f = l.decode("utf8", "replace").split("\t")
            key, ent = f[0].split(" ")[0], (f[1], int(f[2]), int(f[3]))
            if key >= prefix and not key.startswith(prefix):
                if prev:
                    out.append(prev)
                return out
            if key.startswith(prefix):
                if prev:
                    out.append(prev)
                    prev = None
                out.append(ent)
            else:
                prev = ent
    return out


def read_block(crawl, ent):
    shard, off, ln = ent
    raw = rget(f"cc-index/collections/{crawl}/indexes/{shard}", off, off + ln - 1)
    for line in gzip.decompress(raw).decode("utf8", "replace").splitlines():
        key, ts, js = line.split(" ", 2)
        try:
            d = json.loads(js)
        except ValueError:
            continue
        d["surt"], d["timestamp"] = key, ts
        yield d
