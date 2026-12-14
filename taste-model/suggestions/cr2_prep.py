"""COLDREAD-2 prep: first-listen table with context, first-play behaviour, continuous engagement. Output .cache/cr2/T.pkl"""
import sys, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/Listener/taste-model"); sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
from evalkit import data as ed
R = "/home/user/Listener/spotify-liked-songs/.cache/"
raw = pd.concat([pd.read_json(R + "streams.jsonl", lines=True), pd.read_json(R + "streams_since_2026-11-20.jsonl", lines=True)]).drop_duplicates("id")
raw["t"] = pd.to_datetime(raw.endTime).dt.tz_localize(None); raw["pa"] = raw.artistIds.map(lambda a: a[0] if len(a) else -1); raw = raw[raw.pa >= 0]
raw["tk"] = raw.trackName.map(ed.song_key); raw = raw.sort_values("t").reset_index(drop=True)
raw["day"] = raw.t.dt.normalize()
g = raw.groupby(["pa", "tk"])
first = g.agg(t0=("t", "min"), n_all=("t", "size")).reset_index()
r = raw.merge(first[["pa", "tk", "t0"]], on=["pa", "tk"]); r["dt"] = (r.t - r.t0).dt.total_seconds() / 86400
f1 = r.sort_values("t").drop_duplicates(["pa", "tk"])[["pa", "tk", "playedMs", "contextId", "trackId"]].rename(columns={"playedMs": "ms1"})
w = r[r.dt < 90]; agg = w.groupby(["pa", "tk"]).agg(p90=("t", "size"), nd90=("day", "nunique"), msum90=("playedMs", "sum"), full90=("playedMs", lambda x: (x > 60000).sum())).reset_index()
# plays after day 1 (return signal) and non-skip share
r2 = r[(r.dt >= 1) & (r.dt < 90)].groupby(["pa", "tk"]).size().rename("ret90").reset_index()
X = pd.read_pickle("/home/user/Listener/taste-model/.cache/like/firsts_v2.pkl")
T = X.merge(f1, on=["pa", "tk"], how="left").merge(agg, on=["pa", "tk"], how="left").merge(r2, on=["pa", "tk"], how="left")
for c in ("p90", "nd90", "msum90", "full90", "ret90"): T[c] = T[c].fillna(0)
T["accept1"] = (T.ms1 >= 30000).astype(int)
T["ctx"] = T.contextId.fillna(""); T["ctype"] = T.contextId.fillna("none:").map(lambda s: s.split(":")[1] if s else "none")
T["ctx_era"] = T.t0 >= "2024-03-15"; T["mat"] = T.t0 + pd.Timedelta(days=90)
T.to_pickle("/home/user/Listener/taste-model/.cache/cr2/T.pkl"); print(T.shape)
