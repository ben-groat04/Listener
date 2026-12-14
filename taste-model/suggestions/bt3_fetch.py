"""BACKTEST-2 round 2 fetch: artists with >=20 plays before 2026-11-20 -> Deezer id, top-100, album list (release dates),
and album tracks for albums released in the 8 weeks before each cutoff. All HTTP cached in .cache/bt2/http (shared with bt_fetch)."""
import sys, os, json, hashlib, collections
from bt_common import *
from catalogue import catalogue as C
HC = CACHE + "http/"; REQ = collections.Counter(); _o = C.http
def http(url, raw=False, tries=4, timeout=30):
    p = HC + hashlib.md5(url.encode()).hexdigest() + ".json"
    if os.path.exists(p): return json.load(open(p))
    r = _o(url, raw, tries, timeout); REQ["live"] += 1
    if r is not None: json.dump(r, open(p, "w"))
    return r
C.http = http
CUTS = ["2026-02-01", "2026-05-01", "2026-08-01", "2026-11-20"]
def get(url): return http(url) or {}
if __name__ == "__main__":
    d = streams(); pre = d[d.t < CUT]; tot = pre.groupby("pa").size(); seeds = list(tot[tot >= 20].index)
    nm = artist_names(seeds); out = {}
    dry = "--dry" in sys.argv
    def hascache(u): return os.path.exists(HC + hashlib.md5(u.encode()).hexdigest() + ".json")
    su = lambda n: "https://api.deezer.com/search/artist?" + C.q(q=n, limit=5)
    print("artists", len(seeds), "search uncached", sum(not hascache(su(nm[s])) for s in seeds if nm[s]))
    if dry: sys.exit()
    for s in seeds:
        n = nm[s]
        if not n: continue
        a = next((x for x in get(su(n)).get("data", []) if norm(x["name"]) == norm(n)), None)
        if not a: continue
        top = get(f"https://api.deezer.com/artist/{a['id']}/top?limit=100").get("data", [])
        alb = get(f"https://api.deezer.com/artist/{a['id']}/albums?limit=300").get("data", [])
        out[int(s)] = dict(name=n, dz=a["id"], top=top, albums=[dict(id=x["id"], title=x["title"], rd=x.get("release_date"), rt=x.get("record_type")) for x in alb])
        print(len(out), n, len(top), len(alb), dict(REQ), flush=True)
    json.dump(out, open(CACHE + "artists3.json", "w"))
    newr = {}
    for c in CUTS:
        c0 = pd.Timestamp(c); lo = (c0 - pd.Timedelta(weeks=8)).strftime("%Y-%m-%d")
        for s, v in out.items():
            for al in v["albums"]:
                if al["rd"] and lo <= al["rd"] <= c0.strftime("%Y-%m-%d"): newr[al["id"]] = s
    print("new-release albums", len(newr), flush=True)
    tr = {}
    for aid, s in newr.items(): tr[aid] = get(f"https://api.deezer.com/album/{aid}/tracks?limit=200").get("data", [])
    json.dump(tr, open(CACHE + "newrel_tracks.json", "w")); print("DONE", dict(REQ))
