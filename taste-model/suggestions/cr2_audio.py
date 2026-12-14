"""COLDREAD-2 test 2: does raw MERT add to the GBM when the windows are POOLED (4 quarterly out-of-time blocks 2024-04..2025-04 with dev-cache clips, plus the 359 held-out first listens of COLD-REVIEW)?
RULE (fixed before looking): same as cr2_roll.py: kept iff paired artist-cluster-bootstrap (1000, seed 0) M2 delta lower-80% > 0 AND M1 delta lower-80% > -0.02.
Variants declared (2 audio x z-sum with GBM, equal weights): mert_love = PCA64-whitened logistic C=0.1 on love (as cr_mert 'raw'); mert_reg = same PCA, Ridge(alpha=100) on log1p(plays in 90 d) (continuous engagement target).
Train for block starting at a: songs with a clip whose first listen <= a - 90 d. GBM = like_eval.fit_pred recipe on first listens whose label matured before a. Held-out part reuses .cache/cr/scores.pkl (gbm, mert_raw) and adds mert_reg trained as in cr_mert.
Run: python cr2_audio.py -> .cache/cr2/audio.pkl"""
import os, sys, warnings; warnings.filterwarnings("ignore")
ROOT = "/home/user/Listener/taste-model/"; os.environ["EVALKIT_SEALED_FEATURE_DIR"] = ROOT + ".cache/song2/feat"
sys.path.insert(0, ROOT); sys.argv = sys.argv[:1]
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
from evalkit import data, features
import cr_eval_lib as E
T = pd.read_pickle(ROOT + ".cache/cr2/T.pkl"); T["ly"] = np.log1p(T.p90)
FE = pd.read_pickle(ROOT + ".cache/like/firsts.pkl").columns.tolist(); NON = ["pa","tk","t0","love","kept","love_ok","kept_ok"]; FE = [c for c in FE if c not in NON]
P = dict(n_estimators=250, learning_rate=0.03, num_leaves=8, min_child_samples=40, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, n_jobs=4)
d = data._load_all(); meta = data.load_meta_all(); st_all = data.song_table(d); st_all["song"] = st_all.index
ly_song = T.set_index(["tk", "pa"]).ly
def fit(A, B, y, kind):
    sc = StandardScaler().fit(A); p = PCA(64, whiten=True, random_state=0).fit(sc.transform(A)); a = p.transform(sc.transform(A)); b = p.transform(sc.transform(B))
    return (LogisticRegression(C=0.1, max_iter=2000).fit(a, y).decision_function(b) if kind == "love" else Ridge(alpha=100).fit(a, y).predict(b))
edges = pd.to_datetime(["2024-04-01", "2024-07-01", "2024-10-01", "2025-01-01", "2025-04-01"]); out = []
for a, b in zip(edges[:-1], edges[1:]):
    tr = d[d.t < a].reset_index(drop=True); st = data.song_table(tr); st = st[st["first"] <= a - pd.Timedelta(days=90)]
    Xt, ht = features.mert(meta, st.trackId.values); Xt = Xt.mean(1); trs = st[ht]; Xtr = Xt[ht]
    # engagement target for training songs: love flag and log1p plays within 90 d from the song table's artist/title key
    keyidx = pd.MultiIndex.from_arrays([trs.index.map(lambda s: s.split("|")[0]), trs.index.map(lambda s: int(s.split("|")[1]))]); yl = ly_song.reindex(keyidx).values; ok = ~np.isnan(yl)
    te = T[(T.t0 >= a) & (T.t0 < b) & T.love_ok].copy(); g = T[(T.mat <= a) & (T.t0 >= "2021-01-01") & T.love_ok]
    te["gbm"] = np.mean([lgb.LGBMClassifier(random_state=s, **P).fit(g[FE], g.love).predict_proba(te[FE])[:, 1] for s in range(5)], 0)
    te = te.drop(columns="trackId"); te["song"] = te.tk + "|" + te.pa.astype(str); te = te.merge(st_all[["trackId"]], left_on="song", right_index=True, how="left"); te = te[te.trackId.notna()]
    Xh, hh = features.mert(meta, te.trackId.astype(int).values); Xh = Xh.mean(1); te = te[hh].copy(); Xh = Xh[hh]
    if len(te) == 0: print(a.date(), "no clips"); continue
    te["mert_love"] = fit(Xtr, Xh, trs.love.values, "love"); te["mert_reg"] = fit(Xtr[ok], Xh, yl[ok], "reg"); te["block"] = str(a.date()); out.append(te)
    print(a.date(), len(trs), len(te), te.love.sum(), flush=True)
A = pd.concat(out); A["src"] = "rolling"
H = pd.read_pickle(ROOT + ".cache/cr/scores.pkl"); H["mert_love"] = H.mert_raw; H["src"] = "heldout"
# mert_reg for held-out (as cr_mert recipe, train < 2026-06-01)
cut = pd.Timestamp("2026-06-01"); tr = d[d.t < cut].reset_index(drop=True); st = data.song_table(tr); st = st[st["first"] <= cut - pd.Timedelta(days=90)]
Xt, ht = features.mert(meta, st.trackId.values); Xt = Xt.mean(1); trs = st[ht]; Xtr = Xt[ht]
keyidx = pd.MultiIndex.from_arrays([trs.index.map(lambda s: s.split("|")[0]), trs.index.map(lambda s: int(s.split("|")[1]))]); yl = ly_song.reindex(keyidx).values; ok = ~np.isnan(yl)
J = pd.read_pickle(ROOT + ".cache/song2/heldout_map.pkl"); okj = J.trackId.notna().values; Xh, hh = features.mert(meta, J.trackId[okj].astype(int).values); Xh = Xh.mean(1)
sc = pd.Series(0.0, index=range(len(J))); sc[np.where(okj)[0]] = fit(Xtr[ok], Xh, yl[ok], "reg"); H = H.merge(pd.DataFrame({"pa": J.pa.values, "tk": J.tk.values, "mert_reg": sc.values}), on=["pa", "tk"], how="left")
H = H[H.has_clip.astype(bool)]
cols = ["pa","tk","love","gbm","mert_love","mert_reg","ctx","ctype","src"]
H["ctx"] = H.contextId.fillna(""); A["ctx"] = A.ctx
D = pd.concat([A[cols + ["t0"]], H[cols + ["t0"]]]).reset_index(drop=True)
D.to_pickle(ROOT + ".cache/cr2/audio.pkl"); print(len(D), D.groupby("src").love.agg(["size", "sum"]))
E_ = E
D["ctx"] = D.ctx.where(D.t0 >= "2024-03-15", ""); D["alb"] = D.ctype == "album"
for m in ("mert_love", "mert_reg"): D["c_" + m] = E.z(D.gbm) + E.z(D[m])   # z within pooled set (fine for ranking within block? no: z pooled)
# z within source/block to keep it per-block
for m in ("mert_love", "mert_reg"):
    D["c_" + m] = np.nan
    for k, gi in D.assign(k=D.src + D.t0.dt.to_period("Q").astype(str).where(D.src == "rolling", "H")).groupby("k").groups.items():
        D.loc[gi, "c_" + m] = E.z(D.loc[gi, "gbm"]) + E.z(D.loc[gi, m])
M = ["gbm", "mert_love", "mert_reg", "c_mert_love", "c_mert_reg"]
R = E.evaluate(D, M, metrics=("M1_all", "M2_reach_matched", "M3_within_artist", "M4_not_album"), B=1000); pd.set_option("display.width", 250); print(R.to_string(index=False))
print("M2 pairs", E.pairs(D)); R.to_csv(ROOT + ".cache/cr2/audio_table.csv", index=False)
