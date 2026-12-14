"""SONG-LEVEL-2 test B: existing song-level audio scorer avg21_dev (predictors/w6r1-content-ranker-final/final_avg21_dev.py) on the 359 held-out first listens (>= 2026-06-01).
Fit exactly per its recipe on streams before 2026-06-01 (cutoff 2026-06-01, no retuning); candidates scored from fresh MERT of their preview clips (song2_clips.py).
Combination = z(GBM) + z(audio), equal weights, fixed; kept only if the paired delta vs GBM has lower 80% bound > 0. Songs without a clip score 0 (recipe default).
Run: python song2_b.py -> .cache/song2/b.json"""
import os, sys, json, warnings, importlib.util; warnings.filterwarnings("ignore")
ROOT = "/home/user/Listener/taste-model/"; os.environ["EVALKIT_SEALED_FEATURE_DIR"] = ROOT + ".cache/song2/feat"
sys.path.insert(0, ROOT); sys.path.insert(0, ROOT + "suggestions"); sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
from evalkit import data, features
from like_eval import boot, auc
cut = pd.Timestamp("2026-06-01")
d = data._load_all(); train = d[d.t < cut].reset_index(drop=True); meta = data.load_meta_all()
J = pd.read_pickle(ROOT + ".cache/song2/heldout_map.pkl"); H = pd.read_pickle(ROOT + ".cache/song/heldout.pkl")
H = H.merge(J[["pa", "tk", "trackId"]], on=["pa", "tk"], how="left"); H["love"] = H.love.astype(int)
ok = H.trackId.notna().values; cands = pd.DataFrame(dict(trackId=H.trackId[ok].astype(int).values))
# train coverage
st = data.song_table(train); tids = st.trackId.values; _, has = features.mert(meta, tids)
print("train songs", len(st), "with MERT", int(has.sum()), "; train songs first-listened since 2025-04:", int((st["first"] >= "2025-04-01").sum()), "of which with MERT", int(has[(st["first"] >= "2025-04-01").values].sum()), flush=True)
_, hc = features.mert(meta, cands.trackId.values); print("held-out clips with MERT", int(hc.sum()), "of", len(H), flush=True)
sp = importlib.util.spec_from_file_location("fa", ROOT + "predictors/w6r1-content-ranker-final/final_avg21_dev.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
s = m.PREDICTORS["avg21_dev"](train, cands, meta, cut)
H["audio"] = 0.0; H.loc[ok, "audio"] = np.asarray(s, float); H["has_clip"] = False; H.loc[ok, "has_clip"] = hc
def z(x): x = pd.Series(np.asarray(x, float)); return ((x - x.mean()) / x.std()).values
H["comb"] = z(H.gbm) + z(H.audio)
B = boot(H, "love", ["gbm", "audio", "comb"]); cv = H[H.has_clip]
Bc = boot(cv.reset_index(drop=True), "love", ["gbm", "audio", "comb"]) if cv.love.nunique() > 1 else None
out = dict(n=len(H), pos=int(H.love.sum()), clips=int(H.has_clip.sum()), pos_with_clip=int(H[H.has_clip].love.sum()), boot={k: [float(x) for x in v] for k, v in B.items()}, boot_clipsonly={k: [float(x) for x in v] for k, v in Bc.items()},
           train_songs=len(st), train_mert=int(has.sum()), corr_gbm_audio=float(np.corrcoef(H.gbm, H.audio)[0, 1]))
for k, v in out["boot"].items(): print("all", k, np.round(v, 3))
for k, v in out["boot_clipsonly"].items(): print("clip-only", k, np.round(v, 3))
print({k: v for k, v in out.items() if "boot" not in k})
json.dump(out, open(ROOT + ".cache/song2/b.json", "w"), indent=1)
H[["pa", "tk", "love", "gbm", "audio", "comb", "has_clip"]].to_pickle(ROOT + ".cache/song2/b_scores.pkl")
