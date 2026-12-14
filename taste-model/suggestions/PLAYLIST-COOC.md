# PLAYLIST-COOC: song co-occurrence in public Deezer playlists

Scripts: `pl_fetch.py` (search + playlist tracks, cached in git-ignored `.cache/dzpl/http`), `pl_eval.py` (graph, scores, evaluation; output `.cache/dzpl/eval.json`).

## Verdict
**Does not work.** The playlist score has no positive held-out signal: AUC 0.420 (NPMI) and 0.422 (count), below a coin flip, and -0.24 against the GBM (80% interval -0.295 to -0.195). The combination with the GBM is worse than the GBM alone (-0.10, not kept). At the 2026-11-20 backtest it puts 0 of 16 targets in the top 500 or top 2,000 (4 are in the pool at all). Songs that co-occur with the owner's loved songs are *less* often loved (19.6% vs 32.6% for uncovered), so the source mostly surfaces hits and the owner's own already-played artists.

## Budget (live Deezer requests, 0 quota errors, about 1 request/s effective with a 0.3 s gap; no 429s)
| step | requests | est. minutes |
|---|---|---|
| playlist search, 2,166 distinct queries (1,441 loved "artist title", 359 held-out "artist title", 468 artist names; limit 100) | 2,166 | ~36 (est. 11 at 4 req/s; actual rate was lower) |
| playlist tracks, 6,000 playlists (limit 300) | 6,000 | ~48 |
| total | 8,166 | ~84 |

Search found 57,751 distinct playlists (42,015 with 2-300 tracks, 937 over 300 skipped, 14,799 under 2). Selection (fixed in advance): playlists hit by the most distinct queries first, then those with at least 10 tracks, then by size; cap 6,000. 5,986 fetched OK; 1,667 removed as exact or near duplicates (Jaccard >= 0.8 on song sets); **4,319 playlists used, 129,114 playlist-track entries, 73,194 distinct songs**. Songs matched on normalised artist + version-stripped title (the song-level key used elsewhere).

## Method (fixed in advance)
Seeds = the owner's loved first listens (1,438 distinct songs; 1,083 appear in at least one playlist). Score(candidate, t) = sum over seeds with love time before t (and not the candidate itself) of NPMI(seed, candidate) x co/(co+5), over pairs that co-occur at least once (k = 5 chosen a priori). NPMI = log(p(s,t)/(p(s)p(t))) / -log p(s,t), probabilities over the 4,319 playlists. Count variant = sum of co-occurrence counts. Combination = z(GBM) + z(signed log of score). Supplementary (not pre-specified, labelled as such): "cross" variant ignoring seeds by the candidate's own artist, since artist-named playlists make same-artist pairs dominant.

## Held-out AUC (first listens from 2026-06-01, n = 359, 99 loved; artist-cluster bootstrap, 1,000 resamples, seed 0, 80% interval)
| score | AUC | paired delta vs GBM | kept |
|---|---|---|---|
| current GBM | 0.662 [0.619, 0.705] | | |
| NPMI (shrunk) | 0.420 [0.378, 0.460] | -0.242 [-0.295, -0.195] | |
| count | 0.422 [0.380, 0.461] | -0.241 [-0.294, -0.194] | |
| GBM + NPMI | 0.562 [0.510, 0.612] | -0.100 [-0.132, -0.070] | no |
| GBM + count | 0.565 [0.512, 0.616] | -0.097 [-0.130, -0.067] | no |
| supplementary: NPMI, cross-artist seeds only | 0.444 [0.408, 0.476] | -0.219 [-0.271, -0.175] | |
| supplementary: count, cross-artist | 0.446 [0.411, 0.479] | -0.217 [-0.269, -0.173] | |
| supplementary: GBM + NPMI cross | 0.572 [0.518, 0.621] | -0.090 [-0.122, -0.063] | no |

Zero scores (uncovered songs) tie and rank mid-table, so the below-chance AUC comes from the covered songs scoring higher but being loved less.

## Coverage
| variant | covered | love rate covered / uncovered | AUC on covered subset: score (NPMI / count) | GBM on same subset |
|---|---|---|---|---|
| all seeds | 138 of 359 (38.4%) | 19.6% / 32.6% | 0.474 / 0.488 | 0.677 |
| cross-artist seeds | 86 of 359 (24.0%) | 18.6% / 30.4% | 0.439 / 0.485 | 0.838 |

Even where there is coverage, the score is at or below chance.

## Backtest at 2026-11-20 (16 targets of BACKTEST-2)
Seeds = loved before the cutoff that appear in the graph; pool = songs co-occurring with a seed in at least one playlist, minus anything played before the cutoff.
| method | top 500 | top 2,000 | in pool | pool size |
|---|---|---|---|---|
| NPMI | 0/16 | 0/16 | 4/16 | see `.cache/dzpl/eval.json` |
| count | 0/16 | 0/16 | 4/16 | same |
Ranks in pool (NPMI): We Used To Wait (Arcade Fire) 2,167; Save Me (Embrace) 4,645; Hold On (Sons of the East) 15,896; New Country (Racing Glaciers) 22,142; the other 12 not in the pool. Targets were not queried, so the pool is not tuned to them.

## Caveats
- Look-ahead: playlists are today's, and the held-out songs' artists and "artist title" were queried, which favours the method; it still fails.
- Playlist search matches playlist titles, not contents, so queries by "artist title" mostly return artist-named or generic playlists. The 6,000-playlist cap sampled 6,000 of 42,015 eligible; the sample is biased toward playlists matching several queries (popular artists), and p(song) is estimated on that biased sample.
- Seeds by small artists mostly have no playlist hits (355 of 1,438 seeds absent from the graph).
