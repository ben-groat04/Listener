# LIKE-MODEL and SUGGESTIONS-3

**Held-out result in plain words.** Trained on songs first heard before 2026-06-01, the model puts a song the owner went on to love above one they did not about 66% of the time on later first listens (AUC 0.66, 80% interval 0.62-0.70; 0.5 is a coin flip). Among artists the owner already plays it is 0.65. For artists never played before it is 0.86 on only 43 songs, but this is mostly the owner's habit (see below) and cannot be used for the list, whose artists are all already played. Both baselines score below a coin flip on this label (0.38 and 0.41), so the model clearly beats them, but 0.65 is modest: **the owner's verdicts on this list are the real test.**

## Label and data
- First listen = first stream of an (artist id, normalised title); first listens from 2021-01 on (data starts 2020-06, so 2021 first listens may include songs heard earlier; 423 rows from 2021-2022 have a love rate of ~50%).
- Label (evalkit's existing "love", reused for comparability): >= 6 plays on >= 3 distinct days within 90 days of the first listen (first listen counts). Alternative label "kept": >= 4 plays within 56 days.
- 4,857 first listens (love label known for the 4,606 first heard by 2026-09-15). Train: 4,247 (1,150 loved). Held-out (2026-06-01 to 2026-09-15): 359 (99 loved, 27.6%); alt label 458 held-out (149 kept).
- Features use only data before the first listen: artist plays 30/90/365 d and total, days since last/first artist play, trend, skip rates, artist's tracks tried, smoothed love/kept rate of the artist's earlier first listens (only labels already matured), artist first listens in 365 d, global plays and new-song share in the last 30 d, title flags (seasonal, cover, live, remix, remaster). Deezer metadata where the track is in the cache (61% of first listens; missing indicator `has_dz`): track popularity (and relative to the artist's top track), within-artist popularity rank, duration, release age, new-release flag, album size, album-mates already played, compilation flag. contextId not used. Caveat: the Deezer rank is today's value, not the value at the first listen.
- GBM: LightGBM, 250 trees, lr 0.03, 8 leaves, min 40 per leaf, bagging 0.8, 5 seeds averaged; fixed, no tuning.

## Held-out AUC (artist-cluster bootstrap, 1,000 resamples, 80% interval)
| score | love label (n=359) | kept label (n=458) |
|---|---|---|
| GBM, all features | 0.662 [0.619, 0.705] | 0.647 [0.611, 0.686] |
| GBM, listening features only (no Deezer) | 0.581 [0.524, 0.636] | 0.528 [0.475, 0.580] |
| artist plays 365 d alone (a) | 0.380 [0.341, 0.422] | 0.447 [0.407, 0.487] |
| hand-set ranker, BACKTEST-2 (b) | 0.405 [0.362, 0.449] | 0.457 [0.416, 0.500] |
| GBM minus (a), paired | +0.283 [+0.22, +0.34] | +0.200 [+0.15, +0.25] |
| GBM minus (b), paired | +0.257 [+0.20, +0.31] | +0.190 [+0.14, +0.24] |

Subsets (love label): never-played artist n=43 (20 loved): GBM 0.861 [0.785, 0.941], (a) 0.5 (all tied), (b) 0.346; artist already played n=316: GBM 0.652, (a) 0.414, (b) 0.449; Deezer-matched n=207: GBM 0.664; no match n=152: GBM 0.644.
Sensitivity: without the two global (all-listening) features the love AUC is 0.689; without them and without days-since-last-artist-play 0.654, so the result does not hang on one feature.

## What drives it
- Love rate by artist plays in the prior 365 d at first listen (held-out): never-played artist 48%, 1-20 plays 28%, 21-100 plays 25%, >100 plays 21%. Songs first tried from heavily played artists are less often loved (they are often just the rest of an album heard in passing), and trying a new artist is a deliberate act that more often sticks. That is why artist plays alone and the hand-set ranker are below chance here, and why the never-played subset scores high. It does not transfer to the candidate pool, which only has already-played artists.
- Gain importance (love): days since last artist play 0.12, global plays last 30 d 0.08, release age 0.08, album-mates already played 0.08, popularity relative to the artist's top track 0.06. Held-out permutation importance: days since last artist play 0.059, album-mates played 0.017, release age 0.016, artist's tracks tried 0.016.

## Audio (MERT avg21_dev)
Not tested. The MERT caches belong to the evalkit dev pool, which stops at 2025-04-01 (DEV_END), so none of the 2026 held-out first listens can be joined; no new MERT computed.

## Verdict
Learning from first listens gives a real but modest signal: about +0.26 AUC over the old baselines on this label (which are below chance on it), and 0.65 AUC within already-played artists. Held-out n is small (99 loved), the Deezer-metadata part helps (0.58 -> 0.66) but covers only 61% of first listens, and the scores in the candidate pool are compressed (0.10-0.35, mostly 0.2-0.3), so expect many misses. The top of the pool is dominated by artists the owner plays a lot: none of the pool's top 100 scores belong to a low-play artist (<= 20 plays in 365 d), though they are 66% of the pool. The 8 discovery rows (rows 23-30) are forced by the quota from candidates scoring in the pool's top 5%, and rank below the familiar-artist rows.

## SUGGESTIONS-3
30 songs, max 2 per artist, unplayed tracks of artists with >= 10 lifetime plays (Deezer top-100s + albums; seasonal, live, remix, remaster, acoustic, demo, cover, compilation versions removed; nothing ever played by artist + title). Score = model's predicted chance the song is loved (>= 6 plays on >= 3 days within 90 days). Rows 23-30 are the discovery bucket (artist <= 20 plays in the last 365 d).

| # | Title | Artist | Album (year) | Artist plays 365d | Bucket | Score | Deezer |
|---|---|---|---|---|---|---|---|
| 1 | Mack The Knife | Robbie Williams | Swing When You're Winning (2003) | 225 | familiar (>20 plays/365d) | 0.35 | [link](https://www.deezer.com/track/3099825) |
| 2 | Bongo Bong And Je Ne T'Aime Plus | Robbie Williams | Rudebox (2009) | 225 | familiar (>20 plays/365d) | 0.35 | [link](https://www.deezer.com/track/4303771) |
| 3 | Going Through Something | Neon Trees | I Can Feel You Forgetting Me (2020) | 64 | familiar (>20 plays/365d) | 0.35 | [link](https://www.deezer.com/track/1029146712) |
| 4 | Recover | Neon Trees | Sink Your Teeth (2024) | 64 | familiar (>20 plays/365d) | 0.35 | [link](https://www.deezer.com/track/2777665841) |
| 5 | Fall Behind | Moses Mayfield | The Inside (2009) | 106 | familiar (>20 plays/365d) | 0.33 | [link](https://www.deezer.com/track/97400490) |
| 6 | By Your Side | The Runaway Club | The Runaway Club (2014) | 31 | familiar (>20 plays/365d) | 0.33 | [link](https://www.deezer.com/track/74671038) |
| 7 | Never Be Friends | The Runaway Club | Never Be Friends (2024) | 31 | familiar (>20 plays/365d) | 0.33 | [link](https://www.deezer.com/track/2672592142) |
| 8 | Kaleidoscope Jesus | Lauren Daigle | Lauren Daigle (2023) | 64 | familiar (>20 plays/365d) | 0.31 | [link](https://www.deezer.com/track/2386536855) |
| 9 | Let It Be A Hallelujah | Lauren Daigle | Let It Be A Hallelujah (2025) | 64 | familiar (>20 plays/365d) | 0.31 | [link](https://www.deezer.com/track/3463762651) |
| 10 | A Long Time Away | Shearwater | Jet Plane and Oxbow (2016) | 25 | familiar (>20 plays/365d) | 0.30 | [link](https://www.deezer.com/track/1137151792) |
| 11 | Even Song | Shearwater | The New World (2026) | 25 | familiar (>20 plays/365d) | 0.30 | [link](https://www.deezer.com/track/3923014171) |
| 12 | Turn | Ten Fé | Hit the Light (2017) | 117 | familiar (>20 plays/365d) | 0.30 | [link](https://www.deezer.com/track/134627383) |
| 13 | Another Way | Ten Fé | Hit the Light (2017) | 117 | familiar (>20 plays/365d) | 0.30 | [link](https://www.deezer.com/track/134627389) |
| 14 | Stand Up | The Prodigy | Invaders Must Die (2009) | 50 | familiar (>20 plays/365d) | 0.30 | [link](https://www.deezer.com/track/3654033052) |
| 15 | World's on Fire | The Prodigy | Invaders Must Die (2009) | 50 | familiar (>20 plays/365d) | 0.30 | [link](https://www.deezer.com/track/3654033032) |
| 16 | Young Parisians | Adam & The Ants | Young Parisians (2023) | 29 | familiar (>20 plays/365d) | 0.29 | [link](https://www.deezer.com/track/2496580161) |
| 17 | Lady | Adam & The Ants | Lady (2023) | 29 | familiar (>20 plays/365d) | 0.29 | [link](https://www.deezer.com/track/2496580271) |
| 18 | Distraction/Losing Sleep | City Calm Down | Echoes In Blue (2018) | 52 | familiar (>20 plays/365d) | 0.29 | [link](https://www.deezer.com/track/1879827707) |
| 19 | In A Restless House | City Calm Down | In A Restless House (2015) | 52 | familiar (>20 plays/365d) | 0.29 | [link](https://www.deezer.com/track/1879829817) |
| 20 | I'm Not Ashamed | Delirious? | Cutting Edge 3 & 4 (2012) | 43 | familiar (>20 plays/365d) | 0.29 | [link](https://www.deezer.com/track/3399666021) |
| 21 | Find Me In The River | Delirious? | Cutting Edge 3 & 4 (2012) | 43 | familiar (>20 plays/365d) | 0.29 | [link](https://www.deezer.com/track/3399666031) |
| 22 | Don't Kill The Messenger | Night Riots | Love Gloom (2017) | 63 | familiar (>20 plays/365d) | 0.29 | [link](https://www.deezer.com/track/3388577501) |
| 23 | Titfield Thunder | Norman Greenbaum | Back Home Again (2023) | 8 | discovery (<=20 plays/365d) | 0.29 | [link](https://www.deezer.com/track/2338685285) |
| 24 | Petaluma | Norman Greenbaum | Petaluma (2023) | 8 | discovery (<=20 plays/365d) | 0.29 | [link](https://www.deezer.com/track/2338775365) |
| 25 | The Day | The Exploding Boy | Alarms! (2018) | 7 | discovery (<=20 plays/365d) | 0.28 | [link](https://www.deezer.com/track/461113002) |
| 26 | Go Surrender | The Exploding Boy | Go Surrender (2026) | 7 | discovery (<=20 plays/365d) | 0.28 | [link](https://www.deezer.com/track/3906042011) |
| 27 | Various Storms & Saints | Florence + The Machine | How Big, How Blue, How Beautiful (2015) | 11 | discovery (<=20 plays/365d) | 0.28 | [link](https://www.deezer.com/track/1762960507) |
| 28 | Blinding | Florence + The Machine | Between Two Lungs (2010) | 11 | discovery (<=20 plays/365d) | 0.28 | [link](https://www.deezer.com/track/7561783) |
| 29 | Think About You | Guns N' Roses | Appetite For Destruction (2018) | 8 | discovery (<=20 plays/365d) | 0.27 | [link](https://www.deezer.com/track/518457322) |
| 30 | So Fine | Guns N' Roses | Use Your Illusion II (2022) | 8 | discovery (<=20 plays/365d) | 0.27 | [link](https://www.deezer.com/track/505510292) |
