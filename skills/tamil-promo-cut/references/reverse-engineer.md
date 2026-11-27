# Reverse-engineering a new reference (and adding it to this skill)

Use only material the user has rights to analyse; keep downloads in their own folder; never publish a recut.

1. Get it: `yt-dlp -f "bv*[height<=720][ext=mp4]+ba[ext=m4a]" --merge-output-format mp4 -o "%(id)s.%(ext)s" --write-info-json -- ID`
   into `refs/<set>/` (its own empty folder).
2. Scan: `python -I scripts/analyze.py refs/x.mp4 analysis/x` -> summary.json (fps, cuts, cuts/min, aspect, shot-length
   stats, black runs, flashes, audio silences, pacing curve), shots.json, audio_db_f30.npy, onsets_f30.json.
3. LOOK: `python -I scripts/contact.py shots refs/x.mp4 analysis/x/shots.json analysis/x/sheet 8 72` and read every
   sheet. The detector tags (`black`, `text_on_black?`) are hints; the sheet is the truth (it misses cuts between two
   very dark shots and splits shots on light pops).
4. Frame-level: `python -I scripts/contact.py strip refs/x.mp4 START END out.jpg 1 8` over every card and title
   (labels are exact frame indices and f30). Write the card timeline the way references/title-cards.md does.
5. Music: `python -I scripts/beatgrid.py refs/x.mp4 analysis/x` (BPM, beat confidence, on-beat vs chance, shot length
   in beats) and `python -I scripts/anticipation.py refs/x.mp4 analysis/x/shots.json` (cut vs accent timing).
   Trust BPM only when beat_confidence > ~2.5.
6. Hits: `python -I scripts/hits.py analysis` (hits vs cuts for every folder in analysis/).
7. Table: `python -I scripts/aggregate.py analysis refs/raw out.md`.
8. Add the numbers to references/measurements.md and, if a new device appears, to title-cards.md /
   trailer-grammar.md / song-promos.md, with the video and the frame where it happens.

Pitfalls met while building this skill (all fixed in the scripts):
- librosa tempo bins are coarse at hop 512 (117 / 123 / 129 BPM): use hop 128.
- ffmpeg 9 removed `-vsync`: use `-fps_mode passthrough`.
- OpenCV CAP_PROP_POS_MSEC labels can be off by one frame: label strips from the frame index.
- Concat of MP4 parts: pin `-video_track_timescale 15360` or the container drifts off 30/1.
- PIL cannot shape Tamil without raqm: render Tamil in Chromium.
- Build clip catalogues with `analyze.py --catalogue` (sensitive): a merged source cut becomes an unplanned cut in the edit.
