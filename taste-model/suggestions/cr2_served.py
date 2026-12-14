"""COLDREAD-2 test 3 (descriptive, rule fixed: report only; no claim unless 80% lower bound of AUC-0.5 > 0): how well do GBM / MERT-engagement score rank Spotify-served or shuffle-pool first listens?
Subset = first listens whose first-play context is Discover Weekly, Release Radar, other 37i9dQ (Spotify-made) playlists, or the big owner shuffle pools (Mega Playlist, Upbeat). Uses pooled audio.pkl (rolling 2024 blocks + held-out). AUC within subset, artist-cluster bootstrap 80%."""
import json, sys, warnings; warnings.filterwarnings("ignore"); sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
from like_eval import auc
import cr_eval_lib as E
D = pd.read_pickle("/home/user/Listener/taste-model/.cache/cr2/audio.pkl")
names = json.load(open("/home/user/Listener/spotify-liked-songs/.cache/playlist_names.json"))
D["cname"] = D.ctx.map(lambda c: names.get(c.replace("spotify:playlist:", ""), c) if c else "none")
for m in ("mert_love", "mert_reg"):
    D["c_" + m] = np.nan
    for k, gi in D.assign(k=D.src + D.t0.dt.to_period("Q").astype(str).where(D.src == "rolling", "H")).groupby("k").groups.items(): D.loc[gi, "c_" + m] = E.z(D.loc[gi, "gbm"]) + E.z(D.loc[gi, m])
sets = {"Discover Weekly + Release Radar": D.cname.isin(["Discover Weekly", "Release Radar"]), "all Spotify-made (37i9dQ)": D.ctx.str.contains("37i9dQ"), "owner shuffle pools (Mega, Upbeat)": D.cname.isin(["Mega Playlist", "Upbeat"]), "none/library": D.ctx == "", "all": D.ctx == D.ctx}
rng = np.random.default_rng(0)
for nm, msk in sets.items():
    s = D[msk].reset_index(drop=True); print(f"\n{nm}: n={len(s)} loved={s.love.sum()} rate={s.love.mean():.3f}")
    arts = s.pa.unique(); idx = {a: np.where(s.pa.values == a)[0] for a in arts}
    for m in ("gbm", "mert_love", "mert_reg", "c_mert_reg"):
        bs = [auc(s.love.values[ii], s[m].values[ii]) for ii in (np.concatenate([idx[a] for a in rng.choice(arts, len(arts))]) for _ in range(500))]
        top = s.sort_values(m, ascending=False).head(max(1, int(.3 * len(s)))).love.mean()
        print(f"  {m:12s} AUC {auc(s.love, s[m]):.3f} [{np.nanpercentile(bs,10):.3f},{np.nanpercentile(bs,90):.3f}]  love rate in top 30%: {top:.3f}")
