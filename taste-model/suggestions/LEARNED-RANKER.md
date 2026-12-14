# LEARNED-RANKER: does a model trained on the full history beat the hand-set ranker?

Scripts: `bt4_learn.py` (dataset), `bt4_eval.py` (train/held-out eval), `bt4_roll.py` (rolling-origin robustness). Cache: `.cache/bt2/ds4.pkl`.

## Data
- Cutoffs: 1st of each month 2021-07 to 2026-11 plus 2026-11-20 (63; 2026-07-01 skipped, no data 2026-07-04 to 08-01).
- Candidates at a cutoff: tracks in the cached pool (artist top-100 plus new-release tracks fetched for the 4 earlier cutoffs) by artists with >=10 plays before the cutoff, released before it, never played before. About 2.8k (2021) to 20k (2026) per cutoff. Caveat: the artist list was chosen using plays up to 2026-11-20, so early cutoffs miss artists that were later dropped.
- Label: played >= 5 times in the next 6 weeks (window cut at the data gap for 2026-06-01, and 3.4 weeks for 2026-11-20). Sensitivity: >= 3.
- Training (cutoffs <= 2026-04-01, so labels end before June): 512,030 rows, 526 positives (617 with >=3). Positives per cutoff run 1 to 21 (median 8); see `.cache/bt2/ds4_summary.csv`.
- Held-out (cutoffs 2026-06-01, 08-01, 09-01, 10-01, 11-01, 11-20): 115,322 rows, 44 positives (6, 10, 10, 8, 5, 5); 52 with >=3. Small sample; one hit is about 2 points of top-30 precision noise.
- Only pooled targets count; the pool already misses about two thirds of all new favourites (BACKTEST-2).

## Features (pre-cutoff data only)
Artist plays 30/90/365 d and all-time, trend, days since last and first play, artist skip rate (playedMs < 30 s), distinct artist tracks played, pool tracks played, same-album tracks already played (Deezer album within the pool), release age, new-release flag, release rank within artist, Deezer rank (absolute, relative to the artist's best, rank within artist), duration, flags for seasonal / cover / live / remix / remaster / compilation, cutoff month. ListenBrainz similarity was not used (cached only for the Nov cutoff).

## Held-out results (summed over 6 cutoffs, 44 targets in pool, 180 top-30 slots)
Fixed hyperparameters: 300 trees, lr 0.03, 15 leaves, no tuning.

| ranker | top30 | top100 | top300 | median target percentile | precision@30 |
|---|---|---|---|---|---|
| random | 0 | 0 | 0 | 44 | 0% |
| hand-set (artist 365 d + Deezer rank + new bonus) | 3 | 3 | 5 | 11.5 | 1.7% |
| hand-set + within-artist recency | 3 | 3 | 7 | n/a | 1.7% |
| GBM binary | 2 | 3 | 6 | 6.6 | 1.1% |
| GBM lambdarank | 0 | 2 | 3 | 8.9 | 0% |

With label >= 3 (52 targets): hand-set 3/3/6, GBM binary 2/3/7, lambdarank 1/2/6 (top30/100/300).

Robustness, rolling origin (train on everything >= 7 weeks before each test block; 23 cutoffs 2024-07 to 2026-05, 216 targets): random 0/1/6; hand-set 6/21/38; GBM binary 4/10/33 (top30/100/300). Median percentile: random 54, hand-set 16.1, GBM 9.7.

## Importance (gain, %)
Binary: artist plays last 90 d 16, 365 d 8, release age 7, 30 d 7, days since last artist play 6.5, popularity relative to artist's best track 6.4, within-artist popularity rank 6. Lambdarank: 30 d 17, 90 d 14, relative popularity 10. Mostly artist recency plus how big a hit the track is within its artist; skip rate, album, seasonal flags carry little.

## New artists
Untested. Similar-artist data is cached only for 2026-11-20, and the only never-played artist with targets there (Sons of the East) is not in the list; no listener-count data cached to apply a popularity penalty. Testing would need per-cutoff ListenBrainz/MusicBrainz fetches.

## Verdict
The learned ranker does not clearly beat the hand-set one. It places targets better on median (top 7-10% of the pool vs 12-16%) but does not put more into the top 30/100, which is what matters for a short list. Both put about 1-2 of every 100 suggestions on a track the owner then plays 5+ times (about 1 hit per list of 30 at best, roughly 1% precision), and those only cover tracks by known artists. No SUGGESTIONS-3 was produced.
