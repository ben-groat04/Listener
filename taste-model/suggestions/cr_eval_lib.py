"""shared metrics for cr_eval.py / cr_rep.py (see cr_eval.py for the decision rule)"""
import numpy as np, pandas as pd
def z(x): x = pd.Series(np.asarray(x, float)); return ((x - x.mean()) / x.std()).fillna(0).values
def conc(y, s, g):
    num = den = 0.0
    for k in np.unique(g):
        i = g == k; yy = y[i]; ss = s[i]; p = ss[yy == 1]; q = ss[yy == 0]
        if len(p) and len(q): num += (p[:, None] > q[None, :]).sum() + .5 * (p[:, None] == q[None, :]).sum(); den += len(p) * len(q)
    return num, den
def m_all(y, s, d): n, dn = conc(y, s, np.zeros(len(y))); return n / dn
def m_ctx(y, s, d):
    i = d["ctx"].values != ""; n, dn = conc(y[i], s[i], d["ctx"].values[i]); return n / dn if dn else np.nan
def m_art(y, s, d): n, dn = conc(y, s, d.pa.values); return n / dn if dn else np.nan
def m_nalb(y, s, d): i = ~d.alb.values; n, dn = conc(y[i], s[i], np.zeros(i.sum())); return n / dn
MET = {"M1_all": m_all, "M2_reach_matched": m_ctx, "M3_within_artist": m_art, "M4_not_album": m_nalb}
def pairs(T): i = T.ctx.values != ""; return conc(T.love.values[i], np.zeros(i.sum()), T.ctx.values[i])[1]
def evaluate(T, M, metrics=tuple(MET), B=1000, ref="gbm"):
    rng = np.random.default_rng(0); arts = T.pa.unique(); idx = {a: np.where(T.pa.values == a)[0] for a in arts}; y = T.love.values; S = {m: T[m].values for m in M}
    pt = {(m, k): MET[k](y, S[m], T) for m in M for k in metrics}; R = {k: [] for k in pt}
    for _ in range(B):
        ii = np.concatenate([idx[a] for a in rng.choice(arts, len(arts))]); d = T.iloc[ii].reset_index(drop=True)
        for m in M:
            for k in metrics: R[(m, k)].append(MET[k](y[ii], S[m][ii], d))
    R = {k: np.array(v) for k, v in R.items()}; rows = []
    for m in M:
        r = {"method": m}
        for k in metrics:
            r[k] = f"{pt[(m,k)]:.3f} [{np.nanpercentile(R[(m,k)],10):.3f}, {np.nanpercentile(R[(m,k)],90):.3f}]"
            if m != ref: dl = R[(m, k)] - R[(ref, k)]; r["d_" + k] = f"{pt[(m,k)]-pt[(ref,k)]:+.3f} [{np.nanpercentile(dl,10):+.3f}, {np.nanpercentile(dl,90):+.3f}]"
        rows.append(r)
    return pd.DataFrame(rows)
