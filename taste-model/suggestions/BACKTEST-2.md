# BACKTEST-2: can we find tracks the owner will start playing?

Scripts: `bt_common.py`, `bt3_fetch.py` (fetch), `bt3_eval.py` (recall and rankers). Caches in git-ignored `.cache/bt2/`.
Data: streams to 2026-12-14; seeds and features use only pre-cutoff plays. Matching is artist + normalised title.

## Targets
Tracks never played before the cutoff and played >= 5 times in the next 6 weeks (Nov cutoff: to 2026-12-14, 3.5 weeks).
Targets whose release date (Deezer album list) is after the cutoff and that are not in the pool are removed as unreleased.

| cutoff | targets | unreleased | eligible | by artist with >=20 prior plays | 1-19 prior plays | never played artist |
|---|---|---|---|---|---|---|
| 2026-02-01 | 20 | 1 | 19 | 13 | 2 | 4 |
| 2026-05-01 | 41 | 5 | 36 | 9 | 10 | 17 |
| 2026-08-01 | 44 | 4 | 40 | 18 | 8 | 14 |
| 2026-11-20 | 17 | 1 | 16 | 11 | 1 | 4 |
| total | 122 | 11 | 111 | 51 | 21 | 39 |

Only 46% of targets are by artists the owner already plays regularly. 35% are by artists never played.

## Sources and fetch budget (live Deezer requests, 1,991 in total, about 25 min at the throttle)
| step | requests |
|---|---|
| artist search (438 artists with >=20 plays before 2026-11-20; 204 uncached) | 204 |
| artist top-100 | 438 |
| artist album list (release dates) | 438 |
| tracks of albums released in the 8 weeks before each cutoff (930 albums) | 930 |

Not fetched: full discographies of all albums (about 438 x 12 = 5,000+ requests). Top-100 per artist is the depth used.

## Recall (targets in pool / eligible targets)
| cutoff | known-artist top-100 (pool) | new releases, last 8 weeks (pool) | union (pool) |
|---|---|---|---|
| 2026-02-01 | 8/19 (15,487) | 2/19 (840) | 9/19 (16,026) |
| 2026-05-01 | 7/36 (16,455) | 1/36 (586) | 8/36 (16,819) |
| 2026-08-01 | 9/40 (17,462) | 5/40 (692) | 14/40 (17,876) |
| 2026-11-20 | 5/16 (18,517) | 2/16 (1,060) | 5/16 (19,032) |
| all | 29/111 (26%) | 10/111 (9%) | 36/111 (32%) |

Round 1 at the Nov cutoff (for comparison): round-1 method 2/16, top-tracks' artists 0, rising artists 1, barely-played deep top-30 1, ListenBrainz similar 1.
ListenBrainz similar artists were only run for the Nov cutoff (not repeated per cutoff). Unplayed-artist targets (39) cannot come from known-artist sources at all.
Recall is therefore about one third, and most misses are never-played or rarely-played artists.

## Ranking (pool ~16-19k; where the found targets land)
Rankers: artist plays in the last 90 days / 365 days / total (ties by Deezer rank), Deezer track rank, release recency, z-score combinations, a bonus for new releases.
Targets found per cutoff: 9, 8, 14, 5 (36 total). Hits in top 30 / top 100 / top 300 of the pool, summed over cutoffs:

| ranker | top30 | top100 | top300 | median percentile (per cutoff: Feb / May / Aug / Nov) |
|---|---|---|---|---|
| random | 0 | 0 | 1 | 45 / 47 / 42 / 59 |
| deezer_rank | 0 | 0 | 0 | 61 / 67 / 70 / 48 |
| artist_total | 0 | 1 | 1 | 18 / 37 / 31 / 16 |
| artist_365 | 0 | 1 | 2 | 5 / 16 / 14 / 15 |
| artist_90 | 1 | 2 | 6 | 3.6 / 26 / 12.5 / 14.6 |
| recent_release | 0 | 2 | 8 | 64 / 24 / 55 / 92 |
| a365 + rank | 1 | 1 | 1 | 13 / 37 / 24 / 16 |
| a90 + a365 + rank | 1 | 1 | 2 | 5.6 / 37 / 17 / 11.5 |
| a365 + rank + new-release bonus | 4 | 5 | 8 | 16 / 39 / 6 / 11 |
| a365 + per-artist-pop | 0 | 1 | 5 | 12.5 / 8 / 12 / 4.4 |

Best ranker (a365 + rank + new-release bonus): 4/111 eligible targets in the top 30 (3.6%), 5/111 in the top 100 (4.5%). Weights were set a priori, not tuned, and that is still too few to trust. Deezer popularity ranks targets worse than random: the owner plays album tracks, not hits.
Artist-level plays order the artists well (the targets' artists sit in the top 5-15% of the pool) but cannot choose among each artist's ~40 tracks.

## Audio model
Not run. The best cheap shortlist (top 10%, ~1,700 tracks) holds about 15 of the 36 found targets, so audio would have to place them in the top 100 of 1,700 (6%), which is the random rate, and round 1 (2/16) showed no such ability. About 2,500 clips (~1.5 h of MERT at 2.2 s/clip plus downloads) was judged not worth the usage.

## Verdict
The pipeline does not work well enough. Recall is 32% of eligible targets and the best ranking puts about 4.5% of targets in the top 100. No SUGGESTIONS-2 list was produced.
What would be needed: (1) a within-artist track ranker (the unsolved part: which of an artist's 40 unplayed tracks gets played), (2) new-artist discovery (35% of targets are by never-played artists, 4 of the 16 Nov targets are likely Smart Shuffle), (3) more targets, since 111 gives wide uncertainty.
