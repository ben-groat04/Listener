"""SONG-LEVEL-2 B step 1: preview fetch + MERT for the 359 held-out first-listen songs (first listen >= 2026-06-01, love label known).
Sources in order: stored meta previewUrl, Spotify embed, Deezer search (iTunes skipped: ~12/min). MERT = evalkit.sealed_prep.stage_mert (identical code path as the dev cache).
Output: .cache/song2/feat/{previews,mert-v1} (+ symlinks to the existing sealed-era shards, so EVALKIT_SEALED_FEATURE_DIR=.cache/song2/feat serves all features), .cache/song2/heldout_map.pkl
Run: python song2_clips.py [--count]"""
import sys, os, time, glob
sys.path.insert(0, "/home/user/Listener/taste-model")
import numpy as np, pandas as pd
from pathlib import Path
from evalkit import data, features, sealed_prep as SP
ROOT = Path("/home/user/Listener/taste-model"); OUT = ROOT / ".cache/song2/feat"; OUT.mkdir(parents=True, exist_ok=True); (OUT / "mert-v1").mkdir(exist_ok=True)
def load_map():
    d = data._load_all(); st = data.song_table(d).reset_index()
    H = pd.read_pickle(ROOT / ".cache/song/heldout.pkl"); H["song"] = H.tk + "|" + H.pa.astype(str)
    j = H.merge(st[["song", "trackId"]], on="song", how="left")
    # fallback for unmatched: same artist id + same normalised title key via trackName
    miss = j.trackId.isna()
    if miss.any():
        d2 = d.drop_duplicates("trackId"); d2 = d2.assign(k=d2.trackName.map(data.song_key) + "|" + d2.artist.astype(str)).drop_duplicates("k").set_index("k").trackId
        j.loc[miss, "trackId"] = j.loc[miss, "song"].map(d2)
    return j
def main(count):
    j = load_map(); print("held-out", len(j), "love", int(j.love.sum()), "mapped to trackId", int(j.trackId.notna().sum()), "loved mapped", int(j[j.trackId.notna()].love.sum()))
    meta = data.load_meta_all().reindex(j.trackId.dropna().astype(int).unique()); meta["trackId"] = meta.index
    nourl = ~meta.previewUrl.map(lambda x: isinstance(x, str)); nosp = ~meta.spotifyId.map(lambda x: isinstance(x, str))
    print("stored previewUrl", int((~nourl).sum()), "of", len(meta), "; neither url nor spotifyId", int((nourl & nosp).sum()))
    est_fetch = (~nourl).sum() * 2.5 / 60 + (len(meta)) * 0.5 / 3 / 60
    print(f"budget: {len(meta)} clips; fetch ~{est_fetch:.0f} min (non-stored via embed 1 s gap / Deezer 0.25 s gap); MERT ~{len(meta) * 2.2 / 60:.0f} min at 2.2 s/clip; total ~{est_fetch + len(meta) * 2.2 / 60:.0f} min", flush=True)
    meta.loc[nourl & nosp, "previewUrl"] = ["heldout-deezer://%d" % t for t in meta.index[nourl & nosp]]
    meta["key"] = features.clip_keys(meta, meta.index.values); j["key"] = j.trackId.map(meta.key); j.to_pickle(ROOT / ".cache/song2/heldout_map.pkl")
    if count: return
    for f in sorted(glob.glob(str(ROOT / ".cache/evalkit-cache/sealed-feats-v1/mert-v1/shard_*.npz"))):
        l = OUT / "mert-v1" / ("old_" + os.path.basename(f))
        if not l.exists(): l.symlink_to(f)
    def cand(C, r):
        if isinstance(r.previewUrl, str) and r.previewUrl.startswith("http"): yield "stored", r.previewUrl
        if isinstance(r.spotifyId, str):
            e = C.sp_embed(r.spotifyId)
            if e and e.get("preview_url"): yield "spotify_embed", e["preview_url"]
        if isinstance(r.name, str) and SP._artist0(r):
            dd = SP.deezer_match(C, r)
            if dd and dd.get("preview"): yield "deezer", dd["preview"]
    SP.candidate_urls = cand
    W = meta.reset_index(drop=True); W = W[W.key.notna()]
    SP.stage_fetch(W, OUT, 3, 0, False, True)
    m = SP.manifest(OUT); m = m[m.key.isin(W.key)]; print("clip coverage:", int(m.ok.sum()), "of", len(W), "; sources:", m[m.ok.astype(bool)].source.value_counts().to_dict(), flush=True)
    SP.stage_mert(W, OUT, 0)
    print("DONE", flush=True)
if __name__ == "__main__": main("--count" in sys.argv)
