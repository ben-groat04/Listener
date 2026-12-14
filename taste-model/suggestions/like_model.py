"""LIKE-MODEL: train on first listens (label: evalkit 'love' = >=6 plays on >=3 days within 90d of first listen; alt: >=4 plays within 56d),
GBM vs baselines on first listens from 2026-06-01, then SUGGESTIONS-3. Usage: python like_model.py  (cache .cache/like/)"""
import sys, json, os, warnings; warnings.filterwarnings("ignore")
sys.argv_saved = sys.argv; sys.argv = sys.argv[:1]
from bt4_learn import P, d, SEAS, COVER, LIVE, REMIX, REMAST, COMP, END, nm
import numpy as np, pandas as pd, lightgbm as lgb
from bt_common import norm, data
OUT = "/home/user/Listener/taste-model/.cache/like/"
NOW = pd.Timestamp("2026-12-14 23:59"); TRAIN_MAX = pd.Timestamp("2026-06-01"); START = pd.Timestamp("2021-01-01")
d = d.copy(); d["t"] = pd.to_datetime(d.t); d["skip"] = (d.playedMs < 30000).astype(int)
# ---- first listens + labels
g = d.groupby(["pa", "tk"]); first = g.t.min().rename("t0").reset_index()
dd = d.merge(first, on=["pa", "tk"]); dd["dt"] = (dd.t - dd.t0).dt.days
def lab(days, plays, ndays):
    s = dd[dd.dt < days].groupby(["pa", "tk"]).agg(p=("t", "size"), nd=("t", lambda x: x.dt.normalize().nunique()))
    return s
s90 = dd[dd.dt < 90].assign(day=dd.t.dt.normalize()).groupby(["pa", "tk"]).agg(p90=("t", "size"), nd90=("day", "nunique"))
s56 = dd[dd.dt < 56].groupby(["pa", "tk"]).size().rename("p56")
F0 = first.merge(s90, on=["pa", "tk"], how="left").merge(s56, on=["pa", "tk"], how="left")
F0["love"] = ((F0.p90 >= 6) & (F0.nd90 >= 3)).astype(int); F0["kept"] = (F0.p56 >= 4).astype(int)
F0["love_ok"] = F0.t0 <= NOW - pd.Timedelta(days=90); F0["kept_ok"] = F0.t0 <= NOW - pd.Timedelta(days=56)
F0["mat"] = F0.t0 + pd.Timedelta(days=90)   # when the label is known
fk = {(a, k): t for a, k, t in zip(F0.pa, F0.tk, F0.t0)}
# ---- artist arrays
AT = {a: (x.t.values, np.cumsum(x.skip.values)) for a, x in d.groupby("pa")}
AF = {a: x.sort_values("t0") for a, x in F0.groupby("pa")}   # artist's first listens
# global novelty: first listens per day
FLt = np.sort(F0.t0.values); Dt = d.t.values
# ---- Deezer metadata, joined by (normalised title, stats.fm artist id)
P = P.copy(); P["k2"] = list(zip(P.key.map(lambda k: k[0]), P.seed)); P = P.drop_duplicates("k2").set_index("k2")
PD = {k: v for k, v in zip(P.index.tolist(), P.to_dict("records"))}
alb_mates = {}
for _k, _v in PD.items(): alb_mates.setdefault(_v["alb"], []).append(_k)
def feats(a, k, t, key_title, title_txt=None):
    f = {}; tt, cs = AT.get(a, (np.array([], "datetime64[ns]"), np.array([0])))
    t64 = np.datetime64(t); n = np.searchsorted(tt, t64)
    for nme, days in (("a30", 30), ("a90", 90), ("a365", 365)): f[nme] = n - np.searchsorted(tt, t64 - np.timedelta64(days, "D"))
    f["atot"] = n; f["art_new"] = int(n == 0)
    f["dsl"] = (t64 - tt[n - 1]) / np.timedelta64(1, "D") if n else np.nan; f["dsf"] = (t64 - tt[0]) / np.timedelta64(1, "D") if n else np.nan
    f["trend"] = np.log1p(f["a90"] * 4) - np.log1p(f["a365"] - f["a90"] + 1)
    f["skipall"] = cs[n - 1] / n if n else np.nan
    n1 = np.searchsorted(tt, t64 - np.timedelta64(365, "D")); f["skip365"] = (cs[n - 1] - (cs[n1 - 1] if n1 else 0)) / (n - n1) if n > n1 else np.nan
    af = AF.get(a)
    if af is not None:
        m = af[af.t0 < t]; f["nplay_trk"] = len(m); mm = m[m.mat < t]
        f["art_love"] = (mm.love.sum() + .5) / (len(mm) + 2); f["art_nlab"] = len(mm)
        f["art_kept"] = (mm.kept.sum() + .5) / (len(mm) + 2)
        f["art_first365"] = int((m.t0 >= t - pd.Timedelta(days=365)).sum())
    else: f["nplay_trk"] = 0; f["art_love"] = np.nan; f["art_nlab"] = 0; f["art_kept"] = np.nan; f["art_first365"] = 0
    # global exploration rate in last 30 d
    f["g_first30"] = np.searchsorted(FLt, t64) - np.searchsorted(FLt, t64 - np.timedelta64(30, "D"))
    f["g_plays30"] = np.searchsorted(Dt, t64) - np.searchsorted(Dt, t64 - np.timedelta64(30, "D"))
    f["g_novel30"] = f["g_first30"] / max(f["g_plays30"], 1)
    # title flags
    tx = (title_txt or "")
    f["seasonal"] = int(bool(SEAS.search(tx))); f["cover"] = int(bool(COVER.search(tx))); f["live"] = int(bool(LIVE.search(tx)))
    f["remix"] = int(bool(REMIX.search(tx))); f["remast"] = int(bool(REMAST.search(tx)))
    p = PD.get((key_title, a))
    f["has_dz"] = int(p is not None)
    for c in ("lr", "lr_rel", "prank", "dur", "relage", "is_new", "albn", "albplayed", "albfrac", "nart", "comp"): f[c] = np.nan
    if p is not None:
        f["lr"] = p["lr"]; f["lr_rel"] = p["lr"] - P_lrmax[a]; f["prank"] = p["prank"]; f["dur"] = p["dur"]; f["nart"] = P_n[a]; f["comp"] = p["comp"]
        if pd.notna(p["rdt"]):
            f["relage"] = max((t - p["rdt"]).days, -30); f["is_new"] = int(0 <= f["relage"] <= 56)
        for c in ("seasonal", "cover", "live", "remix", "remast"): f[c] = max(f[c], int(p[c]))
        f["albn"] = p["albn"]
        mates = [m for m in alb_mates.get(p["alb"], []) if m != (key_title, a) and fk.get((m[1], m[0]), pd.Timestamp.max) < t]
        f["albplayed"] = len(mates); f["albfrac"] = len(mates) / p["albn"]
    return f
P_lrmax = P.groupby("seed").lr.max().to_dict(); P_n = P.groupby("seed").size().to_dict()
CF = OUT + "firsts.pkl"
if os.path.exists(CF): X = pd.read_pickle(CF)
else:
    X0 = F0[F0.t0 >= START].copy()
    ttl = d.drop_duplicates(["pa", "tk"]).set_index(["pa", "tk"]).trackName
    rows = []
    for r in X0.itertuples():
        f = feats(r.pa, r.tk, r.t0, r.tk, ttl.get((r.pa, r.tk), r.tk)); f.update(pa=r.pa, tk=r.tk, t0=r.t0, love=r.love, kept=r.kept, love_ok=r.love_ok, kept_ok=r.kept_ok); rows.append(f)
    X = pd.DataFrame(rows); X.to_pickle(CF)
FEATS = [c for c in X.columns if c not in ("pa", "tk", "t0", "love", "kept", "love_ok", "kept_ok")]
if __name__ == "__main__":
    pass
