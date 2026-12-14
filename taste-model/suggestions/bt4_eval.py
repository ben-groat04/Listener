"""Train on cutoffs <= 2026-04-01, evaluate on cutoffs >= 2026-06-01. Fixed small hyperparameters, no tuning."""
import sys, warnings; warnings.filterwarnings("ignore")
from bt4_learn import *
LAB = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].startswith("y") else "y5"
tr = D[D.cut <= TRAIN_MAX].reset_index(drop=True); te = D[D.cut >= TEST_MIN].reset_index(drop=True)
def fit_bin(X, y):
    m = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=200, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5, random_state=0, verbose=-1)
    return m.fit(X, y)
def fit_rank(df, lab):
    rs = np.random.RandomState(0); parts = []
    for c, g in df.groupby("cut"):
        pos = g[g[lab] == 1]; neg = g[g[lab] == 0]
        hard = neg.nlargest(1500, "a365"); rnd = neg.sample(min(2500, len(neg)), random_state=0)
        parts.append(pd.concat([pos, hard, rnd]).drop_duplicates("key"))
    s = pd.concat(parts); grp = s.groupby("cut", sort=False).size().values
    m = lgb.LGBMRanker(n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5, random_state=0, verbose=-1, lambdarank_truncation_level=100)
    return m.fit(s[F], s[lab], group=grp)
z = lambda x: (x - x.mean()) / (x.std() + 1e-9)
def handset(g):
    return z(np.log1p(g.a365)) + .5 * z(g.lr) + 2.0 * g.is_new
def handset2(g):  # + within-artist release recency
    return handset(g) - .5 * z(np.log1p(g.relrank))
if __name__ == '__main__':
    mb = fit_bin(tr[F], tr[LAB]); mr = fit_rank(tr, LAB)
    te["bin"] = mb.predict_proba(te[F])[:, 1]; te["rank"] = mr.predict(te[F])
    # no-seasonal variant of final (seasonal tracks excluded from candidate list by rule)
    rows = []; sc = {}
    for c, g in te.groupby("cut"):
        S = {"random": pd.Series(np.random.RandomState(1).rand(len(g)), index=g.index), "handset": handset(g), "handset+recency": handset2(g), "gbm_binary": g.bin, "gbm_lambdarank": g["rank"]}
        for n, s in S.items():
            o = s.rank(ascending=False, method="first"); r = o[g[LAB] == 1].values; N = len(g); T = int(g[LAB].sum())
            rows.append(dict(cut=c.strftime("%Y-%m-%d"), ranker=n, pool=N, targets=T, top30=int((r <= 30).sum()), top100=int((r <= 100).sum()), top300=int((r <= 300).sum()), med_pct=float(np.median(r) / N * 100) if T else np.nan, pcts=list(np.round(r / N * 100, 1))))
    R = pd.DataFrame(rows)
    T = R.groupby("ranker").agg(targets=("targets", "sum"), top30=("top30", "sum"), top100=("top100", "sum"), top300=("top300", "sum"), cutoffs=("cut", "size"))
    allp = R.groupby("ranker").pcts.apply(lambda x: float(np.median(sum(x, [])))); T["median_pct"] = allp; T["prec30_%"] = (T.top30 / (30 * T.cutoffs) * 100).round(2)
    T = T.loc[["random", "handset", "handset+recency", "gbm_binary", "gbm_lambdarank"]]
    print(LAB); print(R.drop(columns="pcts").pivot(index="cut", columns="ranker", values="top30")[T.index.tolist()].to_string()); print(T.to_string())
    imp = pd.Series(mb.booster_.feature_importance("gain"), index=F); imp = (imp / imp.sum() * 100).round(1).sort_values(ascending=False)
    impr = pd.Series(mr.booster_.feature_importance("gain"), index=F); impr = (impr / impr.sum() * 100).round(1).sort_values(ascending=False)
    print("binary importance", imp.head(12).to_dict()); print("rank importance", impr.head(12).to_dict())
    R.drop(columns="pcts").to_csv(CACHE + f"eval4_{LAB}.csv", index=False); T.to_csv(CACHE + f"eval4_tot_{LAB}.csv"); imp.to_csv(CACHE + f"imp4_{LAB}.csv")
    te.to_pickle(CACHE + f"te4_{LAB}.pkl")
    # ablation: no artist-level features (track features only) and no seasonal/month
