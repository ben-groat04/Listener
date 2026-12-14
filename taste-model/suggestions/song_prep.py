"""SONG-LEVEL step 1: first-listen table with names, love-time (when the label was first met using only plays so far), current-GBM held-out scores.
Output: .cache/song/firsts.pkl, .cache/song/plays_small.pkl"""
import os, warnings; warnings.filterwarnings("ignore")
import like_model as L
from like_model import *
import like_eval; from like_eval import fit_pred
OUTS = "/home/user/Listener/taste-model/.cache/song/"; os.makedirs(OUTS, exist_ok=True)
NMA = {int(k): v for k, v in json.load(open("/home/user/Listener/taste-model/.cache/bt2/artist_names.json")).items()}
ttl = d.drop_duplicates(["pa", "tk"]).set_index(["pa", "tk"]).trackName
# love time for every first listen since data start: earliest play time at which >=6 plays on >=3 days within 90 d of first listen
dd2 = dd[dd.dt < 90].sort_values("t")
lt = {}
for (a, k), g in dd2.groupby(["pa", "tk"]):
    ts = g.t.values; days = pd.Series(ts).dt.normalize().values
    seen = set()
    for i, dy in enumerate(days):
        seen.add(dy)
        if i + 1 >= 6 and len(seen) >= 3: lt[(a, k)] = ts[i]; break
F = F0.copy(); F["love_t"] = [lt.get((a, k), pd.NaT) for a, k in zip(F.pa, F.tk)]
F["title"] = [ttl.get((a, k)) for a, k in zip(F.pa, F.tk)]; F["artist"] = F.pa.map(NMA)
assert (F.love_t.notna() == (F.love == 1)).all(), (F.love_t.notna().sum(), F.love.sum())
Xs = X.copy(); D = Xs[Xs.love_ok]; tr = D[D.t0 < TRAIN_MAX]; te = D[D.t0 >= TRAIN_MAX].copy()
te["gbm"], _ = fit_pred(tr, te, "love", FEATS)
te = te.merge(F[["pa", "tk", "title", "artist"]], on=["pa", "tk"], how="left")
te.to_pickle(OUTS + "heldout.pkl"); F.to_pickle(OUTS + "firsts.pkl")
d[["t", "pa", "tk", "trackName", "playedMs"]].to_pickle(OUTS + "plays_small.pkl")
print(len(te), te.love.sum(), F.love.sum(), te.artist.isna().sum())
