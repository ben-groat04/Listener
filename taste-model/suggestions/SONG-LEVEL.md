# SONG-LEVEL: song-to-song similarity suggestions

Scripts: `song_prep.py` (first listens, love-time, current GBM held-out scores), `song_lb.py` (ListenBrainz labs client, cached), `song_fetch.py` (mapping + similarity fetch), `song_eval.py` (evaluation), `song_suggest.py` (SUGGESTIONS-5.md). Caches in git-ignored `.cache/song/`.

## Verdict
**Does not work.** The song-similarity vote score has no held-out signal (AUC 0.501, a coin flip; -0.161 versus the current GBM, 80% interval -0.210 to -0.114), the combination is worse than the GBM alone, and at the backtest cutoff it finds 0 of 16 targets in the top 2,000. The cause is coverage and popularity, not the principle: the source knows neighbours mainly of popular songs. SUGGESTIONS-5 was written as asked but is not evidence-backed (mostly well-known hits). No candidate-song search should be based on this source.

## Source and coverage (step 0)
- Source: ListenBrainz labs, no token needed. `acr-lookup/json?artist_credit_name=..&recording_name=..` (fuzzy artist+title to recording MBID) and `similar-recordings/json?recording_mbids=..&algorithm=..`. The earlier empty results were MBIDs with no data, not wrong algorithm names: the form at /similar-recordings lists 7 algorithms; used `session_based_days_9000_session_300_contribution_5_threshold_15_limit_50_skip_30` (primary) and `..._days_7500_..._top_n_listeners_1000` (sensitivity). Serial requests take about 5-9 s; 16 threads gave about 10 requests/s with no throttling. Generic User-Agent, only public artist and title strings sent.
- Feasibility sample, the 30 most-played loved songs: 26 mapped to an MBID, 20 returned similar songs (mean 62 neighbours over all 30, about 93 for those 20, max 100). Failures: titles with "Remaster"/"Instrumental" (fixed by stripping version text) and obscure songs (Laplage, Jo Blankenburg, Levi Niha, Killers "Shot At The Night": MBID found, list empty).
- Full run, all 1,441 loved first listens: 1286 mapped (89%), 713 with at least one neighbour (49%), mean 57 neighbours. Held-out first listens mapped: 316 of 359.
- The similarity lists are today's data, so a held-out score can use neighbour information from after the first listen; that favours the method, and it still shows nothing.

## Method (fixed in advance)
Seeds = loved songs whose label was already met before the date (6 plays on 3 days within 90 days, plays up to then only). Weight = 0.5^(age/365 d since the label was met). Neighbour score scaled so each list's top = 1. Score = sum over seeds of weight x scaled similarity, matched forward (candidate in seed's list) and reverse (seed in candidate's list) by artist + normalised title, so recording variants merge. Combination = z(GBM) + z(log(1 + 10 x votes)), equal weights, kept only if the paired delta's lower 80% bound > 0.

## (a) Held-out AUC, first listens from 2026-06-01 (n=359, 99 loved), artist-cluster bootstrap, 80% interval
| score | AUC | paired delta vs GBM |
|---|---|---|
| current GBM | 0.662 [0.619, 0.705] | |
| song-similarity votes | 0.501 [0.471, 0.530] | -0.161 [-0.210, -0.114] |
| forward votes only | 0.507 [0.481, 0.533] | -0.155 [-0.204, -0.108] |
| reverse votes only | 0.494 [0.466, 0.523] | -0.168 [-0.216, -0.121] |
| GBM + song-similarity (z-sum) | 0.628 [0.582, 0.673] | -0.034 [-0.059, -0.007], not kept |
| sensitivity: union of both algorithms, votes | 0.501 [0.470, 0.529] | -0.161 [-0.210, -0.114] |
| sensitivity: union, combination | 0.624 [0.577, 0.669] | -0.038 [-0.064, -0.011], not kept |

Only 64 of 359 held-out songs received any vote (union: 67). Love rate with votes 28.1%, without 27.5%. Within the voted subset the votes' AUC is 0.45 versus 0.70 for the GBM. About 82% of songs tie at zero, and where there are votes they do not point at loved songs.

## (b) Backtest at 2026-11-20 (16 targets of BACKTEST-2)
710 weighted loved seeds before the cutoff; pool 9,510 unplayed candidates (union of algorithms: 11,927).
| method | top 500 | top 2,000 | anywhere in pool |
|---|---|---|---|
| song-similarity votes (primary) | 0/16 | 0/16 | 1/16 |
| song-similarity votes (union of two algorithms) | 0/16 | 0/16 | 2/16 |
| artist-pool methods (BACKTEST-2) | | | 2/16 (round 1), 5/16 (union of pools) |

Rank of each target in the primary pool:
| title | artist | rank |
|---|---|---|
| All In White | the vaccines | not a candidate |
| Do You Hear Me When I Call? | dylan flynn and the dead poets | not a candidate |
| Nothing's Impossible | walking on cars | not a candidate |
| Carried Away | ten fe | not a candidate |
| To The Grave | weston loney | not a candidate |
| Hold On | sons of the east | not a candidate |
| New Country | racing glaciers | not a candidate |
| Save Me | embrace | not a candidate |
| What I Do | sons of the east | not a candidate |
| The 17th | courteeners | not a candidate |
| Benny's Video | gang of youths | not a candidate |
| Heavy Jacket | courteeners | not a candidate |
| Recognise | sons of the east | not a candidate |
| We Used To Wait | arcade fire | 3961 |
| Evighetsmaskin | terra | not a candidate |
| You Might Think | sons of the east | not a candidate |

Most targets are by small artists (Sons of the East, Courteeners, Racing Glaciers, Ten Fe) that the source does not list as neighbours of anything the owner loves. Two targets were released at or after the cutoff and no method could find them.

## What would change this
A source with song-level neighbours for obscure songs: audio embeddings of the loved songs against candidate previews (needs a candidate pool, which was the earlier problem), or a ListenBrainz user token (header `Authorization: Token ...`) for personalised Radio/recommendations built from the owner's own listens rather than the generic session table. Not tested.

## SUGGESTIONS-5
`SUGGESTIONS-5.md`, written once by `song_suggest.py`. The top of the list is dominated by well-known hubs (Do I Wanna Know?, Song 2, Bohemian Rhapsody): the source's popularity bias, not the owner's taste.
