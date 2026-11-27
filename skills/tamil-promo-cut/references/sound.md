# Sound rules (measured)

1. **Hits live on the action, not on the cut.** hits.py over 17 promos: a cut lands within +-1 f of a big hit only
   6-11 % of the time (chance 7-9 %). Gunshots, punches, landings and bangs are in the shot. When a hit is near a cut
   the picture leads by 1-3 f (lag histogram, cut minus hit: -3:34, -2:25, -1:29, 0:28, +1:25, +2:9, +3:21).
2. **No silence before the title.** The Hollywood "0.5-1 s of silence before the drop" does not appear:
   Vikram 0 f, Coolie 0 f, Master 1 f, Leo 3 f, Jailer 3 f, Bloody Sweet 1 f of dip, located 2-26 f before the title.
   Make it a "suck" of 1-3 f, or nothing.
3. **The title is the loudest moment**: +3.6 to +12.5 dB over the 5 s before it (median +7.6).
4. **Trailer music is score with dialogue in the gaps**; pacing comes from lines and action. Songs are different:
   cut per bar with anticipation (song-promos.md).
5. **Mastering**: linear gain to -14 LUFS (YouTube) + limiter at -1 dBTP; never dynamic loudnorm on the master
   (it squashes the title hit - verified on the test build: title stopped being loudest until switched to linear).
   Measured peaks of the references: -0.5 to -3.5 dBFS (RMS per frame).
6. **Song promos use the real song** (licensed); start the excerpt on a bar line; fade out 0.6 s at the end.
7. build.py's synth score is a PLACEHOLDER that follows rules 1-3 so timing can be judged; replace it with the
   composer's score/stems for delivery.
