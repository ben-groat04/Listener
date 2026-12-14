"""PLAYLIST-COOC eval. Song co-occurrence graph from cached Deezer public playlists (pl_fetch.py); score = sum over loved seeds (love_t < t) of
shrunk NPMI(seed, candidate) [factor co/(co+K), K=5]; variant = plain co-occurrence count. Held-out AUC (artist-cluster bootstrap, as like_eval.boot),
combination z(GBM)+z(score), backtest recall at 2026-11-20. Run: python pl_eval.py -> .cache/dzpl/eval.json"""
import sys, os, json, glob, math, collections, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/Listener/taste-model")
from evalkit import data
from like_eval import boot, auc
from bt_common import norm
import pl_fetch as PF
from song_lb import clean
K = 5.0; MAXP = 300; JAC = 0.8
CD = PF.ROOT + ".cache/song/"; F = pd.read_pickle(CD + "firsts.pkl"); H = pd.read_pickle(CD + "heldout.pkl"); P = pd.read_pickle(CD + "plays_small.pkl")
sk = data.song_key
def key(a, t): return (norm(a), sk(clean(t)))
# ---- playlists
hits, meta = PF.hit_table(); sel, nok = PF.chosen(hits, meta)
raw = {}; nf = 0
for i in sel:
    p = PF.path(PF.turl(i))
    if not os.path.exists(p): nf += 1; continue
    j = json.load(open(p)); ks = set()
    for t in (j or {}).get("data", []):
        try: ks.add(key(t["artist"]["name"], t["title"]))
        except Exception: pass
    if 2 <= len(ks) <= MAXP: raw[i] = frozenset(ks)
# near-duplicate removal: exact, then Jaccard >= JAC against earlier playlists sharing a track
inv = collections.defaultdict(list); keep = []; seen = set(); dups = 0
for i, s in sorted(raw.items(), key=lambda x: (-len(hits[x[0]]), x[0])):
    if s in seen: dups += 1; continue
    cand = set()
    for k in list(s)[:12]: cand.update(inv[k][-50:])
    if any(len(s & raw[c]) / len(s | raw[c]) >= JAC for c in cand): dups += 1; continue
    seen.add(s); keep.append(i)
    for k in list(s)[:12]: inv[k].append(i)
PL = [raw[i] for i in keep]; N = len(PL)
cnt = collections.Counter(k for s in PL for k in s)
print(dict(selected=len(sel), not_fetched=nf, fetched_ok=len(raw), near_dups=dups, used=N, distinct_songs=len(cnt), tracks_total=sum(len(s) for s in PL)))
# ---- seeds
SD = F[F.love == 1].copy(); SD["key"] = [key(a, t) for a, t in zip(SD.artist, SD.title)]
SD = SD.drop_duplicates("key"); skey = dict(zip(SD.key, SD.love_t)); sart = {k: k[0] for k in SD.key}
seedset = set(skey); co = collections.defaultdict(collections.Counter)
for s in PL:
    sp = [k for k in s if k in seedset]
    for a in sp:
        for t in s:
            if t != a: co[a][t] += 1
print("seeds in graph", len(co), "of", len(seedset), "pairs", sum(len(v) for v in co.values()))
def pair_npmi(a, t, c):
    pst = c / N; ps = cnt[a] / N; pt = cnt[t] / N
    if pst >= 1: return 0.0
    return math.log(pst / (ps * pt)) / (-math.log(pst)) * (c / (c + K))
def score(ck, tt, cross=False):
    """-> (npmi_sum, count_sum, n_seeds_cooccurring)"""
    ns = cs = 0.0; m = 0
    for a, lt in skey.items():
        if lt >= tt or a == ck or a not in co: continue
        if cross and a[0] == ck[0]: continue
        c = co[a].get(ck, 0)
        if c: ns += pair_npmi(a, ck, c); cs += c; m += 1
    return ns, cs, m
# ---- (a) held-out
res = [score(key(r.artist, r.title), r.t0) for r in H.itertuples()]; resx = [score(key(r.artist, r.title), r.t0, True) for r in H.itertuples()]
H["npmi"] = [x[0] for x in res]; H["cnt"] = [x[1] for x in res]; H["nseed"] = [x[2] for x in res]
H["npmi_x"] = [x[0] for x in resx]; H["cnt_x"] = [x[1] for x in resx]; H["nseed_x"] = [x[2] for x in resx]
def zs(x): x = pd.Series(np.asarray(x, float)); return ((x - x.mean()) / x.std()).fillna(0).values
sl = lambda v: np.sign(v) * np.log1p(10 * np.abs(v))
H["npmi_l"] = sl(H.npmi); H["cnt_l"] = np.log1p(H.cnt); H["npmi_xl"] = sl(H.npmi_x); H["cnt_xl"] = np.log1p(H.cnt_x)
H["c_npmi"] = zs(H.gbm) + zs(H.npmi_l); H["c_cnt"] = zs(H.gbm) + zs(H.cnt_l); H["c_npmi_x"] = zs(H.gbm) + zs(H.npmi_xl)
cols = ["gbm", "npmi", "cnt", "c_npmi", "c_cnt", "npmi_x", "cnt_x", "c_npmi_x"]
B = boot(H, "love", cols)
out = dict(playlists=N, heldout_n=len(H), pos=int(H.love.sum()), boot={k: [float(x) for x in v] for k, v in B.items()})
for k, v in B.items(): print(k, [round(float(x), 3) for x in v])
for nm, c in [("npmi", "nseed"), ("npmi_x", "nseed_x")]:
    cv = H[H[c] > 0]; out["cov_" + nm] = dict(n=len(cv), share=len(cv) / len(H), love_rate=float(cv.love.mean()) if len(cv) else None, love_rate_uncovered=float(H[H[c] == 0].love.mean()),
        auc_score=float(auc(cv.love, cv[nm])) if cv.love.nunique() > 1 else None, auc_gbm=float(auc(cv.love, cv.gbm)) if cv.love.nunique() > 1 else None, auc_cnt=float(auc(cv.love, cv[nm.replace("npmi", "cnt")])) if cv.love.nunique() > 1 else None)
    print(nm, out["cov_" + nm])
# ---- (b) backtest
C0 = pd.Timestamp("2026-11-20"); pre = P[P.t < C0]
T = pd.read_csv(PF.ROOT + ".cache/bt2/targets.csv"); tk = {(norm(a), t): ti for a, t, ti in zip(T.artist, T.tk, T.title)}
NMA = {int(k): v for k, v in json.load(open(PF.ROOT + ".cache/bt2/artist_names.json")).items()}
pk = pre.drop_duplicates(["pa", "tk"]); played = set((norm(NMA.get(a)), k) for a, k in zip(pk.pa, pk.tk))
sd = [a for a, lt in skey.items() if lt < C0 and a in co]; vn = collections.defaultdict(float); vc = collections.defaultdict(float)
for a in sd:
    for t, c in co[a].items():
        if t == a or t in played: continue
        vn[t] += pair_npmi(a, t, c); vc[t] += c
bt = dict(seeds_in_graph=len(sd), pool=len(vn), targets_total=len(tk))
for nm, v in [("npmi", vn), ("cnt", vc)]:
    R = sorted(v.items(), key=lambda x: -x[1]); rk = {k: i + 1 for i, (k, _) in enumerate(R)}
    tr = {ti + " | " + k[0]: rk.get(k) for k, ti in tk.items()}
    bt[nm] = dict(top500=sum(1 for r in tr.values() if r and r <= 500), top2000=sum(1 for r in tr.values() if r and r <= 2000), in_pool=sum(1 for r in tr.values() if r), ranks=tr)
    print(nm, {k: v2 for k, v2 in bt[nm].items() if k != "ranks"})
out["backtest"] = bt; print(bt["npmi"]["ranks"])
json.dump(out, open(PF.ROOT + ".cache/dzpl/eval.json", "w"), indent=1, default=float)
