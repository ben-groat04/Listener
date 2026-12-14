"""SONG-LEVEL step 3: song-similarity score = similarity-weighted votes from the owner's loved songs (ListenBrainz labs similar-recordings).
(a) held-out AUC of vote score vs current GBM (+ equal-weight z combination, fixed in advance), artist-cluster bootstrap.
(b) recall of the 16 BACKTEST-2 targets at the 2026-11-20 cutoff among top 500 / 2000 candidates.
Seed weight = 0.5**(age_days/365) since the song's love-time (when the label was first met using plays so far). Neighbour score normalised by the top score in its list.
Run: python song_eval.py -> .cache/song/eval.json"""
import json, sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, collections
sys.path.insert(0, "/home/user/Listener/taste-model")
from evalkit import data
import song_lb as S
from like_eval import boot, auc
from bt_common import norm
CD = S.CD; F = pd.read_pickle(CD + "firsts.pkl"); H = pd.read_pickle(CD + "heldout.pkl"); P = pd.read_pickle(CD + "plays_small.pkl")
sk = data.song_key
def key(artist, title): return (norm(artist), sk(S.clean(title)))
import os
A2 = "session_based_days_7500_session_300_contribution_5_threshold_15_limit_50_skip_30_top_n_listeners_1000"
ALGOS = [S.ALGO, A2] if os.environ.get("UNION") else [S.ALGO]
def sims(artist, title):
    """-> (mbid, list of (neighbour mbid, score normalised to the list's top = 1, title, artist)); union over ALGOS"""
    m = S.ACR.d.get(artist + "||" + S.clean(title)); out = []
    if m:
        for al in ALGOS:
            s = S.SIM.d.get(al + "|" + m) or []
            mx = max([x[1] for x in s] or [1]) or 1; out += [(x[0], x[1] / mx, x[2], x[3]) for x in s]
    return (m or None, out or None)
# ---- seeds
SD = F[F.love == 1].copy(); rows = []
for r in SD.itertuples():
    m, s = sims(r.artist, r.title)
    nb = []
    if s: nb = [(key(x[3], x[2]), x[1], x[0]) for x in s]
    rows.append((m, nb))
SD["mbid"] = [x[0] or None for x in rows]; SD["nb"] = [x[1] for x in rows]; SD["key"] = [key(a, t) for a, t in zip(SD.artist, SD.title)]
cov = dict(loved_seeds=len(SD), mapped=int(SD.mbid.notna().sum()), with_sims=int((SD.nb.map(len) > 0).sum()), mean_nb=float(SD.nb.map(len)[SD.nb.map(len) > 0].mean()))
print(cov)
def seeds_at(t, half=365.0):
    s = SD[(SD.love_t < t) & (SD.nb.map(len) > 0)]
    return s, 0.5 ** ((t - s.love_t).dt.days.values / half)
# ---- (a) held-out
fw = []; rv = []; mapped = []
for r in H.itertuples():
    s, w = seeds_at(r.t0); ck = key(r.artist, r.title); m, cs = sims(r.artist, r.title); mapped.append(bool(m))
    fv = 0.0; rvv = 0.0
    for nbs, wi, kk in zip(s.nb, w, s.key):
        if kk == ck: continue
        best = max([x[1] for x in nbs if x[0] == ck], default=0.0); fv += wi * best
    if cs:
        seedw = {kk: wi for kk, wi in zip(s.key, w)}; got = {}
        for x in cs:
            k2 = key(x[3], x[2])
            if k2 in seedw and k2 != ck: got[k2] = max(got.get(k2, 0), x[1])
        rvv = sum(seedw[k2] * v for k2, v in got.items())
    fw.append(fv); rv.append(rvv)
H["fwd"] = fw; H["rev"] = rv; H["sim"] = H.fwd + H.rev; H["mapped"] = mapped
def zs(x): x = pd.Series(np.asarray(x, float)); return ((x - x.mean()) / x.std()).fillna(0).values
H["sim_l"] = np.log1p(10 * H.sim); H["comb"] = zs(H.gbm) + zs(H.sim_l)
B = boot(H, "love", ["gbm", "sim", "comb", "fwd", "rev"])
covered = H[H.sim > 0]
out = dict(cov=cov, heldout_n=len(H), pos=int(H.love.sum()), mapped=int(H.mapped.sum()), sim_nonzero=int((H.sim > 0).sum()), sim_nonzero_love_rate=float(covered.love.mean()), zero_love_rate=float(H[H.sim == 0].love.mean()),
           auc_covered_only=float(auc(covered.love, covered.sim)) if covered.love.nunique() > 1 else None, auc_gbm_covered=float(auc(covered.love, covered.gbm)) if covered.love.nunique() > 1 else None,
           boot={k: [float(x) for x in v] for k, v in B.items()})
for k, v in B.items(): print(k, [round(float(x), 3) for x in v])
print({k: v for k, v in out.items() if k != "boot"})
# ---- (b) backtest at the 2026-11-20 cutoff
C0 = pd.Timestamp("2026-11-20"); pre = P[P.t < C0]
T = pd.read_csv("/home/user/Listener/taste-model/.cache/bt2/targets.csv"); tkeys = {(norm(a), tk): t for a, tk, t in zip(T.artist, T.tk, T.title)}
NMA = {int(k): v for k, v in json.load(open("/home/user/Listener/taste-model/.cache/bt2/artist_names.json")).items()}
pk = pre.drop_duplicates(["pa", "tk"]); played = set((norm(NMA.get(a)), k) for a, k in zip(pk.pa, pk.tk))
s, w = seeds_at(C0); votes = collections.defaultdict(float); info = {}
for nbs, wi, kk in zip(s.nb, w, s.key):
    seen = {}
    for k2, sc, mb in nbs: seen[k2] = max(seen.get(k2, 0), sc)
    for k2, sc in seen.items():
        if k2 in played: continue
        votes[k2] += wi * sc
R = sorted(votes.items(), key=lambda x: -x[1]); rank = {k: i + 1 for i, (k, _) in enumerate(R)}
bt = dict(seeds=len(s), pool=len(R), targets={})
for k, t in tkeys.items(): bt["targets"][t + " | " + k[0]] = rank.get(k)
bt["top500"] = sum(1 for v in bt["targets"].values() if v and v <= 500); bt["top2000"] = sum(1 for v in bt["targets"].values() if v and v <= 2000); bt["in_pool"] = sum(1 for v in bt["targets"].values() if v)
print(bt); out["backtest"] = bt
json.dump(out, open(CD + ("eval_union.json" if os.environ.get("UNION") else "eval.json"), "w"), indent=1, default=float)
