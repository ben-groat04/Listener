"""LEARNED-RANKER: monthly-cutoff training set, GBM ranker, held-out evaluation vs hand-set ranker. Cache: .cache/bt2/ds4.pkl"""
import json, re, sys
from bt_common import *
import lightgbm as lgb
CUTS = [pd.Timestamp(x) for x in pd.date_range("2021-07-01", "2026-11-01", freq="MS")] + [pd.Timestamp("2026-11-20")]
CUTS = [c for c in CUTS if c != pd.Timestamp("2026-07-01")]
GAP0, GAP1 = pd.Timestamp("2026-07-04"), pd.Timestamp("2026-08-01")
TRAIN_MAX = pd.Timestamp("2026-04-01"); TEST_MIN = pd.Timestamp("2026-06-01")
d = streams(); END = d.t.max()
A = {int(k): v for k, v in json.load(open(CACHE + "artists3.json")).items()}
NR = {int(k): v for k, v in json.load(open(CACHE + "newrel_tracks.json")).items()}
nm = artist_names(d.pa.unique()); d["an"] = d.pa.map(lambda a: norm(nm.get(a))); d["key"] = list(zip(d.tk, d.an))
d["skip"] = (d.playedMs < 30000).astype(int)
SEAS = re.compile(r"christmas|xmas|navidad|noel|noël|santa|snow|winter|jingle|holly|mistletoe|sleigh|reindeer|silent night|halloween|auld lang|new year|easter|advent|wonderland|bells|nativity|carol", re.I)
COVER = re.compile(r"\bcover|tribute|karaoke|made famous|originally performed|in the style|piano version|lullaby|instrumental", re.I)
LIVE = re.compile(r"\blive\b|\bacoustic|unplugged|session|demo|\bat the\b|in concert", re.I)
REMIX = re.compile(r"remix|\bmix\b|edit\b|version|rework|dub\b|sped up|slowed|8d", re.I)
REMAST = re.compile(r"remaster|deluxe|anniversary|expanded|reissue|bonus", re.I)
COMP = re.compile(r"greatest hits|best of|collection|compilation|essential|anthology|the very best|hits\b|ultimate", re.I)
rows = []
for s, v in A.items():
    ad = {al["id"]: al for al in v["albums"]}
    def add(t, al, src):
        rows.append(dict(seed=s, dz=t["id"], title=t.get("title", ""), artist=v["name"], rank=t.get("rank", 0), dur=t.get("duration", 0), rd=al["rd"] if al else None,
                         alb=al["id"] if al else (t.get("album") or {}).get("id"), albt=al["title"] if al else (t.get("album") or {}).get("title", ""), rt=al["rt"] if al else None, src=src, link=t.get("link", "")))
    for t in v["top"]: add(t, ad.get(t["album"]["id"]), "top")
    for al in v["albums"]:
        for t in NR.get(al["id"], []): add(t, al, "newrel")
P = pd.DataFrame(rows); P["key"] = list(zip(P.title.map(data.song_key), P.artist.map(norm)))
P["rdt"] = pd.to_datetime(P.rd, errors="coerce")
P = P.sort_values(["key", "src"], ascending=[True, False]).drop_duplicates("key").reset_index(drop=True)  # 'top' kept first (sorted desc: top > newrel)
tx = (P.title.fillna("") + " " + P.albt.fillna(""))
P["seasonal"] = tx.map(lambda x: bool(SEAS.search(x))).astype(int); P["cover"] = tx.map(lambda x: bool(COVER.search(x))).astype(int)
P["live"] = tx.map(lambda x: bool(LIVE.search(x))).astype(int); P["remix"] = P.title.map(lambda x: bool(REMIX.search(x))).astype(int)
P["remast"] = tx.map(lambda x: bool(REMAST.search(x))).astype(int); P["comp"] = P.albt.fillna("").map(lambda x: bool(COMP.search(x))).astype(int)
P["lr"] = np.log10(P["rank"].clip(lower=1)); P["prank"] = P.groupby("seed").lr.rank(ascending=False)
P["albn"] = P.groupby("alb").key.transform("size")
def build():
    out = []
    for c0 in CUTS:
        end = min(c0 + pd.Timedelta(weeks=6), END); 
        if c0 < GAP0 < end: end = GAP0
        pre = d[d.t < c0]; post = d[(d.t >= c0) & (d.t < end)]
        played = set(pre.key); pc = post.groupby("key").size()
        tot = pre.groupby("pa").size(); seeds = tot[tot >= 10].index
        p = P[P.seed.isin(seeds) & ~P.key.isin(played) & ~(P.rdt > c0)].copy()
        if p.empty: continue
        def cnt(days): return pre[pre.t >= c0 - pd.Timedelta(days=days)].groupby("pa").size()
        for n, dd in (("a30", 30), ("a90", 90), ("a365", 365)): p[n] = p.seed.map(cnt(dd)).fillna(0)
        p["atot"] = p.seed.map(tot); lastp = pre.groupby("pa").t.max(); p["dsl"] = (c0 - p.seed.map(lastp)).dt.days
        firstp = pre.groupby("pa").t.min(); p["dsf"] = (c0 - p.seed.map(firstp)).dt.days
        p["trend"] = np.log1p(p.a90 * 4) - np.log1p(p.a365 - p.a90 + 1)
        p["skip365"] = p.seed.map(pre[pre.t >= c0 - pd.Timedelta(days=365)].groupby("pa").skip.mean()); p["skipall"] = p.seed.map(pre.groupby("pa").skip.mean())
        p["nplay_trk"] = p.seed.map(pre.groupby("pa").key.nunique())
        pk = P[P.key.isin(played)]; pk = pk[pk.seed.isin(seeds)]
        p["art_pool_played"] = p.seed.map(pk.groupby("seed").size()).fillna(0)
        p["albplayed"] = p.alb.map(pk.groupby("alb").size()).fillna(0); p["albfrac"] = p.albplayed / p.albn
        p["relage"] = (c0 - p.rdt).dt.days; p["is_new"] = (p.relage <= 56).astype(int)
        p["relrank"] = p.groupby("seed").relage.rank(method="min"); p["nart"] = p.groupby("seed").key.transform("size")
        p["lr_rel"] = p.lr - p.groupby("seed").lr.transform("max")   # popularity relative to artist's best track
        p["month"] = c0.month; p["dec"] = int(c0.month in (11, 12)); p["cut"] = c0
        for th in (3, 5): p[f"y{th}"] = (p.key.map(pc).fillna(0) >= th).astype(int)
        p["wk"] = (end - c0).days / 7; out.append(p)
    return pd.concat(out, ignore_index=True)
import os
DS = CACHE + "ds4.pkl"
if os.path.exists(DS) and "--rebuild" not in sys.argv: D = pd.read_pickle(DS)
else: D = build(); D.to_pickle(DS)
F = ["a30", "a90", "a365", "atot", "dsl", "dsf", "trend", "skip365", "skipall", "nplay_trk", "art_pool_played", "albplayed", "albfrac", "relage", "is_new", "relrank", "nart",
     "lr", "prank", "lr_rel", "dur", "seasonal", "cover", "live", "remix", "remast", "comp", "month", "dec"]
if __name__ == "__main__":
    S = D.groupby("cut").agg(n=("key", "size"), pos5=("y5", "sum"), pos3=("y3", "sum"), wk=("wk", "first"))
    print(S.to_string()); tr = D[D.cut <= TRAIN_MAX]; te = D[D.cut >= TEST_MIN]
    print("train rows", len(tr), "pos5", tr.y5.sum(), "pos3", tr.y3.sum(), "| test rows", len(te), "pos5", te.y5.sum(), "pos3", te.y3.sum())
    S.to_csv(CACHE + "ds4_summary.csv")
