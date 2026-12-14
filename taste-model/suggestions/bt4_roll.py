"""Robustness: rolling-origin (train on cutoffs >=6wk before test block), more cutoffs. Binary GBM vs hand-set, label y5."""
import warnings; warnings.filterwarnings("ignore")
from bt4_learn import *
from bt4_eval import fit_bin, handset, handset2
blocks = [("2024-07-01", "2025-01-01"), ("2025-01-01", "2025-07-01"), ("2025-07-01", "2026-01-01"), ("2026-01-01", "2026-06-01")]
tot = {}; 
for a, b in blocks:
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    tr = D[D.cut <= a - pd.Timedelta(weeks=7)]; te = D[(D.cut >= a) & (D.cut < b)].copy()
    m = fit_bin(tr[F], tr.y5); te["bin"] = m.predict_proba(te[F])[:, 1]
    for c, g in te.groupby("cut"):
        S = {"random": pd.Series(np.random.RandomState(1).rand(len(g)), index=g.index), "handset": handset(g), "gbm_binary": g.bin}
        for n, s in S.items():
            o = s.rank(ascending=False, method="first"); r = o[g.y5 == 1].values
            t = tot.setdefault(n, dict(T=0, t30=0, t100=0, t300=0, k=0, pct=[])); t["T"] += len(r); t["t30"] += (r <= 30).sum(); t["t100"] += (r <= 100).sum(); t["t300"] += (r <= 300).sum(); t["k"] += 1; t["pct"] += list(r / len(g) * 100)
for n, t in tot.items(): print(n, {k: (round(float(np.median(v)), 1) if k == "pct" else v) for k, v in t.items()})
