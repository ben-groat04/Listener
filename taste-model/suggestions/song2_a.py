"""SONG-LEVEL-2 test A: popularity normalisations of the ListenBrainz song-similarity votes (fixed a priori, no tuning).
 raw  : sum over loved seeds of weight x scaled similarity (SONG-LEVEL.md score, forward + reverse)
 pmi  : each vote divided by df(neighbour) = number of cached seed lists (all cached similar-recordings lists, label-free) in which that song is a neighbour
 idf  : each vote times log(N/df(neighbour)), N = number of non-empty cached lists
 neg  : raw votes of loved seeds minus raw votes of NON-loved first listens (2025-01-01.., label known = first + 90 d < t), same weights/decay
Held-out: 359 first listens >= 2026-06-01 (99 loved). Backtest: 2026-11-20 cutoff, 16 targets, pool = unplayed candidates with a vote from a loved seed.
Run: python song2_a.py -> .cache/song2/a.json"""
import json, sys, warnings, collections, os; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
sys.argv = sys.argv[:1]
sys.path.insert(0, "/home/user/Listener/taste-model")
from evalkit import data
import song_lb as S
from like_eval import boot, auc
from bt_common import norm
CD = S.CD; F = pd.read_pickle(CD + "firsts.pkl"); H = pd.read_pickle(CD + "heldout.pkl"); P = pd.read_pickle(CD + "plays_small.pkl")
sk = data.song_key
def key(artist, title): return (norm(artist), sk(S.clean(title)))
def lst(artist, title):
    if not isinstance(artist, str) or not isinstance(title, str): return None
    m = S.ACR.d.get(artist + "||" + S.clean(title)); s = S.SIM.d.get(S.ALGO + "|" + m) if m else None
    if not s: return None
    mx = max(x[1] for x in s) or 1
    return [(key(x[3], x[2]), x[1] / mx) for x in s]
def seedset(df):
    df = df.copy(); df["nb"] = [lst(a, t) or [] for a, t in zip(df.artist, df.title)]; df["key"] = [key(a, t) for a, t in zip(df.artist, df.title)]
    return df[df.nb.map(len) > 0]
POS = seedset(F[F.love == 1]); NEG = seedset(F[(F.love == 0) & (F.t0 >= "2025-01-01")])
# document frequency over every cached list (loved, non-loved, held-out; label-free)
allf = F[F.t0 >= "2020-01-01"]; df_c = collections.Counter(); N = 0
for a, t in set(zip(allf.artist, allf.title)) | set(zip(H.artist, H.title)):
    l = lst(a, t)
    if l: N += 1; df_c.update(set(k for k, _ in l))
print("lists", N, "distinct neighbours", len(df_c), "pos seeds", len(POS), "neg seeds", len(NEG))
MULT = {"raw": lambda k: 1.0, "pmi": lambda k: 1.0 / max(df_c.get(k, 1), 1), "idf": lambda k: float(np.log(N / max(df_c.get(k, 1), 1)))}
def seeds_at(S_, t, tcol):
    s = S_[(S_[tcol] < t)]; return s, 0.5 ** ((t - s[tcol]).dt.days.values / 365.0)
def score_cand(cands_nb, ck, seeds, w, mult):
    """forward (candidate ck in a seed's list) + reverse (a seed in the candidate's list), as song_eval.py; each vote times mult(neighbour key)"""
    fv = 0.0
    for nbs, wi, kk in zip(seeds.nb, w, seeds.key):
        if kk == ck: continue
        best = max([sc for k2, sc in nbs if k2 == ck], default=0.0)
        if best: fv += wi * best * mult(ck)
    rv = 0.0
    if cands_nb:
        seedw = {kk: wi for kk, wi in zip(seeds.key, w)}; got = {}
        for k2, sc in cands_nb:
            if k2 in seedw and k2 != ck: got[k2] = max(got.get(k2, 0), sc)
        rv = sum(seedw[k2] * v * mult(k2) for k2, v in got.items())
    return fv + rv
rows = {v: [] for v in ("raw", "pmi", "idf", "neg")}
for r in H.itertuples():
    ck = key(r.artist, r.title); cnb = lst(r.artist, r.title); t = r.t0
    sp, wp = seeds_at(POS, t, "love_t"); sn, wn = seeds_at(NEG, t - pd.Timedelta(days=0), "mat")
    for v in ("raw", "pmi", "idf"): rows[v].append(score_cand(cnb, ck, sp, wp, MULT[v]))
    rows["neg"].append(rows["raw"][-1] - score_cand(cnb, ck, sn, wn, MULT["raw"]))
for v in rows: H[v] = rows[v]
H["love"] = H.love.astype(int)
res = {}; cols = ["gbm", "raw", "pmi", "idf", "neg"]
B = boot(H, "love", cols)
B2 = boot(H, "love", ["raw", "pmi", "idf", "neg"])
for v in cols[1:]:
    c = H[H[v] != 0]
    res[v] = dict(auc=B[v], d_gbm=B["d_" + v] if v != "gbm" else None, coverage=int((H[v] != 0).sum()), n=len(H), love_rate_cov=float(c.love.mean()) if len(c) else None,
                  auc_cov=float(auc(c.love, c[v])) if c.love.nunique() > 1 else None, auc_gbm_cov=float(auc(c.love, c.gbm)) if c.love.nunique() > 1 else None,
                  d_raw=B2["d_" + v] if v != "raw" else None)
res["gbm"] = dict(auc=B["gbm"])
for k, v in res.items(): print(k, {a: (np.round(b, 3).tolist() if isinstance(b, (tuple, list, np.ndarray)) else (round(b, 3) if isinstance(b, float) else b)) for a, b in v.items()})
# ---- backtest at 2026-11-20
C0 = pd.Timestamp("2026-11-20"); pre = P[P.t < C0]
T = pd.read_csv("/home/user/Listener/taste-model/.cache/bt2/targets.csv"); tkeys = {(norm(a), tk): t for a, tk, t in zip(T.artist, T.tk, T.title)}
NMA = {int(k): v for k, v in json.load(open("/home/user/Listener/taste-model/.cache/bt2/artist_names.json")).items()}
pk = pre.drop_duplicates(["pa", "tk"]); played = set((norm(NMA.get(a)), k) for a, k in zip(pk.pa, pk.tk))
sp, wp = seeds_at(POS, C0, "love_t"); sn, wn = seeds_at(NEG, C0, "mat")
def pool_votes(seeds, w, mult):
    vt = collections.defaultdict(float)
    for nbs, wi in zip(seeds.nb, w):
        seen = {}
        for k2, sc in nbs: seen[k2] = max(seen.get(k2, 0), sc)
        for k2, sc in seen.items():
            if k2 not in played: vt[k2] += wi * sc * mult(k2)
    return vt
vraw = pool_votes(sp, wp, MULT["raw"]); vneg = pool_votes(sn, wn, MULT["raw"])
V = {"raw": vraw, "pmi": pool_votes(sp, wp, MULT["pmi"]), "idf": pool_votes(sp, wp, MULT["idf"]), "neg": {k: v - vneg.get(k, 0) for k, v in vraw.items()}}
bt = {}
for v, vt in V.items():
    R = sorted(vt.items(), key=lambda x: -x[1]); rank = {k: i + 1 for i, (k, _) in enumerate(R)}
    tg = {t + " | " + k[0]: rank.get(k) for k, t in tkeys.items()}
    bt[v] = dict(pool=len(R), top500=sum(1 for x in tg.values() if x and x <= 500), top2000=sum(1 for x in tg.values() if x and x <= 2000), in_pool=sum(1 for x in tg.values() if x), ranks={k: x for k, x in tg.items() if x})
    print(v, {k: x for k, x in bt[v].items() if k != "ranks"}, bt[v]["ranks"])
print("seeds", len(sp), "neg seeds", len(sn))
json.dump(dict(res=res, bt=bt, lists=N, pos_seeds=len(POS), neg_seeds=len(NEG), bt_seeds=len(sp), bt_neg=len(sn)), open(CD.replace("/song/", "/song2/") + "a.json" if os.path.isdir(CD.replace("/song/", "/song2/")) else CD + "a.json", "w"), indent=1, default=float)
