"""LIKE v2 fetchers (all HTTP cached in .cache/bt2/http). Usage: python like_fetch.py {dz|mb|lb|dry}
dz: Deezer track search for unmatched first listens, artist search (nb_fan), album details. mb: MusicBrainz artist ids. lb: ListenBrainz top recordings + similar artists.
Outputs in .cache/like/: dz_tracks.json, dz_artists.json, dz_albums.json, mbid.json, lb_top.json, lb_sim.json"""
import sys, os, json, hashlib, collections, warnings; warnings.filterwarnings("ignore")
sys.argv_saved = sys.argv; MODE = sys.argv[1] if len(sys.argv) > 1 else "dry"; sys.argv = sys.argv[:1]
import like_model as L
from like_model import *
from catalogue import catalogue as C
import bt_common
HC = bt_common.CACHE + "http/"; REQ = collections.Counter(); _o = C.http
def http(url, raw=False, tries=4, timeout=30):
    p = HC + hashlib.md5(url.encode()).hexdigest() + ".json"
    if os.path.exists(p): return json.load(open(p))
    r = _o(url, raw, tries, timeout); REQ["live"] += 1
    if r is not None: json.dump(r, open(p, "w"))
    return r
C.http = http
def cached(u): return os.path.exists(HC + hashlib.md5(u.encode()).hexdigest() + ".json")
def jl(n, default):
    p = OUT + n; return json.load(open(p)) if os.path.exists(p) else default
def js(n, o): json.dump(o, open(OUT + n + ".tmp", "w")); os.replace(OUT + n + ".tmp", OUT + n)
NM = {int(k): v for k, v in json.load(open(bt_common.CACHE + "artist_names.json")).items()}
ttl = d.drop_duplicates(["pa", "tk"]).set_index(["pa", "tk"]).trackName
# ---- seeds for new-artist discovery (fixed rule): heavy artists (>=20 plays) in last 90 d + artists of loved first listens in last 12 months
r90 = d[d.t >= NOW - pd.Timedelta(days=90)].groupby("pa").size(); HEAVY = list(r90[r90 >= 20].index)
LOVED12 = list(X[(X.love == 1) & (X.t0 >= NOW - pd.Timedelta(days=365))].pa.unique())
SEEDS = list(dict.fromkeys(HEAVY + LOVED12))
tot = d.groupby("pa").size(); CAND_ART = list(tot[tot >= 10].index)
ALL_ART = [a for a in dict.fromkeys(SEEDS + CAND_ART + X.pa.unique().tolist()) if NM.get(a)]
def sk(t): return data.song_key(t)
def pick(res, an, tk):
    for x in res or []:
        if norm(x["artist"]["name"]) == norm(an) and sk(x["title"]) == tk: return x
    for x in res or []:  # title-short variant (strip version text)
        if norm(x["artist"]["name"]) == norm(an) and sk(x.get("title_short", "")) == tk: return x
def dz_sq(an, t): return "https://api.deezer.com/search/track?" + C.q(q=f'artist:"{an}" track:"{t}"', limit=5)
def dz_art_u(n): return "https://api.deezer.com/search/artist?" + C.q(q=n, limit=5)
if MODE in ("dz", "dry"):
    unm = X[X.has_dz == 0]; tr = jl("dz_tracks.json", {})
    todo = [(r.pa, r.tk) for r in unm.itertuples() if f"{r.pa}|{r.tk}" not in tr and NM.get(r.pa)]
    s1 = sum(not cached(dz_sq(NM[a], ttl[(a, k)])) for a, k in todo)
    arts = [a for a in X.pa.unique() if NM.get(a)]; s2 = sum(not cached(dz_art_u(NM[a])) for a in arts)
    print("| source | requests | est min |\n|---|---|---|")
    print(f"| Deezer track search (unmatched first listens) | {s1} | {s1/4/60:.1f} |\n| Deezer artist search (nb_fan, first-listen artists) | {s2} | {s2/4/60:.1f} |")
    if MODE == "dry":
        print("| Deezer album details (first-listen albums, ~1388 + newly matched ~700) | ~2100 | ~9 |\n| Deezer new-artist (search+top+albums) | ~900 | ~4 |")
        print(f"| MusicBrainz artist ids ({len(ALL_ART)} artists, 1.1 s) | {len(ALL_ART)} | {len(ALL_ART)*1.1/60:.1f} |\n| ListenBrainz top recordings + {len(SEEDS)} similar-artist lookups (0.5 s) | {len(ALL_ART)+len(SEEDS)} | {(len(ALL_ART)+len(SEEDS))*.5/60:.1f} |")
        sys.exit()
    for i, (a, k) in enumerate(todo):
        res = (http(dz_sq(NM[a], ttl[(a, k)])) or {}).get("data", []); x = pick(res, NM[a], k)
        tr[f"{a}|{k}"] = x and dict(id=x["id"], title=x["title"], rank=x["rank"], dur=x["duration"], expl=x.get("explicit_lyrics"), alb=x["album"]["id"], albt=x["album"]["title"], link=x["link"], dza=x["artist"]["id"])
        if i % 100 == 0: js("dz_tracks.json", tr); print("tracks", i, len(todo), dict(REQ), flush=True)
    js("dz_tracks.json", tr)
    da = jl("dz_artists.json", {})
    for a in arts:
        if str(a) in da: continue
        res = (http(dz_art_u(NM[a])) or {}).get("data", []); x = next((y for y in res if norm(y["name"]) == norm(NM[a])), None)
        da[str(a)] = x and dict(id=x["id"], fan=x.get("nb_fan"), name=x["name"])
    js("dz_artists.json", da); print("artists done", dict(REQ), flush=True)
    # album details for first-listen albums
    alb = jl("dz_albums.json", {})
    new_ids = [v["alb"] for v in tr.values() if v]
    old_ids = [int(i) for i in P[[(k2 in {(k, a) for a, k in zip(X[X.has_dz == 1].pa, X[X.has_dz == 1].tk)}) for k2 in P.index]].alb.dropna().astype(int)]
    ids = list(dict.fromkeys(new_ids + old_ids))   # newly matched albums first (needed for release dates), then old albums (position/explicit)
    ids = [i for i in ids if str(i) not in alb]; print("albums todo", len(ids), flush=True)
    for j, i in enumerate(ids):
        x = http(f"https://api.deezer.com/album/{i}")
        if x: alb[str(i)] = dict(rd=x.get("release_date"), rt=x.get("record_type"), n=x.get("nb_tracks"), tr=[(t["id"], t.get("explicit_lyrics"), t.get("rank")) for t in (x.get("tracks") or {}).get("data", [])])
        if j % 200 == 0: js("dz_albums.json", alb); print("albums", j, len(ids), dict(REQ), flush=True)
    js("dz_albums.json", alb); print("DZ DONE", dict(REQ))
if MODE == "mb":   # MusicBrainz is shared-IP rate-limited ("busy"): seeds only, failures are not recorded
    import time
    mb = {}
    for rnd in range(6):
        for j, a in enumerate(SEEDS):
            if str(a) in mb or not NM.get(a): continue
            res = http("https://musicbrainz.org/ws/2/artist?" + C.q(query=f'artist:"{NM[a]}"', limit=5, fmt="json"), tries=2)
            if res is None: continue
            x = next((y for y in res.get("artists", []) if norm(y["name"]) == norm(NM[a]) and y.get("score", 0) >= 90), None)
            mb[str(a)] = x and x["id"]; js("mbid.json", mb)
        print("mb round", rnd, len(mb), len(SEEDS), dict(REQ), flush=True)
        if len([a for a in SEEDS if str(a) in mb or not NM.get(a)]) == len(SEEDS): break
        time.sleep(30)
    print("MB DONE")
if MODE == "lb":
    import time
    top = jl("lb_top.json", {}); sim = jl("lb_sim.json", {})
    def do_top(a, m):
        if str(a) not in top:
            r = http(f"https://api.listenbrainz.org/1/popularity/top-recordings-for-artist/{m}", tries=1); top[str(a)] = [(x["recording_name"], x["total_listen_count"]) for x in (r or [])]
    for rnd in range(40):
        mbd = jl("mbid.json", {}); left = 0
        for a in SEEDS:
            m = mbd.get(str(a))
            if str(a) not in mbd and NM.get(a): left += 1; continue
            if not m: continue
            do_top(a, m)
            if str(a) not in sim:
                r = C.lb_similar_artists(m); sim[str(a)] = [(x.get("name"), x.get("artist_mbid"), x.get("score")) for x in (r or [])]
        js("lb_top.json", top); js("lb_sim.json", sim); print("lb seeds round", rnd, "left", left, dict(REQ), flush=True)
        if left == 0: break
        time.sleep(30)
    # phase 2: other artists whose name matches an artist in the similar lists
    nmb = {norm(n): m for v in sim.values() for n, m, _ in v if n and m}
    for i, a in enumerate(ALL_ART):
        m = nmb.get(norm(NM.get(a)))
        if m and str(a) not in top: do_top(a, m)
        if i % 100 == 0: js("lb_top.json", top); print("lb p2", i, len(ALL_ART), dict(REQ), flush=True)
    js("lb_top.json", top); print("LB DONE")
