"""COLDREAD-2 test 1: rolling-origin (7 quarterly blocks, 2025-01-01..2026-09-15, pooled n~2000) comparison of training-objective variants vs the current GBM.
RULE (fixed before looking): primary = M2 reach-matched AUC (pairs sharing first-play contextId; context era only). Variant beats GBM iff paired artist-cluster-bootstrap (500, seed 0) M2 delta lower-80% > 0
AND M1 delta lower-80% > -0.02. Variants declared: gbm (binary love), reg (LGBMRegressor on log1p plays in 90 d), heads (z-avg of love, kept, log1p(ret90) regressor), ctxfix (ctype one-hot as feature in training, scored with ctype='playlist'),
rank (lambdarank, groups = first-play context, no-context rows grouped by month), song_only (reference). Train for a block = first listens whose label matured before block start.
Run: python cr2_roll.py -> .cache/cr2/roll.pkl"""
import sys, warnings; warnings.filterwarnings("ignore"); sys.argv = sys.argv[:1]
import numpy as np, pandas as pd, lightgbm as lgb
from cr_eval_lib import conc, MET, evaluate
T = pd.read_pickle("/home/user/Listener/taste-model/.cache/cr2/T.pkl")
ART = ["a30","a90","a365","atot","art_new","dsl","dsf","trend","skipall","skip365","nplay_trk","art_love","art_nlab","art_kept","art_first365","albplayed","albfrac"]; GLOB = ["g_first30","g_plays30","g_novel30"]
NON = ["pa","tk","t0","love","kept","love_ok","kept_ok","contextId","ms1","trackId","p90","nd90","msum90","full90","ret90","accept1","ctx","ctype","ctx_era","mat","albtype","albn_true","pos_rel","explicit","lb_frac","lb_rank","artfan"]
FE = [c for c in pd.read_pickle("/home/user/Listener/taste-model/.cache/like/firsts.pkl").columns if c not in NON]
SONG = [f for f in FE if f not in ART + GLOB]
P = dict(n_estimators=250, learning_rate=0.03, num_leaves=8, min_child_samples=40, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, n_jobs=4)
T["ly"] = np.log1p(T.p90); T["rety"] = np.log1p(T.ret90)
for c in ("none","playlist","album","artist"): T["c_" + c] = (T.ctype == c).astype(int)
T.loc[~T.ctx_era, [f"c_{c}" for c in ("none","playlist","album","artist")]] = 0   # unknown era = all zeros
CF = [f"c_{c}" for c in ("none","playlist","album","artist")]
edges = pd.to_datetime(["2025-01-01","2025-04-01","2025-07-01","2025-10-01","2026-01-01","2026-04-01","2026-07-01","2026-09-16"])
def mean_pred(mk, tr, te, feats, y, seeds=3, **kw):
    return np.mean([mk(random_state=s, **P).fit(tr[feats], tr[y]).predict(te[feats]) if kw.get("reg") else mk(random_state=s, **P).fit(tr[feats], tr[y]).predict_proba(te[feats])[:, 1] for s in range(seeds)], 0)
out = []
for a, b in zip(edges[:-1], edges[1:]):
    te = T[(T.t0 >= a) & (T.t0 < b) & T.love_ok].copy(); tr = T[(T.mat <= a) & (T.t0 >= "2021-01-01") & T.love_ok].copy()
    if len(te) == 0: continue
    te["gbm"] = mean_pred(lgb.LGBMClassifier, tr, te, FE, "love")
    te["song_only"] = mean_pred(lgb.LGBMClassifier, tr, te, SONG, "love")
    te["reg"] = mean_pred(lgb.LGBMRegressor, tr, te, FE, "ly", reg=1)
    z = lambda s: (s - s.mean()) / (s.std() + 1e-9)
    k = tr[tr.kept_ok]; h1 = pd.Series(te.gbm.values); h2 = pd.Series(mean_pred(lgb.LGBMClassifier, k, te, FE, "kept")); h3 = pd.Series(mean_pred(lgb.LGBMRegressor, tr, te, FE, "rety", reg=1))
    te["heads"] = (z(h1) + z(h2) + z(h3)).values
    t2 = te.copy(); t2[CF] = 0; t2["c_playlist"] = 1
    te["ctxfix"] = mean_pred(lgb.LGBMClassifier, tr, t2, FE + CF, "love")
    # lambdarank grouped by context
    trs = tr.copy(); trs["grp"] = np.where(trs.ctx != "", trs.ctx, "none" + trs.t0.dt.strftime("%Y%m")); trs = trs.sort_values("grp"); gs = trs.groupby("grp", sort=False).size().values
    ps = []
    for s in range(3):
        m = lgb.LGBMRanker(random_state=s, objective="lambdarank", **P).fit(trs[FE], trs.love, group=gs); ps.append(m.predict(te[FE]))
    te["rank"] = np.mean(ps, 0)
    out.append(te); print(a.date(), len(tr), len(te), te.love.sum(), flush=True)
D = pd.concat(out).reset_index(drop=True); D["alb"] = D.ctype == "album"; D.to_pickle("/home/user/Listener/taste-model/.cache/cr2/roll.pkl")
M = ["gbm", "song_only", "reg", "heads", "ctxfix", "rank"]
D2 = D.copy(); D2["ctx"] = D2.ctx.where(D2.ctx_era, "")
R = evaluate(D2, M, B=500); pd.set_option("display.width", 250); print(R.to_string(index=False))
print("pairs M2", conc(D2.love.values[D2.ctx.values != ""], np.zeros((D2.ctx.values != "").sum()), D2.ctx.values[D2.ctx.values != ""])[1], "n", len(D2), "pos", D2.love.sum())
R.to_csv("/home/user/Listener/taste-model/.cache/cr2/roll_table.csv", index=False)
