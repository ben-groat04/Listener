"""Shared helpers for BACKTEST-2 / SUGGESTIONS-2: combined streams, stats.fm artist names (cached), title/artist normalisation."""
import sys, os, re, json, unicodedata, urllib.request
sys.path.insert(0, "/home/user/Listener/taste-model")
import pandas as pd, numpy as np
from evalkit import data
CACHE = "/home/user/Listener/taste-model/.cache/bt2/"; os.makedirs(CACHE, exist_ok=True)
SC = "/home/user/Listener/spotify-liked-songs/.cache/"
CUT = pd.Timestamp("2026-11-20 20:40")   # SUGGESTIONS-1 data cutoff (history file ends 20:33)
def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\W+", " ", s).strip()
def streams():
    d = pd.concat([pd.read_json(SC + "streams.jsonl", lines=True), pd.read_json(SC + "streams_since_2026-11-20.jsonl", lines=True)])
    d = d.drop_duplicates("id"); d["t"] = pd.to_datetime(d.endTime).dt.tz_localize(None)
    d = d[~d.trackName.str.lower().str.strip().isin(["unknown track name", ""])]
    d["pa"] = d.artistIds.map(lambda a: a[0] if len(a) else -1); d = d[d.pa >= 0]
    d["tk"] = d.trackName.map(data.song_key)
    return d.sort_values("t").reset_index(drop=True)
_nm = None
def artist_names(ids):
    """stats.fm id -> name, cached in .cache/bt2/artist_names.json (public artist endpoint)."""
    global _nm
    p = CACHE + "artist_names.json"
    if _nm is None: _nm = {int(k): v for k, v in json.load(open(p)).items()} if os.path.exists(p) else {}
    new = [i for i in ids if int(i) not in _nm]
    for i in new:
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.stats.fm/api/v1/artists/{int(i)}", headers={"User-Agent": "research-client/0.1"}), timeout=20))
            _nm[int(i)] = r["item"]["name"]
        except Exception: _nm[int(i)] = None
    if new: json.dump(_nm, open(p, "w"))
    return {int(i): _nm[int(i)] for i in ids}
