"""COLD-REVIEW step 4 (new experiment): song-level MERT models that cannot use artist identity as a shortcut.
Train: songs first heard < 2026-06-01 whose love label has matured (first <= 2026-06-01 - 90 d) and that have a MERT clip (dev cache, up to 2025-04). Held-out: the 359 first listens, fresh MERT (song2 feat dir).
Embedding = mean over 4 windows of MERT layers 4-8 (768-d). Variants fixed in advance, no tuning:
  raw      : standardise -> PCA 64 (whiten) -> logistic C=0.1
  demean   : subtract the artist's mean training embedding (train songs: leave-one-out mean over the artist's other train songs; held-out songs: the artist's train mean, else the global mean) -> same model.
             Removes 'which artist' and keeps 'which song of the artist'.
  knn      : mean cosine similarity to the 20 nearest loved train songs minus to the 20 nearest not-loved (raw embedding, centred)
Run: python cr_mert.py -> .cache/cr/mert_scores.pkl"""
import os, sys, warnings; warnings.filterwarnings("ignore")
ROOT = "/home/user/Listener/taste-model/"; os.environ["EVALKIT_SEALED_FEATURE_DIR"] = ROOT + ".cache/song2/feat"
sys.path.insert(0, ROOT); sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from evalkit import data, features
cut = pd.Timestamp("2026-06-01")
d = data._load_all(); train = d[d.t < cut].reset_index(drop=True); meta = data.load_meta_all()
st = data.song_table(train); st = st[st["first"] <= cut - pd.Timedelta(days=90)]
Xt, ht = features.mert(meta, st.trackId.values); Xt = Xt.mean(1)
J = pd.read_pickle(ROOT + ".cache/song2/heldout_map.pkl"); ok = J.trackId.notna().values
Xh, hh = features.mert(meta, J.trackId[ok].astype(int).values); Xh = Xh.mean(1)
tr = st[ht].copy(); Xtr = Xt[ht]; ytr = tr.love.values; atr = tr.artist.values
print("train songs with clip", len(tr), "loved", ytr.sum(), "; held-out clips", int(hh.sum()), flush=True)
mu_all = Xtr.mean(0)
# artist mean (train)
df = pd.DataFrame(Xtr); df["a"] = atr; S = df.groupby("a").sum(); N = df.groupby("a").size()
def dm_train(i):
    a = atr[i]; n = N[a]; return Xtr[i] - ((S.loc[a].values - Xtr[i]) / (n - 1) if n > 1 else mu_all)
Dtr = np.stack([dm_train(i) for i in range(len(tr))])
ha = J.pa.values[ok]; arts_tr = tr.artist.map(lambda x: x)  # stats.fm artist id in `artist`
def dm_h(i):
    a = ha[i]; return Xh[i] - (S.loc[a].values / N[a] if a in N.index else mu_all)
Dh = np.stack([dm_h(i) for i in range(len(Xh))])
def fit_lr(A, B):
    sc = StandardScaler().fit(A); p = PCA(64, whiten=True, random_state=0).fit(sc.transform(A))
    m = LogisticRegression(C=0.1, max_iter=2000).fit(p.transform(sc.transform(A)), ytr); return m.decision_function(p.transform(sc.transform(B)))
out = pd.DataFrame({"pa": J.pa.values, "tk": J.tk.values}); 
for name, s in (("mert_raw", fit_lr(Xtr, Xh)), ("mert_demean", fit_lr(Dtr, Dh))):
    out[name] = 0.0; out.loc[ok, name] = s
def knn(A, B, k=20):
    A = A - mu_all; B = B - mu_all; A = A / np.linalg.norm(A, axis=1, keepdims=True); B = B / np.linalg.norm(B, axis=1, keepdims=True); Sm = B @ A.T
    pos = np.sort(Sm[:, ytr == 1], 1)[:, -k:].mean(1); neg = np.sort(Sm[:, ytr == 0], 1)[:, -k:].mean(1); return pos - neg
out["mert_knn"] = 0.0; out.loc[ok, "mert_knn"] = knn(Xtr, Xh)
# also demeaned-knn
out["mert_knn_demean"] = 0.0; out.loc[ok, "mert_knn_demean"] = knn(Dtr, Dh)
out.to_pickle(ROOT + ".cache/cr/mert_scores.pkl"); print(out.describe().T)
