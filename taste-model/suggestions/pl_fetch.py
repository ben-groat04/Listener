"""PLAYLIST-COOC fetch. Stage 1: Deezer playlist search for every loved-song artist, held-out artist, and 'artist title' of every loved / held-out song.
Stage 2: tracks of playlists with 2..300 tracks, prioritised by number of distinct queries that hit them, capped at CAP.
Caches in .cache/dzpl/http (one json per URL). Quota errors (HTTP 429 or error code 4) -> back off. Usage: python pl_fetch.py [--dry|--s1|--s2]"""
import sys, os, json, hashlib, time, urllib.request, urllib.parse, collections
import pandas as pd
ROOT = "/home/user/Listener/taste-model/"; HC = ROOT + ".cache/dzpl/http/"; os.makedirs(HC, exist_ok=True)
UA = "research-client/0.1"; CAP = int(os.environ.get("CAP", 6000)); MIN_GAP = 0.3; _last = [0.0]; REQ = collections.Counter()
def path(u): return HC + hashlib.md5(u.encode()).hexdigest() + ".json"
def http(u, tries=8):
    p = path(u)
    if os.path.exists(p): return json.load(open(p))
    for k in range(tries):
        w = MIN_GAP - (time.time() - _last[0]); time.sleep(max(0, w)); _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=30) as r: j = json.loads(r.read())
            REQ["live"] += 1
            if isinstance(j, dict) and j.get("error"):
                code = j["error"].get("code")
                if code in (4, 100): REQ["quota"] += 1; time.sleep(8 * (k + 1)); continue
                if code in (800, 501): json.dump(j, open(p, "w")); return j   # no data
                REQ["err"] += 1; time.sleep(3); continue
            json.dump(j, open(p, "w")); return j
        except urllib.error.HTTPError as e:
            if e.code == 404: json.dump({}, open(p, "w")); return {}
            REQ["http%d" % e.code] += 1; time.sleep(10 * (k + 1))
        except Exception: REQ["exc"] += 1; time.sleep(3 * (k + 1))
    return None
def surl(q): return "https://api.deezer.com/search/playlist?" + urllib.parse.urlencode(dict(q=q, limit=100))
def turl(i): return f"https://api.deezer.com/playlist/{i}/tracks?limit=300"
def queries():
    F = pd.read_pickle(ROOT + ".cache/song/firsts.pkl"); H = pd.read_pickle(ROOT + ".cache/song/heldout.pkl")
    L = F[F.love == 1]; qs = []
    qs += [f"{a} {t}" for a, t in zip(L.artist, L.title)] + [f"{a} {t}" for a, t in zip(H.artist, H.title)]
    qs += sorted(set(L.artist) | set(H.artist))
    return list(dict.fromkeys(q.strip() for q in qs if q.strip()))
def hit_table():
    hits = collections.defaultdict(set); meta = {}
    for q in queries():
        j = json.load(open(path(surl(q)))) if os.path.exists(path(surl(q))) else None
        for p in (j or {}).get("data", []):
            hits[p["id"]].add(q); meta[p["id"]] = (p["nb_tracks"], p["title"])
    return hits, meta
def chosen(hits, meta):
    ok = [i for i in hits if 2 <= meta[i][0] <= 300]
    ok.sort(key=lambda i: (-len(hits[i]), meta[i][0] < 10, meta[i][0])); return ok[:CAP], len(ok)
if __name__ == "__main__":
    qs = queries(); unc = sum(not os.path.exists(path(surl(q))) for q in qs)
    print(f"stage1 queries {len(qs)}, uncached {unc}, est min {unc*MIN_GAP/60:.1f}")
    if "--dry" in sys.argv: sys.exit()
    if "--s1" in sys.argv or len(sys.argv) == 1:
        for i, q in enumerate(qs):
            http(surl(q))
            if i % 200 == 0: print(i, dict(REQ), flush=True)
        print("S1 DONE", dict(REQ), flush=True)
    if "--s2" in sys.argv or len(sys.argv) == 1:
        hits, meta = hit_table(); sel, nok = chosen(hits, meta)
        unc = sum(not os.path.exists(path(turl(i))) for i in sel)
        print(f"playlists found {len(hits)}, with 2..300 tracks {nok}, selected {len(sel)}, uncached {unc}, est min {unc*MIN_GAP/60:.1f}", flush=True)
        for n, i in enumerate(sel):
            http(turl(i))
            if n % 250 == 0: print(n, dict(REQ), flush=True)
        print("S2 DONE", dict(REQ), flush=True)
