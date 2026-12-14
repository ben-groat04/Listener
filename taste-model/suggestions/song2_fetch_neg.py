"""SONG-LEVEL-2 A top-up: similar recordings for non-loved first listens 2025-01-01..2026-08-22 (negative seeds). Reuses song_lb caches."""
import sys, pandas as pd, time, song_lb as S
from concurrent.futures import ThreadPoolExecutor
F = pd.read_pickle(S.CD + "firsts.pkl")
n = F[(F.love == 0) & (F.t0 >= "2025-01-01") & (F.t0 < "2026-08-22")]
todo = [(a, t) for a, t in zip(n.artist, n.title) if a and t]
def job(x):
    m = S.acr(*x)
    if m: S.sim(m)
    return m
t0 = time.time()
with ThreadPoolExecutor(16) as ex:
    for i, _ in enumerate(ex.map(job, todo)):
        if i % 100 == 0: S.ACR.save(); S.SIM.save(); print(i, len(todo), round(time.time() - t0), flush=True)
S.ACR.save(); S.SIM.save(); print("DONE", len(todo), round(time.time() - t0))
