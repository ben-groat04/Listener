"""LIKE-MODEL evaluation + SUGGESTIONS-3. Run: python like_eval.py  -> prints tables, writes .cache/like/results.json and SUGGESTIONS-3.md"""
import json, warnings; warnings.filterwarnings("ignore")
import like_model as L
from like_model import *
from scipy.stats import rankdata
PARAMS = dict(n_estimators=250, learning_rate=0.03, num_leaves=8, min_child_samples=40, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, verbose=-1, n_jobs=4)
def fit_pred(tr, te, y, feats=FEATS):
    ps = []
    for sd in range(5):
        m = lgb.LGBMClassifier(random_state=sd, **PARAMS).fit(tr[feats], tr[y]); ps.append(m.predict_proba(te[feats])[:, 1])
    return np.mean(ps, 0), m
def auc(y, s):
    y = np.asarray(y); r = rankdata(s); n1 = y.sum(); n0 = len(y) - n1
    return np.nan if n1 == 0 or n0 == 0 else (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
def boot(df, ycol, cols, B=1000, seed=0):
    """artist-cluster bootstrap: AUC per score column, and paired deltas vs first column."""
    rng = np.random.default_rng(seed); arts = df.pa.unique(); idx = {a: np.where(df.pa.values == a)[0] for a in arts}
    y = df[ycol].values; S = {c: df[c].values for c in cols}; res = {c: [] for c in cols}
    for _ in range(B):
        ii = np.concatenate([idx[a] for a in rng.choice(arts, len(arts))])
        for c in cols: res[c].append(auc(y[ii], S[c][ii]))
    out = {}
    for c in cols:
        r = np.array(res[c]); out[c] = (auc(y, S[c]), np.nanpercentile(r, 10), np.nanpercentile(r, 90))
    for c in cols[1:]:
        dl = np.array(res[c]) - np.array(res[cols[0]]); out["d_" + c] = (out[c][0] - out[cols[0]][0], np.nanpercentile(dl, 10), np.nanpercentile(dl, 90))
    return out
def z(s): s = pd.Series(s); return ((s - s.mean()) / s.std()).fillna(0)
def baselines(df):
    df = df.copy(); df["b_a365"] = np.log1p(df.a365)
    df["b_hand"] = z(np.log1p(df.a365)).values + .5 * z(df.lr.fillna(df.lr.median())).values + 2.0 * df.is_new.fillna(0).values
    return df
def run(y, ok, tag):
    D = X[X[ok]].copy(); tr = D[D.t0 < TRAIN_MAX]; te = D[D.t0 >= TRAIN_MAX].copy()
    te["gbm"], m = fit_pred(tr, te, y); te = baselines(te)
    te["gbm_nodz"] , _ = fit_pred(tr, te, y, [f for f in FEATS if f not in ("lr","lr_rel","prank","dur","relage","is_new","albn","albplayed","albfrac","nart","comp","has_dz")])
    out = {"n_train": len(tr), "pos_train": int(tr[y].sum()), "n_test": len(te), "pos_test": int(te[y].sum())}
    cols = ["b_a365", "b_hand", "gbm", "gbm_nodz"]
    out["all"] = boot(te, y, ["gbm", "b_a365", "b_hand", "gbm_nodz"]) ; 
    sub = {"never-played artist": te[te.art_new == 1], "played artist": te[te.art_new == 0], "Deezer-matched": te[te.has_dz == 1], "no Deezer match": te[te.has_dz == 0]}
    out["sub"] = {}
    for k, s in sub.items():
        out["sub"][k] = dict(n=len(s), pos=int(s[y].sum()), **{c: auc(s[y], s[c]) for c in ["gbm", "b_a365", "b_hand", "gbm_nodz"]}) if s[y].nunique() > 1 else dict(n=len(s))
        if k == "never-played artist" and s[y].nunique() > 1: out["sub"][k]["ci"] = boot(s, y, ["gbm", "b_a365", "b_hand"], B=500)
    imp = pd.Series(m.booster_.feature_importance("gain"), FEATS); out["imp"] = (imp / imp.sum()).sort_values(ascending=False).head(12).round(3).to_dict()
    # permutation importance on held-out
    base = auc(te[y], te.gbm); pim = {}
    rng = np.random.default_rng(0); mdl = [lgb.LGBMClassifier(random_state=sd, **PARAMS).fit(tr[FEATS], tr[y]) for sd in range(3)]
    f = lambda T: np.mean([q.predict_proba(T[FEATS])[:, 1] for q in mdl], 0); b0 = auc(te[y], f(te))
    for c in FEATS:
        dl = []
        for r in range(3):
            T = te.copy(); T[c] = rng.permutation(T[c].values); dl.append(b0 - auc(T[y], f(T)))
        pim[c] = np.mean(dl)
    out["perm"] = pd.Series(pim).sort_values(ascending=False).head(10).round(4).to_dict()
    out["love_rate_test"] = te[y].mean(); out["te"] = te; return out
if __name__ == "__main__":
    R = {}
    for y, ok in (("love", "love_ok"), ("kept", "kept_ok")):
        R[y] = run(y, ok, y); r = R[y]
        print("=== label", y, {k: r[k] for k in ("n_train", "pos_train", "n_test", "pos_test", "love_rate_test")})
        for k, v in r["all"].items(): print("  ", k, np.round(v, 3))
        for k, v in r["sub"].items(): print("  sub", k, {a: (np.round(b, 3) if not isinstance(b, dict) else {x: np.round(w, 3) for x, w in b.items()}) for a, b in v.items()})
        print("  gain", r["imp"]); print("  perm", r["perm"])
    # MERT feasibility
    json.dump({y: {k: v for k, v in R[y].items() if k != "te"} for y in R}, open(OUT + "results.json", "w"), default=lambda o: float(o) if hasattr(o, "item") else str(o), indent=1)
