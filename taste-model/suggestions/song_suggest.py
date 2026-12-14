"""SONG-LEVEL step 4: SUGGESTIONS-5.md (written once). Score = similarity-weighted votes from loved songs (as of 2026-12-14), ListenBrainz labs similar-recordings.
Filters: never played (artist+normalised title, and MBID), no seasonal/live/remix/remaster/demo/cover variants, duplicates by key collapsed, max 2 per artist."""
import json, sys, os, time, urllib.request, urllib.parse, collections, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
sys.argv = sys.argv[:1]
import song_eval as E
from song_eval import *
from bt4_learn import SEAS, COVER, LIVE, REMIX, REMAST
R_ = json.load(open(CD + "eval.json")); U_ = json.load(open(CD + "eval_union.json"))
NOW = pd.Timestamp("2026-12-14 23:59"); s, w = seeds_at(NOW)
played = set((norm(NMA.get(a)), k) for a, k in zip(P.pa, P.tk)); pk = P.drop_duplicates(["pa", "tk"]); played = set((norm(NMA.get(a)), k) for a, k in zip(pk.pa, pk.tk))
pm = set(v for v in S.ACR.d.values() if v)
BAD = [SEAS, COVER, LIVE, REMIX, REMAST]
votes = collections.defaultdict(float); contrib = collections.defaultdict(list); meta = {}
for (_, r), wi in zip(s.iterrows(), w):
    seen = {}
    for k2, sc, mb in r.nb: seen[k2] = max(seen.get(k2, (0, mb))[0], sc), mb
    for k2, (sc, mb) in seen.items(): votes[k2] += wi * sc; contrib[k2].append((wi * sc, r.artist + " - " + r.title)); meta.setdefault(k2, mb)
# names for candidates from the raw sim lists
names = {}
for al in S.SIM.d:
    if not al.startswith(S.ALGO): continue
    for x in S.SIM.d[al]: names[x[0]] = (x[2] or "", x[3] or "")
cands = []
for k2, v in votes.items():
    mb = meta[k2]; t, a = names.get(mb, ("", ""))
    if k2 in played or mb in pm or not t or not a: continue
    if any(rx.search(t) for rx in BAD): continue
    cands.append((v, k2, mb, t, a))
cands.sort(key=lambda x: -x[0]); picked = []; seen_key = set(); per = collections.Counter()
for v, k2, mb, t, a in cands:
    if k2 in seen_key or per[norm(a)] >= 2: continue
    seen_key.add(k2); per[norm(a)] += 1; picked.append((v, k2, mb, t, a))
    if len(picked) == 30: break
pn = P[P.t >= NOW - pd.Timedelta(days=365)]; pn = collections.Counter(norm(NMA.get(a)) for a in pn.pa)
_l = [0.0]
def dz(a, t):
    w_ = 0.3 - (time.time() - _l[0]); time.sleep(max(w_, 0)); _l[0] = time.time()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request("https://api.deezer.com/search/track?" + urllib.parse.urlencode({"q": f'artist:"{a}" track:"{t}"', "limit": 3}), headers=S.UA), timeout=20))["data"]
        for x in r:
            if norm(x["artist"]["name"]) == norm(a): return x["link"]
    except Exception: pass
    return None
b = R_["boot"]; ub = U_["boot"]; bt = R_["backtest"]; ubt = U_["backtest"]
f = lambda x: f"{x[0]:.3f} [{x[1]:.3f}, {x[2]:.3f}]"
hdr = f"""# SUGGESTIONS-5 (song-level: similarity votes from loved songs)

**Read this first.** The song-similarity score did not work on the evaluation fixed in advance, so this list is not backed by evidence. On first listens since 2026-06-01 (359 songs, 99 loved) it ranks loved above not-loved songs {b['sim'][0]*100:.0f}% of the time (AUC {f(b['sim'])}; 50% is a coin flip), against {b['gbm'][0]*100:.0f}% for the current model (AUC {f(b['gbm'])}). The paired difference is {b['d_sim'][0]:+.3f} (80% interval {b['d_sim'][1]:+.3f} to {b['d_sim'][2]:+.3f}). Only {R_['sim_nonzero']} of 359 songs got any similarity vote. Combining it with the current model made it worse ({b['d_comb'][0]:+.3f}, 80% interval {b['d_comb'][1]:+.3f} to {b['d_comb'][2]:+.3f}), so the combination is not kept. At the 2026-11-20 cutoff, {bt['top500']} of the 16 backtest targets were in the top 500 song-similarity candidates and {bt['top2000']} in the top 2,000 (pool {bt['pool']:,}); the artist-pool methods found 2/16 (5/16 combined). Full numbers: SONG-LEVEL.md.

Score = sum over the owner's loved songs of (recency weight, half-life 1 year) x (ListenBrainz similarity to the candidate, scaled so a song's closest neighbour = 1). {len(s)} loved songs with similarity data are used as seeds. Candidates are only songs that appear as neighbours of loved songs; no artist list is used. At most 2 per artist; never played; seasonal/live/remix/remaster/demo/cover versions removed. "Owner's plays" is information only and is not used in the score.

| # | Title | Artist | Score | Similar to (top 2 of your loved songs) | Your plays of artist (365 d) | Deezer |
|---|---|---|---|---|---|---|
"""
rows = []
for i, (v, k2, mb, t, a) in enumerate(picked, 1):
    c = sorted(contrib[k2], reverse=True)[:2]; link = dz(a, t)
    rows.append(f"| {i} | {t} | {a} | {v:.2f} | {'; '.join(x[1] for x in c)} | {pn.get(norm(a), 0)} | {'[link](' + link + ')' if link else 'not found'} |")
open("SUGGESTIONS-5.md", "w").write(hdr + "\n".join(rows) + "\n"); print("written", len(rows), "cands", len(cands))
