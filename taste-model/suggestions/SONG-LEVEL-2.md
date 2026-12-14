# SONG-LEVEL-2: popularity normalisation of song-similarity votes (A) and audio head-to-head (B)

Scripts: `song2_fetch_neg.py` (top-up), `song2_a.py` (test A), `song2_clips.py` (preview fetch + MERT), `song2_b.py` (test B). Caches in git-ignored `.cache/song2/` (`a.json`, `b.json`, `b_scores.pkl`, `feat/`).
Evaluation set as in SONG-LEVEL.md: first listens from 2026-06-01 (n=359, 99 loved), artist-cluster bootstrap, 1000 resamples, seed 0, 80% intervals. A change counts only if the paired delta's lower 80% bound is above 0. Nothing tuned on the held-out set.

## Verdict
**A: popularity normalisation does not rescue the song-similarity votes.** PMI and inverse-popularity weighting leave the AUC at 0.50 (+0.002 and +0.001 over raw votes); negative seeds give 0.518, still -0.144 versus the GBM (80% interval -0.193 to -0.093). Backtest recall is 0/16 in the top 500 and top 2,000 for every variant. The problem is coverage (the source lists no neighbours for the owner's small artists), not popularity weighting.
**B: the song-level audio scorer is not better than the GBM, and the combination is not kept.** Audio AUC 0.549 versus 0.662 for the GBM (delta -0.113, 80% interval -0.167 to -0.056); z-sum combination 0.646 (delta -0.016, -0.044 to +0.012): not kept. Audio does carry some signal (0.55, interval above 0.5) but it is weak and mostly redundant. Caveat below: the audio model was fitted only on songs with MERT features (up to 2025-04).

## A. Popularity normalisation (ListenBrainz similar-recordings, primary algorithm)
Variants, fixed in advance (3 only):
- raw: SONG-LEVEL.md score (sum over loved seeds of 0.5^(age/365 d) x list-scaled similarity, forward + reverse).
- PMI/lift: each vote divided by df(neighbour) = number of cached seed lists in which that song is a neighbour (1,183 non-empty lists: loved first listens, non-loved first listens since 2025-01-01, held-out songs; label-free; global listen counts are not in the data). Forward votes use df(candidate), reverse votes df(seed).
- IDF: each vote times log(N/df), N = 1,183.
- Negative seeds: raw votes minus raw votes of non-loved first listens (2025-01-01 onwards, label known = first listen + 90 d < candidate's first listen), same decay. Top-up: 1,425 acr + similar-recordings fetches (about 3 min); 471 of those had a neighbour list.

| variant | AUC [80%] | delta vs GBM [80%] | delta vs raw [80%] | coverage (of 359) | AUC covered subset (GBM on same subset) | backtest top 500 / 2,000 / in pool |
|---|---|---|---|---|---|---|
| raw votes (reference) | 0.501 [0.471, 0.530] | -0.161 [-0.210, -0.114] | | 64 | 0.454 (0.702) | 0 / 0 / 1 of 16 |
| PMI / lift | 0.503 [0.473, 0.531] | -0.159 [-0.209, -0.112] | +0.002 [-0.000, +0.004] | 64 | 0.507 (0.702) | 0 / 0 / 1 of 16 |
| IDF | 0.502 [0.472, 0.530] | -0.160 [-0.210, -0.114] | +0.001 [0.000, 0.001] | 64 | 0.475 (0.702) | 0 / 0 / 1 of 16 |
| negative seeds | 0.518 [0.490, 0.547] | -0.144 [-0.193, -0.093] | +0.017 [-0.019, +0.057] | 69 | 0.547 (0.699) | 0 / 0 / 1 of 16 |
| current GBM | 0.662 [0.619, 0.705] | | | 359 | | |

Backtest (2026-11-20 cutoff, 710 loved seeds, 450 non-loved seeds with lists, pool 9,510): the only target in the pool is Arcade Fire "We Used To Wait"; rank raw 3,961, PMI 5,365, IDF 4,152, negative seeds 9,266. All other 15 targets are not candidates, so no normalisation can move them into the top lists.
No variant passes the keep rule (every delta vs GBM is negative with an upper bound below 0). Covered-subset AUCs are 0.45 to 0.55 on 64 to 69 songs (about 18 loved), i.e. noise; the GBM on the same subset is 0.70.

## B. Song-level audio scorer (avg21_dev) versus the GBM
Model: `predictors/w6r1-content-ranker-final/final_avg21_dev.py` (21 signal configs averaged, MERT layers 4-8, whitened PCA + weighted ridge), fitted per its recipe on streams before 2026-06-01 (cutoff 2026-06-01, nothing retuned) and scored on the held-out songs from fresh MERT.

Previews and MERT (same code path as the dev cache, `sealed_prep.stage_mert`): 354 of 359 held-out songs mapped to a track id (5 title-key mismatches, 1 loved); 352 clips obtained (313 stored Spotify URL, 38 Spotify embed, 1 Deezer; 2 not found); 352 of 359 songs (97 of 99 loved) have audio scores, the other 7 score 0 as the recipe specifies. Fetch 49 s, MERT 9.7 min (1.65 s per clip).

| score | AUC [80%] | paired delta vs GBM [80%] | verdict |
|---|---|---|---|
| current GBM | 0.662 [0.619, 0.705] | | |
| audio avg21_dev | 0.549 [0.510, 0.588] | -0.113 [-0.167, -0.056] | worse |
| GBM + audio, z-sum equal weights | 0.646 [0.605, 0.683] | -0.016 [-0.044, +0.012] | not kept (lower bound < 0) |
| restricted to the 352 songs with a clip: GBM / audio / combination | 0.663 / 0.550 / 0.646 | audio -0.113 [-0.169, -0.059]; combination -0.017 [-0.045, +0.011] | same |

Correlation of GBM and audio scores 0.13.

Caveat on the fit: MERT features exist only for songs first heard up to 2025-04 (and the existing sealed-era cache adds none of the 1,544 train songs first heard since then), so the model trained on 2,485 of 4,606 pre-cutoff songs, the "panel" members saw only older songs' recent plays, and the cohort signal contained nothing from the last 14 months. Extracting the 1,544 missing training clips would take about an hour and was not done (brief: no retuning, 15 to 25 min budget). The audio number is therefore the recipe as it can be run today, and may understate it.
