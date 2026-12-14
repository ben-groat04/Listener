"""Backtest targets: tracks never played before the cutoff, played >= 5 times after it. Seeds use only pre-cutoff streams."""
from bt_common import *
d = streams()
pre = d[d.t < CUT]; post = d[d.t >= CUT]
played_pre = set(zip(pre.tk, pre.pa))
pc = post.groupby(["tk", "pa"]).agg(plays=("t", "size"), title=("trackName", "first")).reset_index()
T = pc[(pc.plays >= 5) & ~pc.apply(lambda r: (r.tk, r.pa) in played_pre, axis=1)].copy()
nm = artist_names(T.pa.unique()); T["artist"] = T.pa.map(nm)
# artist-level: prior plays of that artist; also drop tracks whose title was played pre-cutoff under another artist id of same name (checked later by name)
T["artist_pre_plays"] = T.pa.map(pre.groupby("pa").size()).fillna(0).astype(int)
T["artist_post_plays"] = T.pa.map(post.groupby("pa").size())
T = T.sort_values("plays", ascending=False); T.to_csv(CACHE + "targets.csv", index=False)
print(len(T), "target tracks;", T.pa.nunique(), "artists;", (T.artist_pre_plays == 0).sum(), "tracks by never-played artists")
print(T[["title", "artist", "plays", "artist_pre_plays"]].to_string())
