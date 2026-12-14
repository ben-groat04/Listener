"""SONG-LEVEL step 2: map loved songs and held-out first listens to MBIDs, fetch similar recordings. Threaded. Usage: python song_fetch.py [nthreads]"""
import sys, pandas as pd, time, song_lb as S
from concurrent.futures import ThreadPoolExecutor
CDIR = S.CD; F = pd.read_pickle(CDIR + "firsts.pkl"); H = pd.read_pickle(CDIR + "heldout.pkl")
seeds = F[F.love == 1]; todo = pd.concat([seeds.sort_values("t0", ascending=False)[["artist", "title"]], H[["artist", "title"]]]).drop_duplicates()
todo = [(a, t) for a, t in zip(todo.artist, todo.title) if a and t]
def job(x):
    m = S.acr(*x)
    if m: S.sim(m, ALG)
    return m
n = int(sys.argv[1]) if len(sys.argv) > 1 else 12; ALG = sys.argv[2] if len(sys.argv) > 2 else S.ALGO; t0 = time.time(); done = 0
with ThreadPoolExecutor(n) as ex:
    for i, _ in enumerate(ex.map(job, todo)):
        if i % 50 == 0: S.ACR.save(); S.SIM.save(); print(i, len(todo), round(time.time() - t0), flush=True)
S.ACR.save(); S.SIM.save(); print("DONE", len(todo), round(time.time() - t0))
