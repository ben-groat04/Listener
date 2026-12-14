"""SUGGESTIONS-3: refit on all matured first listens (label love), score candidate pool, write SUGGESTIONS-3.md"""
import warnings; warnings.filterwarnings("ignore")
from like_eval import *
D = X[X.love_ok]; Xte = None
tot = d.groupby("pa").size(); seeds = set(tot[tot >= 10].index)
played_nm = set(d.key); played_id = set(zip(d.tk, d.pa))
C = P.reset_index(); C["tkey"] = C.k2.map(lambda k: k[0])
C = C[C.seed.isin(seeds) & ~(C.rdt > NOW)]
C = C[[ (k not in played_nm) and ((t, s) not in played_id) for k, t, s in zip(C.key, C.tkey, C.seed)]]
bad = (C.seasonal + C.live + C.remix + C.remast + C.cover + C.comp) > 0
print("pool before/after flag drop", len(C), (~bad).sum()); C = C[~bad].copy()
rows = []
for r in C.itertuples():
    f = feats(r.seed, r.tkey, NOW, f"{r.title} {r.albt}"); f["seed"] = r.seed; rows.append(f)
Z = pd.DataFrame(rows, index=C.index)
Z["score"], m = fit_pred(D, Z, "love")
for c in ("title", "artist", "albt", "rd", "link", "dz"): Z[c] = C[c]
Z["a365"] = Z.a365.astype(int); Z["year"] = Z.rd.str[:4]
Z.to_pickle(OUT + "cand_scored.pkl")
print(Z.score.describe()); thr = Z.score.quantile(.95); print("p95", thr, "disc share in top 100", (Z.nlargest(100, "score").a365 <= 20).mean(), "pool disc share", (Z.a365 <= 20).mean())
# select: top by score, max 2 per artist; >=8 discovery (a365<=20) if their score is in the pool's top 5%
Zs = Z.sort_values("score", ascending=False)
def pick(df, k, cnt):
    out = []
    for i, r in df.iterrows():
        if cnt.get(r.seed, 0) < 2: out.append(i); cnt[r.seed] = cnt.get(r.seed, 0) + 1
        if len(out) == k: break
    return out
cnt = {}; sel = pick(Zs, 30, cnt)
disc = Zs[(Zs.a365 <= 20) & (Zs.score >= thr)]
have = [i for i in sel if Z.loc[i, "a365"] <= 20]
if len(have) < 8:
    cnt2 = {}; 
    for i in have: cnt2[Z.loc[i, "seed"]] = cnt2.get(Z.loc[i, "seed"], 0) + 1
    need = pick(disc[~disc.index.isin(have)], 8 - len(have), cnt2); print("added discovery", len(need), "of needed", 8 - len(have))
    keep = [i for i in sel if i in have]; rest = [i for i in sel if i not in have]
    sel = keep + need + rest[: 30 - len(keep) - len(need)]
S = Z.loc[sel].sort_values("score", ascending=False)
S["bucket"] = np.where(S.a365 <= 20, "discovery (<=20 plays/365d)", "familiar (>20 plays/365d)")
S.to_csv(OUT + "suggestions3.csv")
L_ = ["| # | Title | Artist | Album (year) | Artist plays 365d | Bucket | Score | Deezer |", "|---|---|---|---|---|---|---|---|"]
for n, (i, r) in enumerate(S.iterrows(), 1):
    L_.append(f"| {n} | {r.title} | {r.artist} | {r.albt} ({r.year}) | {r.a365} | {r.bucket} | {r.score:.2f} | [link]({r.link}) |")
open(OUT + "table.md", "w").write("\n".join(L_)); print("\n".join(L_)); print((S.a365 <= 20).sum(), "discovery")
