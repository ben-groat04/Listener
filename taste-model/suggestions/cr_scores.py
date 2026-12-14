"""COLD-REVIEW step 2: one table of all held-out first listens (>= 2026-06-01, n=359) with every method's score + the context of the first play.
Scores: gbm (current), song_only / art_only (GBM ablations), audio (avg21_dev, cached b_scores.pkl), lb_raw / lb_neg (ListenBrainz votes, song2_a.py rerun in-process).
Run: python cr_scores.py -> .cache/cr/scores.pkl"""
import sys, io, runpy, contextlib, warnings; warnings.filterwarnings("ignore")
sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
G = {}
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path("song2_a.py")
HA = G["H"][["pa", "tk", "raw", "neg", "pmi"]].rename(columns={"raw": "lb_raw", "neg": "lb_neg", "pmi": "lb_pmi"})
te = pd.read_pickle("/home/user/Listener/taste-model/.cache/cr/ctx_te.pkl")
b = pd.read_pickle("/home/user/Listener/taste-model/.cache/song2/b_scores.pkl")[["pa", "tk", "audio", "has_clip"]]
import os
MS = pd.read_pickle("/home/user/Listener/taste-model/.cache/cr/mert_scores.pkl") if os.path.exists("/home/user/Listener/taste-model/.cache/cr/mert_scores.pkl") else None
T = te.merge(HA, on=["pa", "tk"], how="left").merge(b, on=["pa", "tk"], how="left")
if MS is not None: T = T.merge(MS, on=["pa", "tk"], how="left")
print(len(te), len(T), T.audio.isna().sum(), T.lb_raw.isna().sum())
T.to_pickle("/home/user/Listener/taste-model/.cache/cr/scores.pkl")
