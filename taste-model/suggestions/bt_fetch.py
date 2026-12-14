"""Backtest candidate pools (seeds from pre-cutoff streams only). Variants are add-ons to the SUGGESTIONS-1 baseline pool.
Every HTTP call is cached to .cache/bt2/http/*.json and counted in .cache/bt2/reqs.json (live requests per variant)."""
import sys, os, json, hashlib, collections, time
from bt_common import *
from catalogue import catalogue as C
HC = CACHE + "http/"; os.makedirs(HC, exist_ok=True)
VAR = [None]; REQ = collections.Counter()
_orig = C.http
def http(url, raw=False, tries=4, timeout=30):
    p = HC + hashlib.md5(url.encode()).hexdigest() + ".json"
    if os.path.exists(p): return json.load(open(p))
    r = _orig(url, raw, tries, timeout); REQ[VAR[0]] += 1
    if r is not None: json.dump(r, open(p, "w"))
    return r
C.http = http
def find_artist(name):
    res = (C.http("https://api.deezer.com/search/artist?" + C.q(q=name, limit=5)) or {}).get("data", [])
    for a in res:
        if norm(a["name"]) == norm(name): return a
d = streams(); pre = d[d.t < CUT]
tot = pre.groupby("pa").size()
last365 = pre[pre.t >= CUT - pd.Timedelta(days=365)].groupby("pa").size()
top50 = list(last365.sort_values(ascending=False).head(50).index)
names = artist_names(set(tot.index[tot >= 1]))  # all pre-cutoff artists
def seeds_a():
    tr = pre.groupby(["tk", "pa"]).size().sort_values(ascending=False).head(60)
    return [a for a in dict.fromkeys(a for _, a in tr.index) if a not in top50]
def seeds_b():
    r8 = pre[pre.t >= CUT - pd.Timedelta(weeks=8)].groupby("pa").size()
    prior = pre[(pre.t < CUT - pd.Timedelta(weeks=8)) & (pre.t >= CUT - pd.Timedelta(weeks=60))].groupby("pa").size()
    df = pd.DataFrame(dict(r=r8)).join(prior.rename("p")).fillna(0); df["ratio"] = (df.r / 8) / ((df.p + 1) / 52)
    df = df[(df.r >= 8) & (df.ratio >= 2) & ~df.index.isin(top50)]
    return list(df.sort_values("r", ascending=False).head(40).index)
def seeds_c():
    lastyr2 = pre[pre.t >= CUT - pd.Timedelta(days=730)].groupby("pa").size()
    df = pd.DataFrame(dict(n=tot)).join(lastyr2.rename("n2")).fillna(0)
    df = df[(df.n >= 1) & (df.n <= 10) & (df.n2 >= 1) & ~df.index.isin(top50)]
    return list(df.sort_values(["n", "n2"], ascending=False).head(200).index)
rows = []
def add(t, var, src, w=0):
    if t.get("preview") or True:
        rows.append(dict(var=var, dz_id=t["id"], title=t["title"], artist=t["artist"]["name"], artist_id=t["artist"]["id"], link=t.get("link"), preview=t.get("preview"), rank=t.get("rank"), src=src, w=w))
def deezer_walk(var, seeds, ntop_seed=15, nrel=100, ntop_rel=8):
    VAR[0] = var; dz = {}
    for s in seeds:
        n = names.get(s)
        if not n: continue
        a = find_artist(n)
        if a: dz[s] = a
    for s, a in dz.items():
        for t in C.dz_artist_top(a["id"], ntop_seed): add(t, var, "seed-top")
    sc = collections.defaultdict(float); nm = {}; w = {s: float(tot.get(s, 1)) for s in dz}; W = sum(w.values())
    for s, a in dz.items():
        for r in C.dz_artist_related(a["id"]): sc[r["id"]] += w[s] / W; nm[r["id"]] = r["name"]
    for a in dz.values(): sc.pop(a["id"], None)
    for i, s in sorted(sc.items(), key=lambda x: -x[1])[:nrel]:
        for t in C.dz_artist_top(i, ntop_rel): add(t, var, "related", s)
    print(var, "seeds", len(seeds), "found on deezer", len(dz), "reqs", REQ[var], flush=True)
def variant_c():
    var = "c_barely_deep"; VAR[0] = var; n = 0
    for s in seeds_c():
        nm = names.get(s)
        a = find_artist(nm) if nm else None
        if a:
            n += 1
            for t in C.dz_artist_top(a["id"], 30): add(t, var, "deep-top", 0)
    print(var, "found", n, "reqs", REQ[var], flush=True)
def variant_d():
    var = "d_listenbrainz"; VAR[0] = var; sc = collections.defaultdict(float); lbn = {}
    w = {s: float(last365.get(s, 1)) for s in top50}; W = sum(w.values()); n = 0
    for s in top50:
        nm = names.get(s)
        if not nm: continue
        r = C.http("https://musicbrainz.org/ws/2/artist/?" + C.q(query='artist:"%s"' % nm.replace('"', ''), fmt="json", limit=3))
        hit = next((a for a in (r or {}).get("artists", []) if norm(a["name"]) == norm(nm) and a["score"] >= 90), None)
        if not hit: continue
        sim = C.lb_similar_artists(hit["id"]) or []
        if sim: n += 1
        mx = max([x["score"] for x in sim] or [1])
        for x in sim: sc[norm(x["name"])] += w[s] / W * x["score"] / mx; lbn[norm(x["name"])] = x["name"]
    for s in top50: sc.pop(norm(names.get(s, "")), None)
    json.dump({lbn[k]: v for k, v in sc.items()}, open(CACHE + "lb_sim.json", "w"))
    print(var, "seeds with LB data", n, "similar artists", len(sc), flush=True)
    cnt = 0
    for k, v in sorted(sc.items(), key=lambda x: -x[1])[:260]:
        a = find_artist(lbn[k])
        if a:
            cnt += 1
            for t in C.dz_artist_top(a["id"], 8): add(t, var, "lb-similar", v)
    print(var, "LB artists on deezer", cnt, "reqs", REQ[var], flush=True)
def variant_e():
    var = "e_deep_known"; VAR[0] = var; n = 0
    l2 = pre[pre.t >= CUT - pd.Timedelta(days=730)].groupby("pa").size().sort_values(ascending=False).head(150)
    for s in l2.index:
        nm = names.get(s); a = find_artist(nm) if nm else None
        if a:
            n += 1
            for t in C.dz_artist_top(a["id"], 50): add(t, var, "deep-top", 0)
    print(var, "found", n, "reqs", REQ[var], flush=True)
which = sys.argv[1:]
if "e" in which: variant_e()
if "a" in which: deezer_walk("a_track_artists", seeds_a())
if "b" in which: deezer_walk("b_rising", seeds_b())
if "c" in which: variant_c()
if "d" in which: variant_d()
pd.DataFrame(rows).to_csv(CACHE + "pool_" + "_".join(which) + ".csv", index=False)
json.dump(REQ, open(CACHE + "reqs_" + "_".join(which) + ".json", "w")); print("DONE", dict(REQ), flush=True)
