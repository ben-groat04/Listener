# COLDREAD-2 (methods and evaluation): is there an untried approach with a real chance?

Independent read, 2026-12-14. Scripts: `cr2_prep.py` (first-listen table with context and engagement), `cr2_roll.py` (test 1), `cr2_audio.py` (test 2), `cr2_served.py` (test 3). Caches in git-ignored `.cache/cr2/`. Streams read-only; `.sealed/` not touched. Decision rule everywhere: paired artist-cluster bootstrap, 80% interval, a variant beats the GBM only if the M2 (reach-matched, same first-play context) delta lower bound is > 0 and the M1 delta lower bound is > -0.02.

## Verdict
**Short answer: no method found that clearly beats the current GBM, one narrow lead, and a data fact that closes the skip-behaviour idea.** The binding constraints are the candidate pool (32% recall, BACKTEST-2) and a label that is noisy; no modelling change tested here moves either.

## Data facts that close ideas
- **The streams contain no skips.** `playedMs` has a minimum of 30,001 ms over 147k plays: stats.fm drops plays under 30 s. So "skipped in 5 s" is not observable. Every first listen already passed the 30 s mark (100%). Completion of the first play (play / Deezer duration, 3,341 songs) is 96% on average and uninformative: love rate 30% for plays under 40% completion, 30% for full plays (56% for plays above 105%, i.e. seeks/repeats, not usable beforehand). Skip/completion as implicit feedback therefore cannot be used. Probability it helps: 2%.
- A song's first-play context is not a free choice among equals: owner pools differ hugely in love rate (library/none 46%, Upbeat 32%, Mega Playlist 15%, Discover Weekly 13% with n=179, Spotify-made playlists 18%).

## Test 1: does a different training objective beat the GBM? (cr2_roll.py)
Rolling origin, 7 quarterly blocks 2025-01 to 2026-09, train on first listens whose label matured before each block; pooled n=2,067 (547 loved), 47,511 same-context pairs for M2. Nothing tuned, 3 seeds.
| method | M1 | M2 reach-matched | M4 not-album | delta M2 vs GBM [80%] |
|---|---|---|---|---|
| GBM (binary love) | 0.676 [0.657, 0.696] | 0.628 [0.595, 0.667] | 0.671 | |
| song-features-only GBM | 0.619 | 0.598 [0.567, 0.634] | 0.624 | -0.030 [-0.059, -0.003] |
| regression on log plays in 90 d | 0.673 | 0.619 | 0.668 | -0.009 [-0.022, +0.004] |
| three heads (love, kept, log returns) z-sum | 0.680 | 0.631 | 0.675 | +0.003 [-0.008, +0.014] |
| context-type fixed effect in training, neutral at scoring | 0.672 | 0.618 | 0.667 | -0.010 [-0.020, -0.001] |
| lambdarank grouped by first-play context | 0.647 | 0.611 | 0.641 | -0.017 [-0.042, +0.007] |
No variant passes. The useful by-product: **with 8x the pairs of COLD-REVIEW, the reach-matched AUC of the GBM is 0.63 [0.60, 0.67] and of its song-only part 0.60 [0.57, 0.63]**, so a song-level signal does exist under reach control (the earlier "none shown" was power, not absence). Training for within-context ranking does not help (0.61).

## Test 2: does MERT audio add when windows are pooled, and does a continuous engagement target help? (cr2_audio.py)
Pooled: three quarterly out-of-time blocks 2024-04 to 2025-01 with dev-cache clips (688 songs, 143 loved) plus the 352 held-out first listens with clips (97 loved); n=1,040, 13,918 M2 pairs. `mert_love` = PCA64 + logistic on love (COLD-REVIEW recipe); `mert_reg` = same PCA, ridge on log1p(plays in 90 d). z-sum with GBM, equal weights.
| method | M1 | M2 | M3 within-artist | M4 | delta M1 vs GBM | delta M2 vs GBM |
|---|---|---|---|---|---|---|
| GBM | 0.648 | 0.542 [0.491, 0.596] | 0.610 | 0.626 | | |
| mert_love | 0.586 | 0.582 | 0.620 | 0.562 | -0.061 | +0.040 [-0.036, +0.116] |
| mert_reg | 0.593 | 0.604 [0.549, 0.653] | 0.630 | 0.569 | -0.055 | +0.062 [-0.017, +0.132] |
| GBM + mert_love | 0.654 | 0.561 | 0.649 | 0.625 | +0.006 [-0.012, +0.027] | +0.019 [-0.028, +0.064] |
| GBM + mert_reg | 0.666 | 0.587 | 0.655 | 0.639 | +0.018 [-0.004, +0.040] | +0.045 [-0.001, +0.085] |
**Not kept by the rule** (M2 lower bound -0.001, just under zero). Two audio variants were compared, so the better-looking one is selection-biased. Direction is consistent with COLD-REVIEW (audio adds a little on reach-matched and within-artist pairs, nothing on overall), and the continuous target beats the binary one on every metric in this sample. Probability it is real and worth ~+0.03 M2: 35%.

## Test 3: filtering Spotify's own picks (cr2_served.py, descriptive)
Same pooled set, AUC within the context where the owner meets the song:
| subset | n (loved) | love rate | GBM AUC | MERT-reg AUC | GBM + MERT-reg |
|---|---|---|---|---|---|
| Discover Weekly + Release Radar | 65 (10) | 15% | 0.82 [0.75, 0.90] | 0.76 [0.65, 0.87] | 0.83 |
| all Spotify-made playlists | 182 (36) | 20% | 0.75 | 0.51 | 0.68 |
| owner shuffle pools (Mega Playlist, Upbeat) | 356 (55) | 15% | **0.52 [0.47, 0.58]** | **0.60 [0.55, 0.65]** | 0.58 |
Within pools the owner shuffles through (no reach advantage for anything), artist-based features are at chance and audio is above chance (lower bound 0.55): top 30% by audio has a 22% love rate against 15% base (lift 1.4x). DW/RR is too small (10 loved) to say anything; the GBM's 0.82 there is artist familiarity, i.e. Spotify serves known artists, and the model only picks the familiar ones. This is the nearest thing in the data to "a filter on a served pool", and it supports a modest audio effect, not a strong one.

## Ranked ideas (probability it materially helps: a lift in love rate of at least 1.3x over the pool's base rate on unreached songs)
1. **Explicit-label loop with the owner (blind clips, ratings, then retrain on ratings)**: 40%. It is the only route to a label that means "liked most" and it removes replay/reach confounding; today FEEDBACK-1.csv holds 4 verdicts. Use active learning (rate the clips the model is least sure of plus a random control) so each rating is worth most. This is evaluation, not modelling, and nothing offline can replace it.
2. **Audio re-ranker with a continuous engagement target on a pool of Spotify-served or related-artist songs** (MERT now; essentia combo gave +0.014 on dev folds in W6): 30%. Test 2 and 3 are the evidence; small and not decided.
3. **A better candidate source** (not a ranker): 25% by itself; every offline pool tried (LB similar, playlist co-occurrence, artist top-100) recalls 0-32% and ranks at random. Spotify-served pools carry the owner's own history (Spotify already filters them for familiarity), so the added value of a filter there is bounded by what Spotify leaves on the table.
4. Different audio encoders (CLAP, MusiCNN, Discogs-EffNet, full-track instead of 30 s preview, lyrics/vocal): 12% each; same label noise ceiling, 358 held-out is too small to rank encoders (the harness's gap between best audio variants is ~0.01).
5. Personal embedding / contrastive on loved vs dropped: 8%; MERT + logistic/kNN is already this and gives 0.55-0.60.
6. Positive-unlabelled learning: 6%. Unplayed songs are not negatives, but the training set is first listens (labelled by behaviour), so PU only matters for the pool, where there are no labels at all.
7. Within-session sequence signals: 5%; only usable for ordering a queue, not for choosing unseen songs.
8. Reach-debiased training (tested, test 1): 3%. Skip/completion implicit feedback: 2%.

## Evaluation advice
- Report M2 and the shuffle-pool AUC next to M1; use rolling-origin pooling (here 47k pairs instead of 986) so intervals are +-0.03 instead of +-0.1.
- "Loved" is still replay. The blind-rating protocol in COLD-REVIEW section 4 stays the decisive test; with ratings, include a random-from-pool arm matched on popularity.
- Multiple-comparison note: tests 1 and 2 compared 5 and 4 variants; none passed, so no correction is needed, but the audio lead (test 2) is the best of two and must be treated as unreplicated.
