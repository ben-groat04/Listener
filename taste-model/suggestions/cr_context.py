"""COLD-REVIEW step 1: how do first listens reach the owner (context of the first play), and how does the GBM / artist-feature model do by context?
Run: python cr_context.py -> .cache/cr/ctx.pkl, prints tables"""
import os, sys, warnings; warnings.filterwarnings("ignore")
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
import like_model as L
from like_model import *
from like_eval import fit_pred, auc, boot
OUT = "/home/user/Listener/taste-model/.cache/cr/"; os.makedirs(OUT, exist_ok=True)
H = pd.read_pickle("/home/user/Listener/taste-model/.cache/song/heldout.pkl")
raw = pd.concat([pd.read_json("/home/user/Listener/spotify-liked-songs/.cache/streams.jsonl", lines=True), pd.read_json("/home/user/Listener/spotify-liked-songs/.cache/streams_since_2026-11-20.jsonl", lines=True)]).drop_duplicates("id")
raw["t"] = pd.to_datetime(raw.endTime).dt.tz_localize(None); raw["pa"] = raw.artistIds.map(lambda a: a[0] if len(a) else -1); raw = raw[raw.pa >= 0]
raw["tk"] = raw.trackName.map(L.data.song_key) if hasattr(L, "data") else raw.trackName
from evalkit import data as ed
raw["tk"] = raw.trackName.map(ed.song_key)
raw = raw.sort_values("t"); fp = raw.drop_duplicates(["pa", "tk"])[["pa", "tk", "t", "contextId", "albumId"]].rename(columns={"t": "t_first"})
fp["ctype"] = fp.contextId.fillna("none:").map(lambda s: s.split(":")[1] if s else "none")
def ctx_of(df):
    m = df.merge(fp, on=["pa", "tk"], how="left"); m["ctype"] = m.ctype.fillna("none"); return m
X2 = X.copy(); X2 = ctx_of(X2[X2.love_ok]); X2["has_ctx_era"] = X2.t0 >= "2024-03-15"
print("ctx recording starts 2024-03; first listens with era:", X2.has_ctx_era.sum())
E2 = X2[X2.has_ctx_era]
t = E2.groupby("ctype").agg(n=("love", "size"), love=("love", "mean")); t["share"] = t.n / t.n.sum(); print(t.round(3))
Ht = ctx_of(H); Ht["ctype"] = Ht.ctype.fillna("none")
t = Ht.groupby("ctype").agg(n=("love", "size"), pos=("love", "sum"), love=("love", "mean")); t["share"] = t.n / t.n.sum(); print("HELD-OUT\n", t.round(3))
# artist-feature model vs song-level model, trained on pre-2026-06 (all eras), scored on held-out
ART = ["a30", "a90", "a365", "atot", "art_new", "dsl", "dsf", "trend", "skipall", "skip365", "nplay_trk", "art_love", "art_nlab", "art_kept", "art_first365", "albplayed", "albfrac"]
GLOB = ["g_first30", "g_plays30", "g_novel30"]
SONG = [f for f in FEATS if f not in ART + GLOB]
D = X[X.love_ok]; tr = D[D.t0 < TRAIN_MAX]; te = D[D.t0 >= TRAIN_MAX].copy()
te["gbm"], _ = fit_pred(tr, te, "love", FEATS)
te["song_only"], _ = fit_pred(tr, te, "love", SONG)
te["art_only"], _ = fit_pred(tr, te, "love", ART)
te["a365"] = np.log1p(te.a365)
te = ctx_of(te); te["ctype"] = te.ctype.fillna("none")
print("SONG feats", SONG)
rows = []
for c, g in [("ALL", te)] + list(te.groupby("ctype")):
    if g.love.nunique() < 2: continue
    rows.append(dict(ctx=c, n=len(g), pos=int(g.love.sum()), rate=g.love.mean(), gbm=auc(g.love, g.gbm), art_only=auc(g.love, g.art_only), song_only=auc(g.love, g.song_only), adv_art_minus_song=auc(g.love, g.art_only) - auc(g.love, g.song_only)))
R = pd.DataFrame(rows); print(R.round(3).to_string())
# first-listen via album context of the same album as already played (album-mates)
te["via_album"] = (te.ctype == "album").astype(int)
te.to_pickle(OUT + "ctx_te.pkl"); R.to_csv(OUT + "ctx_auc.csv", index=False)
# paired bootstrap for ALL: art_only vs song_only
B = boot(te.reset_index(drop=True), "love", ["gbm", "song_only", "art_only"]); print({k: np.round(v, 3) for k, v in B.items()})
