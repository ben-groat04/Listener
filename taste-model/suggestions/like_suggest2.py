"""SUGGESTIONS-4: final model (refit on all matured first listens, features per v2_results.json) scores known-artist candidates + new-artist candidates.
Usage: python like_suggest2.py fetch   (new-artist Deezer/LB fetch; run after like_fetch dz is finished)   |   python like_suggest2.py score"""
import sys, hashlib, collections
MODE = sys.argv[1]; sys.argv = sys.argv[:1]
import like_v2 as V
from like_v2 import *
from catalogue import catalogue as C
import bt_common
HC = bt_common.CACHE + "http/"; _o = C.http
def http(url, raw=False, tries=4, timeout=30):
    p = HC + hashlib.md5(url.encode()).hexdigest() + ".json"
    if os.path.exists(p): return json.load(open(p))
    r = _o(url, raw, tries, timeout)
    if r is not None: json.dump(r, open(p, "w"))
    return r
C.http = http
def js(n, o): json.dump(o, open(OUT + n + ".tmp", "w")); os.replace(OUT + n + ".tmp", OUT + n)
NNEW = 60
played_names = {norm(v) for v in NM.values() if v} | set(d.an.unique())
def sim_pool():
    sim = jl("lb_sim.json"); agg = collections.defaultdict(lambda: [0.0, 0, None, None])
    for seed, lst in sim.items():
        for n, m, s in lst:
            if not n or norm(n) in played_names: continue
            r = agg[norm(n)]; r[0] += s or 0; r[1] += 1; r[2] = n; r[3] = m
    df = pd.DataFrame([(k, *v) for k, v in agg.items()], columns=["nn", "simsum", "nseeds", "name", "mbid"]).sort_values("simsum", ascending=False)
    return df
if MODE == "fetch":
    pool = sim_pool(); print("similar artists not ever played:", len(pool)); out = jl("new_artists.json", {}); got = 0
    for r in pool.itertuples():
        if got >= NNEW: break
        if r.nn in out: got += bool(out[r.nn]); continue
        res = (http("https://api.deezer.com/search/artist?" + C.q(q=r.name, limit=5)) or {}).get("data", [])
        x = next((y for y in res if norm(y["name"]) == r.nn), None)
        if not x: out[r.nn] = None; continue
        top = (http(f"https://api.deezer.com/artist/{x['id']}/top?limit=100") or {}).get("data", [])
        out[r.nn] = dict(name=x["name"], dz=x["id"], fan=x.get("nb_fan"), simsum=r.simsum, nseeds=r.nseeds, mbid=r.mbid, top=[dict(id=t["id"], title=t["title"], rank=t["rank"], dur=t["duration"], alb=t["album"]["id"], albt=t["album"]["title"], link=t["link"]) for t in top])
        got += 1; js("new_artists.json", out)
    js("new_artists.json", out)
    # top-10 tracks' albums + LB top recordings
    alb = jl("dz_albums.json"); lbt = jl("lb_top.json"); n = 0
    for k, v in out.items():
        if not v: continue
        for t in sorted(v["top"], key=lambda t: -t["rank"])[:10]:
            if str(t["alb"]) not in alb:
                x = http(f"https://api.deezer.com/album/{t['alb']}")
                if x: alb[str(t["alb"])] = dict(rd=x.get("release_date"), rt=x.get("record_type"), n=x.get("nb_tracks"), tr=[(q["id"], q.get("explicit_lyrics"), q.get("rank")) for q in (x.get("tracks") or {}).get("data", [])])
        if v["mbid"] and ("new|" + k) not in lbt:
            r = http(f"https://api.listenbrainz.org/1/popularity/top-recordings-for-artist/{v['mbid']}", tries=1); lbt["new|" + k] = [(x["recording_name"], x["total_listen_count"]) for x in (r or [])]
        n += 1; js("dz_albums.json", alb); js("lb_top.json", lbt)
    print("fetched new artists", n)
if MODE == "score":
    R = json.load(open(OUT + "v2_results.json")); FF = R["final_feats"]; rebuilt = R["final_is_rebuilt"]
    if R["steps"][0]["kept"]: V.extend_P()
    Xf = pd.read_pickle(OUT + "firsts_v2.pkl") if rebuilt else L.X
    D = Xf[Xf.love_ok]
    tot = d.groupby("pa").size(); seeds = set(tot[tot >= 10].index)
    played_nm = set(d.key); played_id = set(zip(d.tk, d.pa))
    Cn = pd.DataFrame([dict(k2=k, **v) for k, v in L.PD.items()]); Cn["tkey"] = Cn.k2.map(lambda k: k[0]); Cn["rdt"] = pd.to_datetime(Cn.rd, errors="coerce")
    Cn = Cn[Cn.seed.isin(seeds) & ~(Cn.rdt > NOW) & (Cn.src != "search")]   # catalogue lists only (search-matched rows are tracks already played)
    Cn = Cn[[(k not in played_nm) and ((t, s) not in played_id) for k, t, s in zip(Cn.key, Cn.tkey, Cn.seed)]]
    n0 = len(Cn); Cn = Cn[(Cn.seasonal + Cn.live + Cn.remix + Cn.remast + Cn.cover + Cn.comp) == 0].copy(); print("known pool", n0, "->", len(Cn))
    rows = []
    for r in Cn.itertuples():
        f = feats(r.seed, r.tkey, NOW, r.tkey, f"{r.title} {r.albt}"); f.update(extra(r.seed, r.tkey, L.PD.get(r.k2))); f.update(seed=r.seed, new_artist=0, tkey=r.tkey, title=r.title, artist=r.artist, albt=r.albt, rd=r.rd, link=r.link); rows.append(f)
    Z = pd.DataFrame(rows)
    # new-artist candidates (artist id = negative pseudo id; never played)
    na = jl("new_artists.json"); alb = jl("dz_albums.json"); lbt = jl("lb_top.json"); NR = []; aid = -10000
    nan_list = [(k, v) for k, v in na.items() if v]
    for k, v in nan_list:
        aid -= 1; ART[str(aid)] = dict(fan=v["fan"]); LBT[str(aid)] = lbt.get("new|" + k) or []
        top = sorted(v["top"], key=lambda t: -t["rank"]); lrs = [np.log10(max(t["rank"], 1)) for t in top]
        L.P_lrmax[aid] = max(lrs) if lrs else np.nan; L.P_n[aid] = len(top)
        for i, t in enumerate(top):
            al = alb.get(str(t["alb"])) or {}; tx = t["title"] + " " + t["albt"]; tk = sk(t["title"])
            rec = dict(seed=aid, dz=t["id"], title=t["title"], artist=v["name"], rank=t["rank"], dur=t["dur"], rd=al.get("rd"), alb=t["alb"], albt=t["albt"], rt=al.get("rt"), link=t["link"], **flags(tx, t["albt"]),
                       lr=lrs[i], prank=i + 1, albn=sum(1 for q in top if q["alb"] == t["alb"]), rdt=pd.to_datetime(al.get("rd"), errors="coerce"))
            L.PD[(tk, aid)] = rec; L.alb_mates.setdefault(t["alb"], []).append((tk, aid))
            if i < 10 and sum(rec[c] for c in ("seasonal", "live", "remix", "remast", "cover", "comp")) == 0 and not (pd.notna(rec["rdt"]) and rec["rdt"] > NOW) and norm(t["title"]) not in {norm(x) for x in ()}:
                f = feats(aid, tk, NOW, tk, tx); f.update(extra(aid, tk, rec)); f.update(seed=aid, new_artist=1, tkey=tk, title=t["title"], artist=v["name"], albt=t["albt"], rd=al.get("rd"), link=t["link"], simsum=v["simsum"], nseeds=v["nseeds"]); NR.append(f)
    ZN = pd.DataFrame(NR); print("new artists", len(nan_list), "new-artist tracks", len(ZN))
    # new-artist tracks: drop those whose (artist, title) was ever played under another artist id
    ZN = ZN[[(norm(a), k) not in played_nm and (k, norm(a)) not in played_nm for a, k in zip(ZN.artist, ZN.tkey)]] if len(ZN) else ZN
    Z = pd.concat([Z, ZN], ignore_index=True); Z["a365"] = Z.a365.astype(int)
    tr = D
    need_alb = any(c in FF for c in ("albtype", "albn_true", "pos_rel", "explicit"))
    if need_alb:   # album-level features exist only for fetched albums: shortlist by a model without them, fetch those albums, rescore
        base = [c for c in FF if c not in ("albtype", "albn_true", "pos_rel", "explicit")]; Z["s1"], _ = fit_pred(tr, Z, "love", base)
        sl = Z.nlargest(1200, "s1"); ids = [int(L.PD[(k, s)]["alb"]) for k, s in zip(sl.tkey, sl.seed) if (k, s) in L.PD and pd.notna(L.PD[(k, s)]["alb"]) and str(int(L.PD[(k, s)]["alb"])) not in alb]
        ids = list(dict.fromkeys(ids)); print("albums to fetch for shortlist", len(ids))
        for i in ids:
            x = http(f"https://api.deezer.com/album/{i}")
            if x: alb[str(i)] = dict(rd=x.get("release_date"), rt=x.get("record_type"), n=x.get("nb_tracks"), tr=[(q["id"], q.get("explicit_lyrics"), q.get("rank")) for q in (x.get("tracks") or {}).get("data", [])])
        V.ALB.update(alb)
        Z = Z.loc[sl.index].copy(); ex = pd.DataFrame([extra(s, k, L.PD.get((k, s))) for k, s in zip(Z.tkey, Z.seed)], index=Z.index)
        for c in ex.columns: Z[c] = ex[c]
    Z["score"], m = fit_pred(tr, Z, "love", FF)
    # ties
    Z["sr"] = Z.score.round(4); vc = Z.sr.value_counts(); top100 = Z.nlargest(100, "score"); print("distinct scores (4dp) in pool", Z.sr.nunique(), "of", len(Z), "; largest tie block", vc.max(), "; distinct among top 100:", top100.sr.nunique())
    Z["tb"] = Z.lb_frac.fillna(-1) if "lb_frac" in FF else -Z.prank
    Z = Z.sort_values(["sr", "tb"], ascending=False)
    cnt = {}; sel = []
    for i, r in Z.iterrows():
        if cnt.get(r.seed, 0) < 2: sel.append(i); cnt[r.seed] = cnt.get(r.seed, 0) + 1
        if len(sel) == 30: break
    S = Z.loc[sel].copy(); S["year"] = S.rd.astype(str).str[:4]
    R2 = dict(known_pool=int(n0), pool_total=int(len(Z)), distinct_scores=int(Z.sr.nunique()), largest_tie=int(vc.max()), top30_distinct=int(S.sr.nunique()), top100_distinct=int(top100.sr.nunique()), new_in_list=int(S.new_artist.sum()), n_new_artists=len(nan_list), new_tracks=len(ZN), ties_in_top30_broken_by_fanplay=int(S.sr.duplicated(keep=False).sum()))
    print(R2); json.dump(R2, open(OUT + "suggest2_stats.json", "w"))
    S.to_pickle(OUT + "suggestions4.pkl"); Z.to_pickle(OUT + "cand4_all.pkl")
    fa = R["final_auc"]; S = S.reset_index(drop=True); share = S.new_artist.mean()
    S.assign(rank=range(1, 31), artist_plays_365d=S.a365, album=S.albt, deezer=S.link)[["rank", "title", "artist", "album", "year", "artist_plays_365d", "new_artist", "score", "deezer"]].to_csv("SUGGESTIONS-4.csv", index=False)
    H = [f"Held-out AUC of the final model: {fa[0]:.2f} (80% interval {fa[1]:.2f}-{fa[2]:.2f}; first listens from 2026-06-01, 0.5 is a coin flip). Score = predicted chance the song is loved (>= 6 plays on >= 3 days within 90 days).",
         f"{int(S.new_artist.sum())} of 30 songs ({share:.0%}) are by artists never played before; selection = top 30 by score, no quotas, at most 2 songs per artist (the only diversity rule); no ties among the top 30 (ties would be broken by fan-play rank).",
         "The owner's verdicts on this list are the real test; the held-out number is a modest, noisy guide.", ""]
    T = ["| # | Title | Artist | Album (year) | Artist plays 365d | Score | Deezer |", "|---|---|---|---|---|---|---|"]
    for n, r in S.iterrows(): T.append(f"| {n+1} | {r.title} | {r.artist} | {r.albt} ({r.year}) | {'0 (new artist)' if r.new_artist else (str(r.a365) if r.a365 else '0 (played earlier)')} | {r.score:.3f} | [link]({r.link}) |")
    open("SUGGESTIONS-4.md", "w").write("\n".join(H + T) + "\n")
    for n, r in S.iterrows(): print(f"{n+1}. {r.title} – {r.artist} ({'new' if r.new_artist else str(r.a365) + ' plays'})")
