"""Recall of backtest targets per pool variant. Pools are filtered the way SUGGESTIONS-1 was (unplayed before cutoff, has preview)."""
from bt_common import *
import glob, json
T = pd.read_csv(CACHE + "targets.csv"); T["tkey"] = T.title.map(data.song_key); T["akey"] = T.artist.map(norm)
d = streams(); pre = d[d.t < CUT]
nm = artist_names(pre.pa.unique())
played = set(zip(pre.tk, pre.pa.map(lambda a: norm(nm.get(a))))) | set(zip(pre.trackName.map(data.song_key), pre.pa.map(lambda a: norm(nm.get(a)))))
base = pd.read_csv("/home/user/Listener/taste-model/.cache/suggest/candidates.csv"); base["var"] = "baseline"
pools = {"baseline": base}
for f in glob.glob(CACHE + "pool_*.csv"):
    p = pd.read_csv(f)
    for v, g in p.groupby("var"): pools[v] = g
def prep(p):
    p = p.copy(); p["tkey"] = p.title.map(data.song_key); p["akey"] = p.artist.map(norm)
    p = p[p.preview.notna()]; p = p[[(a, b) not in played for a, b in zip(p.tkey, p.akey)]]
    return p.drop_duplicates("dz_id")
P = {k: prep(v) for k, v in pools.items()}
req = {"baseline": 1115}
for f in glob.glob(CACHE + "reqs_*.json"): req.update(json.load(open(f)))
newish = T.artist_pre_plays <= 10
def rec(p):
    tk = set(zip(p.tkey, p.akey)); ak = set(p.akey)
    ht = np.array([(a, b) in tk for a, b in zip(T.tkey, T.akey)]); ha = np.array([b in ak for b in T.akey])
    return ht, ha
rows = []
def row(name, p, cost):
    ht, ha = rec(p); ua = T.drop_duplicates("pa")
    ahit = set(T.akey[ha]); nuA = set(T.akey[newish])
    rows.append(dict(variant=name, pool=len(p), artists=p.akey.nunique(), req=cost, tracks=f"{ht.sum()}/16", target_artists=f"{len(ahit)}/{T.akey.nunique()}",
                     newish_tracks=f"{(ht & newish.values).sum()}/{newish.sum()}", newish_artists=f"{len(ahit & nuA)}/{len(nuA)}", per1000req=round(1000 * len(ahit) / max(cost, 1), 1)))
for k, p in P.items(): row(k, p, req.get(k, 0))
base_p = P["baseline"]
for k in [x for x in P if x != "baseline"]:
    u = pd.concat([base_p, P[k]]).drop_duplicates("dz_id"); row("baseline + " + k, u, req["baseline"] + req.get(k, 0))
allv = pd.concat(list(P.values())).drop_duplicates("dz_id"); row("baseline + a+b+c+d", allv, req["baseline"] + sum(v for k, v in req.items() if k != "baseline"))
R = pd.DataFrame(rows); print(R.to_string(index=False)); R.to_csv(CACHE + "recall.csv", index=False)
print("\nwhich targets are hit by which pool (track-level / artist-level):")
for k, p in P.items():
    ht, ha = rec(p); print(k, "| tracks:", list(T.title[ht]), "| artists:", sorted(set(T.artist[ha])))
