"""COLD-REVIEW step 3: reach-controlled comparison of all methods on the 359 held-out first listens (>= 2026-06-01, 99 loved).
DECISION RULE (fixed before any result was looked at):
 Metrics  M1 overall AUC (as in earlier docs); M2 reach-matched AUC = pairs (loved, not loved) that share the SAME first-play contextId (playlist/album/artist URI; songs with no context are
   excluded), pooled over contexts; M3 within-artist AUC = pairs sharing the artist (artist features cannot separate them); M4 AUC on first listens NOT reached via an album context.
 Primary = M2. Artist-cluster bootstrap (1000, seed 0), paired deltas, 80% intervals.
 A method beats the GBM iff its paired M2 delta lower 80% bound > 0. A combination (z-sum, equal weights) is kept iff M2 delta lower80 > 0 and M1 delta lower80 > -0.02.
 The 'reach concern' holds iff (art_only - song_only) is clearly larger on M1 than on M2 (paired difference-of-differences lower 80% > 0).
Run: python cr_eval.py -> .cache/cr/eval.json"""
import sys, json, warnings; warnings.filterwarnings("ignore")
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
from scipy.stats import rankdata
T = pd.read_pickle("/home/user/Listener/taste-model/.cache/cr/scores.pkl").reset_index(drop=True)
def z(x): x = pd.Series(np.asarray(x, float)); return ((x - x.mean()) / x.std()).fillna(0).values
T["comb_gbm_audio"] = z(T.gbm) + z(T.audio); T["comb_song_audio"] = z(T.song_only) + z(T.audio); T["comb_gbm_lb"] = z(T.gbm) + z(np.log1p(T.lb_neg.clip(lower=0)))
for _m in ("mert_raw", "mert_demean", "mert_knn", "mert_knn_demean"): T["comb_gbm_" + _m] = z(T.gbm) + z(T[_m])
T["pop"] = -T.lr.fillna(T.lr.median()); T["rand"] = np.random.default_rng(0).random(len(T))
T["ctx"] = T.contextId.fillna(""); T["alb"] = (T.ctype == "album")
def conc(y, s, g):
    """concordant pairs/ties within groups g -> (num, den)"""
    num = den = 0.0
    for k in np.unique(g):
        i = g == k; yy = y[i]; ss = s[i]; p = ss[yy == 1]; q = ss[yy == 0]
        if len(p) and len(q):
            c = (p[:, None] > q[None, :]).sum() + .5 * (p[:, None] == q[None, :]).sum(); num += c; den += len(p) * len(q)
    return num, den
def m_all(y, s, d): n, dn = conc(y, s, np.zeros(len(y))); return n / dn
def m_ctx(y, s, d):
    i = d["ctx"].values != ""; n, dn = conc(y[i], s[i], d["ctx"].values[i]); return n / dn if dn else np.nan
def m_art(y, s, d): n, dn = conc(y, s, d.pa.values); return n / dn if dn else np.nan
def m_nalb(y, s, d): i = ~d.alb.values; n, dn = conc(y[i], s[i], np.zeros(i.sum())); return n / dn
MET = {"M1_all": m_all, "M2_reach_matched": m_ctx, "M3_within_artist": m_art, "M4_not_album": m_nalb}
M = ["gbm", "song_only", "art_only", "audio", "lb_raw", "lb_neg", "comb_gbm_audio", "comb_song_audio", "comb_gbm_lb", "mert_raw", "mert_demean", "mert_knn", "mert_knn_demean", "comb_gbm_mert_raw", "comb_gbm_mert_demean", "comb_gbm_mert_knn", "comb_gbm_mert_knn_demean", "pop", "rand"]
rng = np.random.default_rng(0); arts = T.pa.unique(); idx = {a: np.where(T.pa.values == a)[0] for a in arts}
y = T.love.values; S = {m: T[m].values for m in M}
pt = {(m, k): f(y, S[m], T) for m in M for k, f in MET.items()}
B = {k: [] for k in pt}
for _ in range(1000):
    ii = np.concatenate([idx[a] for a in rng.choice(arts, len(arts))]); d = T.iloc[ii].reset_index(drop=True); yy = y[ii]
    for m in M:
        for k, f in MET.items(): B[(m, k)].append(f(yy, S[m][ii], d))
B = {k: np.array(v) for k, v in B.items()}
def iv(a): return np.nanpercentile(a, 10), np.nanpercentile(a, 90)
rows = []
for m in M:
    r = {"method": m}
    for k in MET:
        lo, hi = iv(B[(m, k)]); r[k] = f"{pt[(m,k)]:.3f} [{lo:.3f}, {hi:.3f}]"
        if m != "gbm": dl = B[(m, k)] - B[("gbm", k)]; lo, hi = iv(dl); r["d_" + k] = f"{pt[(m,k)]-pt[('gbm',k)]:+.3f} [{lo:+.3f}, {hi:+.3f}]"
    rows.append(r)
R = pd.DataFrame(rows); print(R[["method"] + list(MET)].to_string(index=False)); print(); print(R[["method"] + ["d_" + k for k in MET]].to_string(index=False))
# reach concern: (art_only - song_only) on M1 vs M2 / M4
for k in ("M2_reach_matched", "M3_within_artist", "M4_not_album"):
    dd = (B[("art_only", "M1_all")] - B[("song_only", "M1_all")]) - (B[("art_only", k)] - B[("song_only", k)])
    pt_ = (pt[("art_only", "M1_all")] - pt[("song_only", "M1_all")]) - (pt[("art_only", k)] - pt[("song_only", k)]); print("concern M1 vs", k, "diff-of-diff", round(pt_, 3), np.round(iv(dd), 3))
print("pairs: M2", conc(y[T.ctx.values != ""], np.zeros((T.ctx.values != "").sum()), T.ctx.values[T.ctx.values != ""])[1], "M3", conc(y, np.zeros(len(y)), T.pa.values)[1])
R.to_csv("/home/user/Listener/taste-model/.cache/cr/eval_table.csv", index=False)
