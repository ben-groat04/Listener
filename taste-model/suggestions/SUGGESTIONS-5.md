# SUGGESTIONS-5 (song-level: similarity votes from loved songs)

**Read this first.** The song-similarity score did not work on the evaluation fixed in advance, so this list is not backed by evidence. On first listens since 2026-06-01 (359 songs, 99 loved) it ranks loved above not-loved songs 50% of the time (AUC 0.501 [0.471, 0.530]; 50% is a coin flip), against 66% for the current model (AUC 0.662 [0.619, 0.705]). The paired difference is -0.161 (80% interval -0.210 to -0.114). Only 64 of 359 songs got any similarity vote. Combining it with the current model made it worse (-0.034, 80% interval -0.059 to -0.007), so the combination is not kept. At the 2026-11-20 cutoff, 0 of the 16 backtest targets were in the top 500 song-similarity candidates and 0 in the top 2,000 (pool 9,510); the artist-pool methods found 2/16 (5/16 combined). Full numbers: SONG-LEVEL.md.

Score = sum over the owner's loved songs of (recency weight, half-life 1 year) x (ListenBrainz similarity to the candidate, scaled so a song's closest neighbour = 1). 713 loved songs with similarity data are used as seeds. Candidates are only songs that appear as neighbours of loved songs; no artist list is used. At most 2 per artist; never played; seasonal/live/remix/remaster/demo/cover versions removed. "Owner's plays" is information only and is not used in the score.

| # | Title | Artist | Score | Similar to (top 2 of your loved songs) | Your plays of artist (365 d) | Deezer |
|---|---|---|---|---|---|---|
| 1 | Do I Wanna Know? | Arctic Monkeys | 14.17 | Arcade Fire - We Used To Wait; Neon Trees - Sleeping With A Friend | 0 | [link](https://www.deezer.com/track/70322130) |
| 2 | Song 2 | Blur | 12.79 | Blondie - Maria - Radio Edit; Bruce Springsteen - No Surrender | 3 | [link](https://www.deezer.com/track/3102130) |
| 3 | Where Is My Mind? | Pixies | 7.39 | Arcade Fire - We Used To Wait; Pink Floyd - Take It Back | 1 | [link](https://www.deezer.com/track/936899) |
| 4 | Bohemian Rhapsody | Queen | 6.69 | Blondie - Maria - Radio Edit; Genesis - Home by the Sea - 2007 Remaster | 5 | [link](https://www.deezer.com/track/4091937401) |
| 5 | My Number | Foals | 6.35 | Augustines - Cruel City; DMA'S - Silver | 3 | [link](https://www.deezer.com/track/1230076612) |
| 6 | Scar Tissue | Red Hot Chili Peppers | 6.16 | Live - Lightning Crashes; Incubus - Love Hurts | 3 | [link](https://www.deezer.com/track/725254) |
| 7 | Electric Feel | MGMT | 6.09 | Arcade Fire - We Used To Wait; Hockey - Song Away | 13 | [link](https://www.deezer.com/track/536484) |
| 8 | Iris | Goo Goo Dolls | 5.70 | Switchfoot - Dare You to Move; Switchfoot - Your Love Is a Song | 0 | not found |
| 9 | A‐Punk | Vampire Weekend | 5.49 | Arcade Fire - We Used To Wait; Hockey - Song Away | 0 | [link](https://www.deezer.com/track/66537484) |
| 10 | When the Sun Goes Down | Arctic Monkeys | 5.41 | Kasabian - Where Did All the Love Go?; The Sounds - Painted By Numbers | 0 | [link](https://www.deezer.com/track/4315319) |
| 11 | The High Road | Broken Bells | 5.32 | Arcade Fire - We Used To Wait; Hockey - Song Away | 0 | [link](https://www.deezer.com/track/5417700) |
| 12 | Tighten Up | The Black Keys | 5.09 | Arcade Fire - We Used To Wait; The Airborne Toxic Event - Changing | 3 | [link](https://www.deezer.com/track/14614075) |
| 13 | Ways to Go | Grouplove | 5.06 | Neon Trees - Sleeping With A Friend; Bad Suns - We Move Like the Ocean | 0 | [link](https://www.deezer.com/track/67776173) |
| 14 | Young Folks | Peter Bjorn and John | 4.65 | The Sounds - Painted By Numbers; Metric - Help I'm Alive | 0 | [link](https://www.deezer.com/track/4194903) |
| 15 | No Surprises | Radiohead | 4.47 | Arcade Fire - We Used To Wait; The National - Lit Up | 2 | [link](https://www.deezer.com/track/138539157) |
| 16 | Smells Like Teen Spirit | Nirvana | 4.10 | Blondie - Maria - Radio Edit; Oasis - Slide Away - Remastered | 0 | [link](https://www.deezer.com/track/13693497) |
| 17 | Skinny Love | Bon Iver | 3.94 | Frightened Rabbit - Head Rolls Off; The National - Lit Up | 0 | [link](https://www.deezer.com/track/73916142) |
| 18 | Here Without You | 3 Doors Down | 3.91 | David Cook - Come Back to Me; Creed - One Last Breath | 0 | [link](https://www.deezer.com/track/2172900) |
| 19 | There Is a Light That Never Goes Out | The Smiths | 3.86 | INXS - Don't Change; Pulp - Something Changed | 3 | [link](https://www.deezer.com/track/5093617) |
| 20 | Karma Chameleon | Culture Club | 3.80 | Blondie - Maria - Radio Edit; Madonna - Like a Prayer | 0 | [link](https://www.deezer.com/track/3152791) |
| 21 | Over My Head (Cable Car) | The Fray | 3.78 | David Cook - Come Back to Me; Lifehouse - First Time | 27 | [link](https://www.deezer.com/track/7674864) |
| 22 | My Type | Saint Motel | 3.78 | Bad Suns - We Move Like the Ocean; Atlas Genius - A Perfect End | 0 | [link](https://www.deezer.com/track/79959586) |
| 23 | Little Games | The Colourist | 3.75 | Night Riots - Holsters; Bad Suns - We Move Like the Ocean | 1 | not found |
| 24 | Ruby | Kaiser Chiefs | 3.68 | Kasabian - Where Did All the Love Go?; Hockey - Song Away | 4 | [link](https://www.deezer.com/track/93915710) |
| 25 | Oxford Comma | Vampire Weekend | 3.60 | Arcade Fire - We Used To Wait; The Airborne Toxic Event - Changing | 0 | not found |
| 26 | Paranoid Android | Radiohead | 3.57 | Arcade Fire - We Used To Wait; Oasis - Slide Away - Remastered | 2 | [link](https://www.deezer.com/track/138539973) |
| 27 | Blue Monday | New Order | 3.51 | The Cult - She Sells Sanctuary; Talk Talk - Living in Another World - 1997 Remaster | 2 | [link](https://www.deezer.com/track/706051) |
| 28 | Come as You Are | Nirvana | 3.50 | Blondie - Maria - Radio Edit; Oasis - Slide Away - Remastered | 0 | [link](https://www.deezer.com/track/1543592132) |
| 29 | Anna Sun | WALK THE MOON | 3.47 | Neon Trees - Sleeping With A Friend; Atlas Genius - If So | 3 | [link](https://www.deezer.com/track/34792281) |
| 30 | Unwell | Matchbox Twenty | 3.32 | Lifehouse - Everything; Lifehouse - First Time | 1 | [link](https://www.deezer.com/track/663165) |
