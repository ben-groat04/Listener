"""COLD-REVIEW step 5: replication of the MERT variants on an EARLIER out-of-time window (nothing tuned, same recipes as cr_mert.py).
Train: first listens before 2024-09-01 (label matured, MERT clip in the dev cache); test: first listens 2024-09-01 .. 2025-04-01 that have a clip (all methods on the same songs); GBM refit with train first listens < 2024-09-01.
Reports M1/M2/M4 as in cr_eval.py (M3 skipped). Run: python cr_rep.py -> .cache/cr/rep.csv"""
import os, sys, warnings; warnings.filterwarnings("ignore")
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import like_model as L
from like_model import X, FEATS
from like_eval import fit_pred
from evalkit import data, features
import cr_eval_lib as E
CUT = pd.Timestamp("2024-09-01"); END = pd.Timestamp("2025-04-01")
d = data._load_all(); meta = data.load_meta_all(); st_all = data.song_table(d); st_all["song"] = st_all.index
train = d[d.t < CUT].reset_index(drop=True); st = data.song_table(train); st = st[st["first"] <= CUT - pd.Timedelta(days=90)]
Xt, ht = features.mert(meta, st.trackId.values); Xt = Xt.mean(1); tr = st[ht]; Xtr = Xt[ht]; ytr = tr.love.values; atr = tr.artist.values
D = X[X.love_ok]; trg = D[D.t0 < CUT]; te = D[(D.t0 >= CUT) & (D.t0 < END)].copy()
te["gbm"], _ = fit_pred(trg, te, "love", FEATS)
te["song"] = te.tk + "|" + te.pa.astype(str); te = te.merge(st_all[["trackId"]], left_on="song", right_index=True, how="left")
te = te[te.trackId.notna()]; Xh, hh = features.mert(meta, te.trackId.astype(int).values); Xh = Xh.mean(1); te = te[hh].copy(); Xh = Xh[hh]
print("train clips", len(tr), "loved", ytr.sum(), "test", len(te), "loved", te.love.sum(), flush=True)
mu = Xtr.mean(0); df = pd.DataFrame(Xtr); df["a"] = atr; S = df.groupby("a").sum(); N = df.groupby("a").size()
Dtr = np.stack([Xtr[i] - ((S.loc[atr[i]].values - Xtr[i]) / (N[atr[i]] - 1) if N[atr[i]] > 1 else mu) for i in range(len(tr))])
ha = te.pa.values; Dh = np.stack([Xh[i] - (S.loc[ha[i]].values / N[ha[i]] if ha[i] in N.index else mu) for i in range(len(Xh))])
def fit_lr(A, B):
    sc = StandardScaler().fit(A); p = PCA(64, whiten=True, random_state=0).fit(sc.transform(A)); m = LogisticRegression(C=0.1, max_iter=2000).fit(p.transform(sc.transform(A)), ytr); return m.decision_function(p.transform(sc.transform(B)))
te["mert_raw"] = fit_lr(Xtr, Xh); te["mert_demean"] = fit_lr(Dtr, Dh)
z = E.z; te["comb_gbm_mert_raw"] = z(te.gbm) + z(te.mert_raw); te["comb_gbm_mert_demean"] = z(te.gbm) + z(te.mert_demean)
fp = pd.read_pickle("/home/user/Listener/taste-model/.cache/cr/ctx_te.pkl")  # not used; context from raw below
raw = pd.concat([pd.read_json("/home/user/Listener/spotify-liked-songs/.cache/streams.jsonl", lines=True), pd.read_json("/home/user/Listener/spotify-liked-songs/.cache/streams_since_2026-11-20.jsonl", lines=True)]).drop_duplicates("id")
raw["t"] = pd.to_datetime(raw.endTime).dt.tz_localize(None); raw["pa"] = raw.artistIds.map(lambda a: a[0] if len(a) else -1); raw["tk"] = raw.trackName.map(data.song_key)
f1 = raw.sort_values("t").drop_duplicates(["pa", "tk"])[["pa", "tk", "contextId"]]; te = te.merge(f1, on=["pa", "tk"], how="left")
te["ctx"] = te.contextId.fillna(""); te["alb"] = te.ctx.str.startswith("spotify:album")
res = E.evaluate(te.reset_index(drop=True), ["gbm", "mert_raw", "mert_demean", "comb_gbm_mert_raw", "comb_gbm_mert_demean"], metrics=("M1_all", "M2_reach_matched", "M4_not_album"))
res.to_csv("/home/user/Listener/taste-model/.cache/cr/rep.csv", index=False); print(res.to_string(index=False)); print("M2 pairs", E.pairs(te))
