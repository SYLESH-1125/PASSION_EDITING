# Song promos, lyric videos, video songs (measured on 25 official uploads)

## The beat question, answered with data
- Song cuts are NOT on every beat. On-beat (+-1.5 f) ratios sit near chance for most pieces.
- What IS above chance (anticipation.py, 5.8 ms resolution, real vs 200 random shuffles):
  - **Anticipation cut, accent 1-3 f AFTER the cut** (the new shot is on screen when the hit lands):
    Monica promo 0.40/0.10, Vaathi Coming promo 0.33/0.10, Naa Ready video 0.28/0.15, Monica lyric 0.24/0.15,
    Ranjithame promo 0.22/0.14, Jalabulajangu promo 0.21/0.13, Jalabulajangu lyric 0.20/0.13.
  - **Dead-on** (+-1 f): Chikitu Vibe 0.40/0.16, Rowdy Baby 0.21/0.10, Naa Ready promo 0.20/0.09, Monica lyric 0.20/0.13.
  - **Reaction cut, accent 1-3 f BEFORE the cut**: Kaavaalaa video 0.21/0.15, Kaavaalaa promo 0.18/0.12 (Nelson).
- Phase lock (Rayleigh R of cut phase inside the beat): Vaathi Coming 0.57, Chikitu 0.43, Jalabulajangu video promo
  0.41 -> those pieces really are beat-locked; Kaavaalaa video 0.18, Arabic Kuthu promo 0.01 -> not.
- Rule used by the templates: cut on the bar (or every 2 beats), 2 f BEFORE the downbeat. Hand-place the rest on
  dance accents and lyric onsets. Lock every cut to the grid only for loop-style video-song promos.

## Shot length = about one bar
| piece | BPM | median shot (beats) |
| --- | --- | --- |
| Kaavaalaa video song | 132.5 | 3.77 |
| Monica video song | 139.7 | 3.69 |
| Jalabulajangu video | 149.8 | 4.01 |
| Naa Ready video | 88.3 | 4.48 (oners dominate) |
| Badass video | 93.1 | 1.94 (half bar, aggressive) |
| Hukum lyric | 102.3 | 3.48 |
| Monica lyric | 139.7 | 3.69 |
| Kaavaalaa lyric | 132.5 | 2.12 |

## Song promo archetypes
### A. Hook teaser (Hukum 47 s, Naa Ready 33 s, Monica 21 s, Bloody Sweet 169 s)
- "PRESENTS" card (Hukum 518 f over a long music intro, Monica calligraphy over a sepia freeze).
- Star card: dot-matrix SUPER STAR (Hukum), strobe name card 3 on / 3 off x8 (Naa Ready), gold serif (Monica).
- Kinetic lyric words through camera (Naa Ready "READY DHA", giant letters zooming past).
- 3-10 s of the hook: shots 27-76 f, often one long hero walk (Hukum sun-flare walk: jump-cuts of 4 f, 12 f, then a 64 f hold).
- Emblem / title, then the song card with date held 150-354 f, billing, label.
- Bloody Sweet variant: parallel process montage (chocolate-making intercut with sword forging, matched on motion:
  pour <-> molten metal), crew credits small gold lower-third over picture, slow 100-250 f build then 8-23 f cuts on
  each hammer strike, coin title.
- Template: `song_hook`.

### B. Sketch promo (Kaavaalaa 142 s, Arabic Kuthu 380 s)
- 1.5-6 min comedy sketch with the composer/director/actors, plain dialogue coverage (shot / reverse 35-170 f),
  no score. The joke ends -> the hook drops.
- Credits as flat illustrated cards whose colourway flips every beat (13-14 f at 132 BPM), presents 3 beats,
  star 8, music 4, writer-director 6; then song + "FIRST SINGLE FROM <date>" 104 f; film billing.
- Template: `song_sketch_outro` (the sketch itself is the user's footage, cut by hand as dialogue).

### C. Video-song promo (Vaathi Coming 33 s, Rowdy Baby 22 s, Jalabulajangu 43-66 s, Ranjithame 31 s, Chikitu 56-70 s)
- One choreography section (Vaathi Coming: 250 f) with a persistent bottom-centre title bug, 50 f end slate,
  repeated identically 3x (loops for Reels / WhatsApp Status).
- Shots 25-48 f (Vaathi), phase-locked to the beat.
- Template: `video_song_promo`.

## Lyric video (Hukum, Monica, Kaavaalaa, Arabic Kuthu, Jalabulajangu, Naa Ready, Badass, Vaathi Coming)
- Mostly full 16:9 (6 of 8), 18-51 cuts/min, median 30-64 f, one lyric line per composition (~1 bar).
- Words in Tanglish (romanised Tamil); giant condensed caps behind the singer + small sung word in front.
- Palette = the film's: Jailer B&W + yellow + red paint/halftone + splatter; Coolie gold/teal; Leo warm.
- Credits (singer, lyricist, choreographer) placed in-world: painted on walls (Hukum), script on props (Monica).
- Interludes: flat-colour silhouette of the dancer with scribble lines (Monica), giant star-word fields (Hukum).
- Naa Ready lyric: median 34 f but p10 2 f - strobing word flashes on the hook.
- Template: `lyric_video` with meta.lyrics = [{t, big, small}] timed to the vocal onsets (cut lands 2 f before).

## Video song (edit by hand with these rules)
- Nelson style (Kaavaalaa): coverage of the choreography, median 53 f (~1 bar at 132 BPM), wides held for whole
  phrases 100-400 f, comic character inserts (reaction faces) at phrase ends, a 3 f glow flash on the gag beat
  (heart mirror), cuts often 1-3 f AFTER the hit.
- Lokesh style (Naa Ready): steadicam oners through the crowd of 27-55 s (811-1638 f), broken only by short
  hero inserts (cigarette, face) of 27-56 f.
- Scope 2.35-2.39 for video songs (4 of 5).
