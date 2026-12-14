"""Recall per source + cheap rankers per cutoff. Seeds/features from pre-cutoff streams only."""
import json, sys
from bt_common import *
CUTS = ["2026-02-01", "2026-05-01", "2026-08-01", "2026-11-20"]
d = streams(); END = d.t.max()
A = {int(k): v for k, v in json.load(open(CACHE + "artists3.json")).items()}
NR = {int(k): v for k, v in json.load(open(CACHE + "newrel_tracks.json")).items()}
nm = artist_names(d.pa.unique()); d["an"] = d.pa.map(lambda a: norm(nm.get(a))); d["key"] = list(zip(d.tk, d.an))
rows = []
for s, v in A.items():
    ad = {al["id"]: al for al in v["albums"]}
    for t in v["top"]:
        al = ad.get(t["album"]["id"]); rows.append(dict(seed=s, dz=t["id"], title=t["title"], artist=v["name"], rank=t["rank"], rd=al["rd"] if al else None, src="top", link=t["link"], alb=t["album"]["id"]))
    for al in v["albums"]:
        for t in NR.get(al["id"], []):
            rows.append(dict(seed=s, dz=t["id"], title=t["title"], artist=v["name"], rank=t["rank"], rd=al["rd"], src="newrel", link=t["link"], alb=al["id"]))
P = pd.DataFrame(rows); P["key"] = list(zip(P.title.map(data.song_key), P.artist.map(norm)))
# newrel flag only matters per cutoff (rd window); top rows also carry rd
res = []; rk = []; per_t = []
def metrics(name, c, ranks, n, tot):
    r = np.array(sorted(ranks)); res_ = dict(cut=c, ranker=name, pool=n, targets=tot, found=len(r), med_pct=round(float(np.median(r) / n * 100), 1) if len(r) else None)
    for k in (30, 100, 300): res_[f"top{k}"] = int((r <= k).sum())
    rk.append(res_)
for c in CUTS:
    c0 = pd.Timestamp(c); end = min(c0 + pd.Timedelta(weeks=6), END); iso = c0.strftime("%Y-%m-%d"); lo = (c0 - pd.Timedelta(weeks=8)).strftime("%Y-%m-%d")
    pre = d[d.t < c0]; post = d[(d.t >= c0) & (d.t < end)]
    played = set(pre.key)
    pc = post.groupby("key").agg(plays=("t", "size"), title=("trackName", "first"), pa=("pa", "first")).reset_index()
    T = pc[(pc.plays >= 5) & ~pc.key.isin(played)].copy()
    tot = pre.groupby("pa").size(); a90 = pre[pre.t >= c0 - pd.Timedelta(days=90)].groupby("pa").size(); a365 = pre[pre.t >= c0 - pd.Timedelta(days=365)].groupby("pa").size()
    T["pre_plays"] = T.pa.map(tot).fillna(0).astype(int)
    p = P[(P.seed.map(tot).fillna(0) >= 20)].copy()
    p = p[~p.key.isin(played)]
    p["future"] = p.rd.notna() & (p.rd > iso)
    p["is_new"] = p.rd.notna() & (p.rd >= lo) & (p.rd <= iso)
    # eligible pool: not future; sources: top (all non-future) and newrel (window)
    p = p[~p.future]
    top = p[p.src == "top"].drop_duplicates("key"); nr = p[(p.src == "newrel") & p.is_new].drop_duplicates("key"); nrtop = top[top.is_new]
    U = pd.concat([top, nr]).drop_duplicates("key").copy()
    # eligible targets: exclude those whose release in the pool (any, even future) is after cutoff
    fut = set(P[(P.rd.notna()) & (P.rd > iso)].key); Tk = set(T.key)
    inelig = (Tk & fut) - set(U.key)
    Te = T[~T.key.isin(inelig)]
    hit = lambda pool: int(Te.key.isin(set(pool.key)).sum())
    artist_hit = int(Te.pa.isin(set(P.seed[P.seed.map(tot).fillna(0) >= 20])).sum())
    res.append(dict(cut=c, targets=len(T), unreleased=len(inelig), eligible=len(Te), t_known20=int((Te.pre_plays >= 20).sum()), t_1_19=int(((Te.pre_plays >= 1) & (Te.pre_plays < 20)).sum()), t_never=int((Te.pre_plays == 0).sum()),
                    top100_pool=len(top), top100_hit=hit(top), newrel_pool=len(nr), newrel_hit=hit(nr), union_pool=len(U), union_hit=hit(U)))
    # features
    U["a_tot"] = U.seed.map(tot).fillna(0); U["a90"] = U.seed.map(a90).fillna(0); U["a365"] = U.seed.map(a365).fillna(0)
    U["lr"] = np.log10(U["rank"].clip(lower=1)); U["rec"] = np.where(U.rd.notna(), (c0 - pd.to_datetime(U.rd, errors="coerce")).dt.days, 9999)
    U["is_new"] = U.is_new | (U.src == "newrel")
    U["prank"] = U.groupby("seed").lr.rank(ascending=False)  # 1 = most popular track of artist
    U["nart"] = U.groupby("seed").key.transform("size")
    z = lambda x: (x - x.mean()) / (x.std() + 1e-9)
    S = {"random": np.random.RandomState(0).rand(len(U)),
         "deezer_rank": U.lr, "artist_total": np.log1p(U.a_tot) + 1e-3 * U.lr, "artist_365": np.log1p(U.a365) + 1e-3 * U.lr,
         "artist_90": np.log1p(U.a90) + 1e-3 * U.lr, "recent_release": -U.rec.clip(upper=3000),
         "a365+rank": z(np.log1p(U.a365)) + .5 * z(U.lr), "a365+rank_hi": z(np.log1p(U.a365)) + 1.0 * z(U.lr),
         "a90+a365+rank": z(np.log1p(U.a90)) + z(np.log1p(U.a365)) + z(U.lr), "a365+rank+new": z(np.log1p(U.a365)) + .5 * z(U.lr) + 2.0 * U.is_new,
         "a365 +per-artist-pop": z(np.log1p(U.a365)) - .5 * z(U.prank.clip(upper=30))}
    U["_keep"] = 1
    for n, sc in S.items():
        o = pd.Series(np.asarray(sc), index=U.index).rank(ascending=False, method="first")
        rr = o[U.key.isin(set(Te.key))]; metrics(n, c, rr.values, len(U), len(Te))
        if n in ("a365+rank", "a365 +per-artist-pop"):
            for k, g in U.assign(_o=o).sort_values("_o").head(5).iterrows(): pass
    if c == CUTS[-1]: U.to_pickle(CACHE + "U_last.pkl")
R = pd.DataFrame(res); K = pd.DataFrame(rk)
print(R.to_string(index=False)); print()
print(K.to_string(index=False))
R.to_csv(CACHE + "recall3.csv", index=False); K.to_csv(CACHE + "rankers3.csv", index=False)
