# COLDREAD-3: should this project stop?

Independent cold read, 2026-12-14. Read: all `suggestions/*.md`, `FEEDBACK-1.csv`, `RESULTS-W6.md`, `reports/sealed-w6/avg21_dev.out` (results only; `.sealed/` not touched, no data modified), `.claude/workflow-notes.md`, and skimmed `song_eval.py`. I did not re-run any code. Where a claim below rests on code, it rests on what the scripts' own output and docstrings say. Where I could not check, I say so.

## Verdict (short)

**CONTINUE, but only with a different, small, time-boxed plan (section 5). Stop the current line: more audio or artist-pool modelling judged by first-listen AUC.** Probability that a home-made recommender beats Spotify's own picks in a blind full-song test: about 10%. Probability that a Spotify-sourced pool plus a filter adds some songs the owner loves that they would not otherwise reach: about 25-30%. Cost: about 2 working days of agent time and 1-2 hours of the owner, with a kill gate after the first day.

## 1. The case for STOP

- **Nothing in the record shows a method that finds songs the owner loves from the open catalogue.** Every offline number is on songs the owner chose to start. The open-catalogue tests are the backtests (about 1-2% precision, 32% recall of a pool built from known artists) and SUGGESTIONS-1 (1 of 30 played).
- **The audio signal is real but small and shrinking.** `avg21_dev`: 0.659 on dev folds, 0.592 sealed (80% interval 0.571-0.613), 0.549 on the 2026-06+ first listens (handicapped, see below). New-artist songs: 0.668 dev, 0.601 sealed. No gain over the incumbent anywhere: sealed difference vs best reference -0.011 (P(better)=0.24); on new artists +0.034 (P=0.84, lower 80% bound -0.007).
- **Everything else was tried and failed:** ListenBrainz song similarity (AUC 0.50, 0/16 backtest), Deezer playlist co-occurrence (0.42, 0/16), popularity normalisation (0.50), catalogue context (worse on new artists), second excerpts, source corrections.
- **Spotify has what this project does not:** billions of co-listening events. A cold audio embedding plus one listener's replay history is very unlikely to beat collaborative filtering, which already found Sons Of The East and which the owner uses. The pool the project can reach (Deezer, ListenBrainz, previews) is a weak substitute.
- **Sunk cost is large:** 6 workflows, about 1,700 lines of scripts in `suggestions/` alone, and a metric (+0.008) that cannot be resolved with the data available.
- **The owner has already sampled most suitable artists** (owner insight in the notes), so a "never played" pool is enriched for misses.

## 2. The case for CONTINUE

- **The signal is not zero.** Sealed 0.592 against a permutation band of 0.466-0.526 is outside the null; new-artist 0.601 with interval 0.544-0.671. The null control passes. The audio carries information the artist name does not.
- **The record has not tested the question it was built for.** Almost every conclusion is conditioned on "tried songs" or on a pool built from known artists. "No evidence of signal in open catalogue" is not "evidence of no signal".
- **The one real list got a usable answer, once.** SUGGESTIONS-1: the owner's verdicts exist for only 4 of 30 rows: 1 yes (All In White, 71 plays), 1 meh, 2 no. The "1 in 30" hit rate counts unheard songs as misses. Precision on heard songs is unknown (1 in 4 on this tiny sample).
- **The cheapest decisive tests have not been run** (section 3, items 1 to 3). A day of work can settle whether a filter on top of Spotify's own output has any chance.
- **A practical value proposition is still open:** the owner does not need to beat Spotify everywhere. A filter that removes Spotify misses (Smart Shuffle and Discover Weekly have many) or raises the hit rate of a pool that Spotify supplies has value even at modest strength.

## 3. Mistakes in reasoning, evaluation and data handling (in order of how much they could have hidden a working approach)

1. **Spotify's own hit rate, the thing to beat, was never measured, although the data holds it.** `COLD-REVIEW` splits first listens by context type (no context 46.5% loved, playlist 20.3%, album 24.4%) but never isolates Discover Weekly, Smart Shuffle, radio or autoplay contexts. Those are the exact "Spotify gives it" cases. Without that baseline, no result (AUC or list) can be read against the question asked. (I did not find where context ids are keyed to Spotify-owned playlists; checking needs the streams file.)
2. **Wrong target for the audio model, then it was judged on a different target again.** Trained and evaluated on "replayed after the owner chose to try it". Replays depend on exposure: the harness's own diagnostics show `exposure_session` alone at 0.644, `replays_first_session` 0.762, and a scrambled-history null control sits at 0.555. So about 0.55 of a 0.66 is structure; the audio gain is 0.05-0.10 AUC. The sealed pass rule (S1: better than chance; S2: beats artist familiarity) is a low bar: artist familiarity scored 0.457 on the sealed folds (below chance), so beating it says little.
3. **The audio scorer was judged while handicapped, then dropped on that evidence.** `SONG-LEVEL-2` B: the model fitted on 2,485 of 4,606 songs, none from the last 14 months; its own caveat says it "may understate". `COLD-REVIEW` then concluded "no song-level signal shown" on a reach-matched test with about 20 contexts and intervals of +-0.1 (its own words: little power). The workflow notes already record that audio was dropped without a head-to-head once. Since the 2026-06 evaluation is on a fixed 359 songs, an under-trained model reading 0.549 is not a refutation of 0.592 sealed.
4. **The two main open-catalogue evaluations contradict each other and the contradiction was not resolved.** Artist plays over 365 days: AUC 0.38 on first listens (below chance: heavily played artists are less often loved), yet the hand-set ranker built on it is the best performer in the backtest (4/111 in top 30), and `LEARNED-RANKER` found artist recency is what the learned model uses. Both cannot describe "taste". The backtest measures "which known-artist track will the owner play next" (reach), the first-listen test measures "which tried song sticks". SUGGESTIONS-2, 3, 4 were built on the first and graded on neither.
5. **Novelty was defined as "not in the stats.fm log since 2020-06".** That is not "unknown to the owner". SUGGESTIONS-2 B and SUGGESTIONS-5 list Bohemian Rhapsody, Smells Like Teen Spirit, Enter Sandman, Do I Wanna Know?, Billie Jean. Lists like these cost the owner's trust without testing anything. SUGGESTIONS-2 A has 5 Christmas tracks of 25. No filter for "obviously known" (global popularity cap, release-year spread) was in place, and a popularity penalty was never applied.
6. **The "anthemic, earnest guitar music" description was never used as a constraint.** SUGGESTIONS-1 top scores include Elle King, Ariana Grande, Too Short, Claptone and Joris Voorn remixes, Madison Beer. "Strong no within 15s" for Elle King (rank 4) is the only feedback line with detail. A pool of chart songs scored only by audio similarity to a taste profile with weak discriminability (AUC 0.6) will produce this. A cheap genre/instrumentation gate (or a simple "does it contain guitar, band vocals, 4/4, build" classifier from the same MERT features or Essentia tags) was not tried as a hard filter on the pool.
7. **The 30-second preview is the wrong unit for the owner's stated taste.** The notes record "a lot of songs I like for specific parts of the music"; anthemic builds and choruses can sit after second 30. Previews are arbitrary excerpts (the notes say so), and the model was trained mostly on Spotify previews but candidates use Deezer previews (about -0.02 to -0.03, undecided). Full-song embeddings were never computed.
8. **Skips and partial plays, the strongest per-song signals in the data, were barely used.** The label is replay count (>= 6 plays on >= 3 days). `playedMs` exists (skip rate appears only as an artist feature in `LEARNED-RANKER`). Per-song fraction-played on first listen is a much richer and faster signal (a skip within 15 s is exactly the Elle King verdict) and gives many times more labelled examples than "loved".
9. **Selection and multiplicity are acknowledged but not priced in the decisions.** More than 25 content variants plus 2 combos on the same dev folds; the final differs from the incumbent by +0.008 with a lower bound of +0.001 (UNDECIDED when the two heaviest folds are left out). The 80% rule is the owner's risk preference, but 80% intervals applied to 30+ comparisons produce winners by chance. The early folds (2021) are at chance for every audio model; the gain shrinks by -0.006 per year.
10. **Data-handling faults recorded in the notes but affecting results:** (a) SUGGESTIONS-4 artist-id mismatch (Two Steps from Hell shown as 0 plays though played 21 times, which drove the #1 rank through "days since last artist play"); (b) SUGGESTIONS-3 relayed with 10 of 30 rows removed; (c) Deezer matching of tried songs only 75% (strict 5 s duration rule), iTunes coverage 8 of 10 folds; (d) played-matching by normalised title plus artist, with 3.4% of plays lacking an artist name; (e) preview-missing songs score 0 by recipe (7 of 359). None invalidates a result alone; together they make list-level claims soft.
11. **No feedback loop.** The project's only list with verdicts has 4 rows. Four lists since then were produced with no verdicts at all. The project's own plan (blind full-song test) is still not run.
12. **Sealed coverage flag misread risk.** The sealed output ends with "INTERPRETATION STOPPED (coverage < 90%)". That flag is for `ref_w4r1_music` (essentia features absent for tried songs); `avg21_dev` has 97.7% MERT coverage on tried songs. The flag does not undermine the `avg21_dev` numbers, but the output prints `ref_w4r1_music` as the best reference (sealed 0.603, not valid), so the "vs best_ref" row compares against an invalid number. Use the comparison against `ref_w4r1_listening` (+0.001, undecided) instead.

## 4. What a professional recommendation team would do with this data, and what was never tried

| # | Practice | Tried? |
|---|---|---|
| 1 | Define the product baseline and measure it from logs: hit rate of each recommendation surface (Discover Weekly, Smart Shuffle, radio) by context | **Never** |
| 2 | Offline evaluation by *source-matched* candidates: score only songs that came to the owner through the same surface and see if the model separates loved from dropped | Partly (context-matched by playlist URI, about 20 contexts, low power); Spotify-surface-only never |
| 3 | Use implicit feedback of all strengths: skip (fraction played), partial play, add-to-library, replay count, as a graded or multi-task label | Binary replay label only; skip rate as artist feature |
| 4 | Collaborative filtering / matrix factorisation on a public interaction dataset (ListenBrainz dumps, MLHD, Million Playlist Dataset) to get item embeddings for unseen songs | Never (only ListenBrainz labs "similar", Deezer playlists search) |
| 5 | Two-tower / hybrid: content tower (audio, text, tags) to cold-start, interaction tower for hot items; fine-tune the audio tower on the target (contrastive on playlists or sessions) | Never (frozen MERT plus ridge) |
| 6 | Sequence/session models of the owner's listening (next-track) | Not tried (session features only as diagnostics) |
| 7 | Text/lyrics embeddings (LRCLIB is reachable, lyrics matter for "earnest, anthemic") | Never |
| 8 | Multiple-instance / full-track audio and chorus detection instead of arbitrary 30 s | Never; 2 excerpts averaged only |
| 9 | Candidate generation from several independent sources, then rank (recall at fixed budget per source) | Done for Deezer artist/related; playlist and LB done; MusicBrainz tags, KEXP/NTS/BBC play logs, Bandcamp, blogs, Discover Weekly embed never |
| 10 | Active learning and exploration: show a few uncertain songs, collect explicit ratings, update; run bandit-style exploration | Never; feedback is 4 rows |
| 11 | Online A/B (here: blind interleaving of Spotify picks and project picks) with a pre-registered metric | Planned, not run |
| 12 | Calibrate and constrain the list: novelty vs known-to-user filters, popularity caps, diversity, genre gates | Only "max 2 per artist" and a played-before filter |
| 13 | Human-in-the-loop curation: the owner marks 20-30 songs "this is the sound" with notes on why (section, vocal, build) | Never as a structured input |

## 5. The one plan (CONTINUE)

**Name: Spotify-first filter.** Treat Spotify as the candidate generator and the project as a filter and a cross-check, since Spotify is demonstrably better at retrieval for this owner. Three steps, each with a stop rule fixed now.

**Step 1 (about half a day, agent).** From existing stream data (no new fetching), isolate first listens reached through Spotify surfaces (Discover Weekly, Smart Shuffle or other auto-inserted or radio contexts, identified by the context URI types and Spotify-owned playlist ids) since 2024-03. Report: n, love rate and a skip-based "kept" rate for those, and for the owner's own playlists. This is Spotify's hit rate, the number to beat.
- Stop if n < 150 first listens from Spotify surfaces or fewer than 30 loved (not enough to learn or test anything).

**Step 2 (about half a day, agent).** On those source-matched first listens, test whether `avg21_dev` audio (retrained with all clips it lacks, so it is not handicapped) and the simple "guitar/anthemic" gate separate loved from dropped. Pre-declared: artist-cluster bootstrap, 80% interval, primary metric AUC within Spotify-surface songs only, no artist features, fraction-played as a second label.
- Stop (project ends) if the lower 80% bound of AUC is not above 0.55.

**Step 3 (about one day, agent plus the owner for an hour): the blind test in section 6.** Candidates: the current Discover Weekly embed page (readable), a Spotify-sourced radio-like pool (if the Spotify tools in this session now work: they are listed here and the workflow notes say the connector did not work, so check once before relying on either), and the project's best pool. Collect a weekly Discover Weekly snapshot starting now so the next iteration has labelled Spotify recommendations with outcomes. The project's offline tools then become a cheap filter.

**Probability and cost.** About 10% that the filter or pool beats Spotify's picks on the blind test (the bar below); about 25-30% that it measurably improves Spotify's own pool or yields extra loved songs per hour; about 50% that Step 2 itself says STOP (signal within Spotify-surface songs below 0.55). Cost: 2 agent-days plus 1-2 owner hours; weekly snapshots cost minutes. If Step 2 says stop, stopping then is the right outcome and costs one day, not another workflow.

## 6. Success test, fixed in advance

**Design.** Blind full-song listening, one sitting, Claude controls the owner's player so titles, artists and arms are hidden; the key is written and hashed before the test and revealed after the ratings are saved.
- **Arms (20 songs each, 60 total, shuffled):**
  - **A: Spotify's own picks**, drawn from the current Discover Weekly and any Smart Shuffle or radio inserts, in the order Spotify gives them (first 20 not previously played by the owner).
  - **B: project picks**: from a pool the project builds, ranked by the model after the gate in Step 2; top 20 by score, at most 1 per artist, no song the owner has played, none with global popularity above a fixed cap (set before the test), no Christmas/live/remix.
  - **C: control**: 20 songs drawn from B's pool at random (same popularity cap, same artist cap). B beating C shows the ranker adds something beyond the pool.
- **Rating:** after each full song, up to 90 seconds of play allowed, then "would add to library / would listen again / skip". A skip within 30 s counts as no. One decision per song, recorded before the next song.
- **Metric:** hit rate = share of songs with "add or listen again".
- **Pass rules (all fixed now):**
  - **Project passes** if B's hit rate is at least A's hit rate and at least 40% (8 of 20), and B beats C by at least 15 percentage points.
  - **Project is useful as a complement** if B's hit rate is at least 30% (6 of 20) and B beats C by at least 15 points, even if A wins.
  - **Project fails** if B is within 10 points of C (the ranker adds nothing) or B is below 25%.
  - **Stop the project** if both the full test fails and Step 2's lower bound is below 0.55.
- **Power, stated plainly:** with 20 per arm, a 15-point gap is about one standard error; only gaps of about 25-30 points are clear. This test can show a large win or a clear failure, not a small edge. If the result is inside that gray zone (B between 25% and 40% and within 15 points of A), run the same test once more with fresh songs before deciding; do not tune on the first result.
- **Do not use** first-listen AUC, backtest recall, or percentile scores to declare success. The owner's ratings are the only success measure; the four verdicts in `FEEDBACK-1.csv` count for nothing here.

## 7. Why continue at all, given the evidence

Because the failure modes are mostly of the setup, not of the idea: the metric, the pool, the novelty definition and the missing baseline. Those are cheap to fix and the single cheapest decisive experiment (Step 2) has never been run. But the honest prior is against a home-built recommender beating Spotify: if Step 2 returns a within-surface AUC near 0.5 to 0.55, stop.
