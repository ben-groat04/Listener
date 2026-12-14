# COLD-REVIEW: does the held-out evaluation measure "songs the owner will like most", and what next?

Independent review, 2026-12-14. Scripts: `cr_context.py` (context of first plays, GBM ablations), `cr_scores.py` (one score table), `cr_eval.py` + `cr_eval_lib.py` (reach-controlled comparison), `cr_mert.py` (new song-level MERT models), `cr_rep.py` (replication on an earlier window). Caches in git-ignored `.cache/cr/`. Data read: streams (trackName, artistIds, playedMs, endTime, contextId); nothing under `.sealed/` touched. `PLAYLIST-COOC.md` did not exist when I finished, so that result is not included.

## 1. Verdict on the evaluation
**It does not measure the goal, and the owner's concern is partly right, but not for the reason it looks like.**

What it measures: among songs the owner already started playing (first listens), which ones get replayed (>= 6 plays on >= 3 days in 90 d). That is a ranking of songs that were already reached. The goal is a ranking of songs that were not reached, taken from a catalogue the owner has never touched. The two differ in three ways:
1. **Selection.** Every scored song was picked by the owner (or a playlist he follows) before it was scored. Candidates have no such filter. AUC 0.66 here says nothing about how many of 30 unseen suggestions are good. The only retrieval-style test (BACKTEST-2, LEARNED-RANKER) gave about 1% precision and 32% recall.
2. **Reach.** How a song arrived predicts the label more than any model does (below).
3. **Label.** "Loved" = replayed. A song replayed because it sits in a playlist the owner loops counts as loved. It is a reasonable revealed-preference label, but it is not "liked most", and no evaluation so far has used explicit ratings.

### The concern, checked in the data
First listens by context of the first play (contexts are only recorded from 2024-03; 2,891 first listens since then):

| first-play context | share | love rate |
|---|---|---|
| no context recorded (library / queue / other) | 15% | 46.5% |
| playlist | 63% | 20.3% |
| album | 17% | 24.4% |
| artist page | 5% | 22.4% |

Held-out (>= 2026-06-01, n=359, 99 loved): none 61 songs (49% loved), playlist 174 (25%), album 85 (19%), artist 39 (26%).

The GBM split into an artist-feature model (`art_only`: artist plays 30/90/365 d, days since last play, artist's earlier love rate, album-mates already played, ...) and a song-feature model (`song_only`: Deezer popularity and rank, popularity relative to the artist's top track, release age, duration, title flags). Held-out AUC by context:

| context | n (loved) | GBM | artist-only | song-only | artist minus song |
|---|---|---|---|---|---|
| all | 359 (99) | 0.662 | 0.681 | 0.610 | +0.071 |
| none | 61 (30) | 0.674 | 0.679 | 0.646 | +0.033 |
| album | 85 (16) | 0.720 | 0.797 | 0.533 | **+0.264** |
| artist | 39 (10) | 0.838 | 0.816 | 0.678 | +0.138 |
| playlist | 174 (43) | 0.622 | 0.628 | 0.641 | **-0.013** |

So the artist-feature advantage lives almost entirely where the song arrives through an album or artist page (the owner is playing that artist's record, so later tracks of it get replayed) and vanishes in playlists. Outside album contexts, artist-only 0.656 vs song-only 0.649 (the difference of differences, all vs non-album, is +0.064 [0.035, 0.096], 80% interval). The concern holds for album-reached songs. It does not hold as a general statement: in the playlist/none contexts the song-level Deezer features do as well as the artist features. Also, the GBM's within-artist AUC (0.73) is not song quality: the artist-only model gets 0.75 within artists, because the artist features change with the date of the first listen (recent plays, album-mates played), i.e. engagement timing, while song-only gets 0.59.

What the evaluation does reward in song_only is mostly Deezer popularity within the artist (a hit-ness feature), which is of unknown use for finding unplayed songs.

## 2. Evaluation used for the comparison
Same 359 held-out first listens for every method. Rule fixed before results (written at the top of `cr_eval.py`):
- M1 overall AUC (as before). **M2 reach-matched AUC (primary)**: only pairs (loved, not loved) whose first plays share the same context URI (20 contexts with both classes, 986 pairs), so reach is held equal. M3 within-artist pairs (357 pairs, 37 artists). M4 AUC excluding album-reached songs.
- Artist-cluster bootstrap, 1000 resamples, seed 0, paired deltas vs the current GBM, 80% intervals.
- A method beats the GBM iff its M2 delta lower bound > 0. A z-sum combination is kept iff M2 delta lower bound > 0 and M1 delta lower bound > -0.02.
- Tested, all declared in advance in the script docstrings: GBM, its two ablations, audio avg21_dev (cached scores), ListenBrainz votes (raw, negative-seed, PMI), my MERT models (raw, artist-demeaned, kNN, demeaned kNN), z-sum combinations with the GBM.

### New song-level model (cr_mert.py)
MERT layers 4-8 (mean of 4 windows), fit on the 2,485 pre-2026-06 songs that have a clip (758 loved); PCA 64 whitened + logistic C=0.1, no tuning. `demean` subtracts the artist's mean training embedding (leave-one-out for train songs), so the model sees "which song of an artist", not "which artist". kNN = mean cosine to 20 nearest loved minus 20 nearest not-loved.

## 3. Results (held-out, n=359; AUC [80% interval])
| method | M1 overall | M2 reach-matched (primary) | M3 within-artist | M4 not-album |
|---|---|---|---|---|
| current GBM | 0.662 [0.619, 0.705] | 0.579 [0.491, 0.719] | 0.734 [0.613, 0.824] | 0.654 [0.607, 0.700] |
| GBM, song features only | 0.610 [0.564, 0.653] | 0.586 [0.489, 0.672] | 0.591 [0.488, 0.697] | 0.649 [0.600, 0.691] |
| GBM, artist features only | 0.681 [0.639, 0.721] | 0.580 [0.493, 0.709] | 0.751 [0.643, 0.837] | 0.656 [0.608, 0.701] |
| audio avg21_dev | 0.549 [0.510, 0.588] | 0.519 [0.441, 0.610] | 0.524 [0.433, 0.630] | 0.538 [0.496, 0.580] |
| ListenBrainz votes (raw) | 0.501 [0.471, 0.530] | 0.519 [0.450, 0.580] | 0.493 | 0.488 |
| ListenBrainz negative seeds | 0.518 [0.490, 0.547] | 0.514 [0.454, 0.575] | 0.496 | 0.519 |
| MERT raw | 0.569 [0.530, 0.609] | 0.549 [0.475, 0.641] | 0.574 | 0.534 |
| MERT artist-demeaned | 0.579 [0.536, 0.623] | 0.635 [0.535, 0.711] | 0.566 | 0.533 |
| MERT kNN | 0.539 | 0.609 | 0.538 | 0.525 |
| Deezer popularity only | 0.503 | 0.495 | 0.426 | 0.494 |
| random | 0.460 | 0.404 | 0.462 | 0.430 |

Paired delta vs GBM (80% interval) for the combinations (z-sum, equal weights):
| combination | M1 | M2 (primary) | M4 | kept by rule |
|---|---|---|---|---|
| GBM + audio avg21_dev | -0.016 [-0.044, +0.012] | +0.003 [-0.106, +0.075] | -0.014 | no |
| GBM + ListenBrainz (neg. seeds) | -0.008 [-0.024, +0.007] | +0.035 [-0.018, +0.090] | -0.013 | no |
| GBM + MERT raw | +0.011 [-0.024, +0.044] | +0.041 [-0.065, +0.133] | -0.002 | no |
| GBM + MERT demeaned | +0.032 [-0.006, +0.069] | +0.096 [-0.052, +0.192] | +0.016 | no (lower bound < 0) |
| GBM + MERT kNN | -0.022 | +0.068 [-0.092, +0.180] | -0.027 | no |

**No method beats the GBM and no combination passes the rule.** Held equal on reach (M2) every method, including the GBM, sits at 0.52-0.64 with intervals about +-0.1 (only ~20 contexts), so the reach-matched test has little power; the honest reading is "no song-level signal shown", not "none exists". The four bootstrapped MERT variants and four combinations I added are a multiple-comparison set, so the best-looking one (GBM + demeaned MERT, M1 0.694) needed replication.

### Replication (cr_rep.py): first listens 2024-09-01 to 2025-04-01 with a clip, n=554 (129 loved), GBM and MERT refit before 2024-09-01, M2 pairs 5,738
| method | M1 | M2 reach-matched | M4 |
|---|---|---|---|
| GBM | 0.633 [0.600, 0.668] | 0.574 [0.511, 0.638] | 0.620 |
| MERT raw | 0.597 | 0.596 [0.548, 0.650] | 0.589 |
| MERT demeaned | 0.563 | 0.566 | 0.560 |
| GBM + MERT raw | 0.649 (delta +0.016 [-0.011, +0.045]) | 0.603 (delta +0.029 [-0.018, +0.071]) | 0.636 (+0.015) |
| GBM + MERT demeaned | 0.631 (-0.002) | 0.586 (+0.012) | 0.626 (+0.006) |

The demeaned model's gain did not replicate (it was the lucky variant). GBM + raw MERT is slightly positive in both windows (M1 +0.011 and +0.016; M2 +0.041 and +0.029) but never clears zero at 80%. Treat audio as a weak, possibly additive signal (alone 0.55-0.60), not a finder.

## 4. Recommendation
1. **Stop treating first-listen AUC as the success measure.** It cannot show whether suggestions are good: it scores already-reached songs, rewards reach, and is a replay label. Keep it only as a sanity check, and report M2/M4 next to M1.
2. **Method for the next list: a combination, GBM-style listening/metadata score plus raw MERT audio similarity (z-sum), used only to re-rank, never to retrieve.** Evidence is weak (no combination passed the rule); it is the only variant that is non-negative on M1, M2 and M4 in both windows, and it keeps audio, i.e. the song-level component the owner's principle needs. Do not use ListenBrainz similar-recordings (AUC 0.50, 0/16 recall) or artist-play rankers as the decider. Do not use artist plays as a feature in the candidate score for songs reached via album pages; use artist features only as a minor term.
3. **Candidate source.** The pool, not the ranker, is the binding constraint (recall 32%, targets mostly small or never-played artists). Use sources that are song-level and cover small artists: Deezer playlist co-occurrence (the other agent's test; read `PLAYLIST-COOC.md` when it lands) and MusicBrainz tag/genre pools or KEXP plays (RESEARCH-SOURCES options 1, 2, 5), then re-rank with the combination above. Judge sources by recall of the owner's later-loved songs at a fixed budget (BACKTEST-2 style, 111 eligible targets), per popularity decile, since that is the only offline test close to the real task.
4. **A blind listening test with the owner is needed**, because no offline label measures "like most". Design: ~60 clips of 30 s, no artist or title shown, in random order; 4 arms of 15 clips (A: GBM+audio re-rank over the best pool; B: a pure audio-similarity pick from the same pool; C: popularity-matched random draw from the same pool, the control; D: songs the owner loved recently, as a positive anchor). Arms matched on popularity so hit-ness cannot explain a win; one 1-5 rating plus a "would play again" tick per clip, the same afternoon; decision rule written beforehand (e.g. arm A mean rating above C by 0.5 and above-3.5 share higher, paired by clip position). Blind replaces the replay label; it tests exactly the unreached-song case. With 15 clips per arm only a large gap (>= ~0.7 rating points) is detectable, so run 2 rounds or 30 per arm if the first is close.
