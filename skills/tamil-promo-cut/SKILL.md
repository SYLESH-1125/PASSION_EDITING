---
name: tamil-promo-cut
description: "Tamil cinema promo editor, reverse-engineered frame by frame from 42 official Tamil promo uploads (Vikram, Leo, Jailer, Coolie, Master, Kanguva, Beast, Don, Varisu...): trailers, teasers, title teasers / announcement glimpses, first glance, song promos (hook teaser, sketch promo, video-song promo), lyric videos and video songs. Builds frame-exact 30 fps edits with the real Tamil grammar: credit cards on black between action, hero-name card after the hero reveal, stutter / flash / black-out beats, title emblem build at 84-92 % of runtime, pan-India language flip, SUPER STAR dot-matrix card, beat-flip credits, strobe name card, lyric type behind the singer, anticipation cuts 2 f before the beat, and a frame QC that proves every cut landed. Use when the user says: Tamil trailer, Kollywood trailer, mass trailer, title teaser, first look / first glance / glimpse, title card like Vikram / Leo / Coolie / Jailer, song promo, first single promo, lyric video, video song edit, Anirudh style promo, Lokesh style / Nelson style cut, or wants a Tamil promo reverse-engineered."
license: MIT
---

# Tamil Promo Cut

Every number in this skill was **measured**, not guessed: 42 official uploads were downloaded, every frame was
scanned (cuts, flashes, black frames, letterbox, audio level, onsets, beat grid), every shot was looked at on
contact sheets and the title cards were inspected frame by frame. Sources and raw tables: `references/measurements.md`.
All sources are 24 fps; all timings below are converted to a **30 fps timeline** (f30 = round(seconds x 30);
1 source frame = 1.25 f30).

## Pick the format first

| format | length | grammar in one line | template |
| --- | --- | --- | --- |
| trailer | 135-182 s | 3 acts, cast/crew cards on black between action, accelerating act 3, title emblem at 84-92 %, button + director card + billing | `trailer` |
| teaser | 60-90 s | trailer grammar, fewer cards, title earlier | `trailer` (60-90 s) |
| title teaser / announcement | 50-200 s | ONE staged scene, long takes 84-460 f, credits placed in-world, star card, emblem at ~80 %, billing | `title_teaser` |
| first glance / glimpse | 25-140 s | fragments 20-60 f separated by 6-26 f black beats, 2 f lightning flashes, emblem ~160 f, button, wish/date card | `glimpse` |
| song promo - hook teaser | 20-50 s | presents -> star card -> 3-10 s of the hook cut per bar -> emblem -> song + date card (150-350 f) | `song_hook` |
| song promo - sketch | 60-380 s | comedy sketch (dialogue coverage, no music) -> hook drops -> credits flip colour every beat -> song + date | `song_sketch_outro` |
| video-song promo | 20-35 s | one choreography section (~250 f) with a persistent title bug, end slate, looped 2-3x | `video_song_promo` |
| lyric video | full song | one lyric line = one composition (~1 bar), giant word behind singer + small sung word | `lyric_video` |
| video song | full song | Nelson style: coverage, median shot ~1 bar; Lokesh style: oners 27-55 s | edit by hand with the rules in `references/song-promos.md` |

## Workflow (do all of it, in order)

1. **Ask** (only what you cannot see): title in Tamil script + Latin spelling, hero name + prefix ("THALAPATHY",
   "MAKKAL SELVAN", "SUPER STAR"...), presents line, cast and crew list, director, release line/date, which
   languages for the title flip, what must NOT be revealed, target length, licensed music (song formats).
2. **Catalogue the footage**: `python -I scripts/analyze.py CLIP.mp4 work/CLIP --catalogue` per clip (sensitive mode: a merged source cut would become an unplanned cut) (or one long file), then
   `python -I scripts/contact.py shots ...` and LOOK at the sheets. Write `catalogue.json`
   (`[{"src","in","out","tag"}]`). Tag honestly: `hero` (hero reveal), `impact` (punch/kick contact: stutter and
   strobe land here), `fire` (explosion/muzzle: flash frames), `gun`, `wide`, `face`, `button` (the last line /
   gag), `singer`, `sketch`. Never put a shot that already contains text into the catalogue.
3. **Plan**: `python -I scripts/plan.py <template> catalogue.json meta.json SECONDS plan.json`, then read the
   plan and adjust by hand where the story needs it (the template is the measured skeleton, not the story).
4. **Build**: `CARDS_PY=<python with playwright> python -I scripts/build.py plan.json out.mp4`
   (on this machine CARDS_PY = `~/.claude/skills/video-studio-core/.venv/Scripts/python.exe`).
5. **QC (mandatory)**: `python -I scripts/qc.py out.mp4`. It must exit 0: every visible planned cut on its exact
   frame, no unplanned cut, frame count exact at 30/1, title the loudest moment, -14 LUFS.
   Then LOOK: `contact.py shots` on the output and a `contact.py strip` over the title card. Do not report done
   before both.
6. Deliver: master + the QC JSON; tell the user what is placeholder (synth score, placeholder names).

## The rules that make it read as Tamil (measured)

**Pacing (trailers)** - median shot 25-38 f, p10 3-14 f, p90 55-72 f, 39-54 cuts/min. Act 1 shots 36-56 f with
occasional 8 f black beats; act 2 26-40 f; act 3 accelerates 30 -> 8 f. Shot length is driven by action and
dialogue, NOT by the beat: only 16-34 % of trailer cuts sit on an onset (chance 17-24 %).

**Cards (trailers)** - hard cut in, hard cut out, never a fade.
- crew card: role (small) + name, tracked caps, **30 f** (3 f glow-in + 27 f hold), between 1-2 action shots.
- cast card: **40-50 f**; "PRESENTS" card 57-72 f; producer 31-63 f; director card 45-60 f, AFTER the title.
- hero-name card: **76 f**, straight after a hero-reveal shot held **85 f** (Leo). Gold serif, 4 f scale/flash entry.
- colour = the film's palette: Leo gold-on-ember-grunge, Coolie orange tracked caps, Vikram silver,
  Master flat brand-yellow cards, Jailer white bold sans on pure black.

**Title (all formats)** - starts at **84-92 %** of runtime in trailers (Master 83.7, Vikram 88.4, Leo 88.6, Jailer 90.9,
Coolie 91.5). Total title hold 90-160 f. Build: logo assembles 45 f -> ornament/emblem draws on 45 f -> hold 20-30 f
(Vikram). Best titles arrive THROUGH a story object (Leo: a spinning coin becomes the LEO coin; Coolie: a hand swipe
wipes to the badge). Pan-India: the emblem coin-flips Tamil -> Telugu -> Kannada -> Hindi, ~55 f each, 4-8 f edge-on
flip (Coolie). After the title: button scene 90-340 f (often the funniest/most chilling line), director card,
one more hero shot (long cuts), billing block 50-120 f, label logo.

**Devices (use each once or twice, never as a pattern)**
- stutter: the same 2-4 f repeated 3x on an impact (Leo #7-10).
- black-out beats: 5-7 f black between gunshot shots (Leo); 6-26 f black between glimpse fragments (Vikram first glance).
- flash frames: 2-3 f overexposed between shots (Leo); 1-2 f in-shot light pops (Vikram).
- strobe: the same moment alternating a cool blown grade and the normal grade every 3-6 f (Jailer).
- negative flash 4 f before the director card (Coolie).
- selective colour: B&W with only gold kept (Coolie title teaser).
- in-world credits: crew names built into the set as 3D lettering (Coolie), in the landscape in a classical serif (Kanguva).
- SUPER STAR dot-matrix: LED grid ripples 34 f, words light left to right ~35 f, gold initial slams 4x -> 1x in 8 f,
  grows into the name, flips to Tamil; 177 f total (Coolie/Jailer). Reserve for a star whose brand uses it.

**Sound** (`references/sound.md`)
- Big hits sit INSIDE shots on the action (gunshot, punch, landing), not on cuts; near a cut the picture leads by 1-3 f.
- There is **no 0.5-1 s silence before the title** (that is the Hollywood rule). Measured: at most a 1-3 f
  "suck" dip 2-26 f before the title (often none), then the title lands +3.6 to +12.5 dB (median +7.6) over the section before and is the loudest
  moment of the piece. Never use dynamic loudnorm on the master (it flattens this) - linear gain + limiter.

**Songs** (`references/song-promos.md`)
- Song cuts are NOT on every beat. Accent-locked cuts land **1-3 f BEFORE** the accent (anticipation):
  Monica promo 40 %, Vaathi Coming 33 %, Naa Ready video 28 % vs 10-15 % chance. Templates cut 2 f early.
- Shot length ~ 1 bar: video songs median 3.7-4.5 beats (Kaavaalaa, Monica, Jalabulajangu), lyric videos 3.5-3.7.
- Lyric video: Tanglish (romanised Tamil) words, giant condensed caps BEHIND the singer (person matte),
  small tracked serif sung word in front, one line per composition, palette = film palette.
- Sketch promo: credits flip colourway every single beat (13-14 f at 132 BPM, Kaavaalaa).
- Name strobe: card 2-3 f on / 2-3 f black, 8 cycles, on the musical hit (Naa Ready).

## Hard rules

- 30 fps timeline, 24 fps sources conformed with `fps=30`; never retime the speed by accident.
- 2.35/2.39 letterbox for trailers, teasers, glimpses, title teasers and video songs; lyric videos and most song
  promos are full 16:9.
- Tamil text is rendered in Chromium (HarfBuzz). PIL without raqm breaks Tamil vowel signs - never use it for Tamil.
- Every card cuts in and out hard. No dissolves except fade-from-black at the very start.
- Out-of-context lines are normal in trailers but must not misrepresent the film or a real person.
- Real film footage, logos and songs are copyrighted: the user must own or license what goes in. Reference
  videos are for analysis only; never publish a cut of them.

## Files

- `scripts/analyze.py` frame scan · `contact.py` shot sheets / frame strips · `beatgrid.py` beat grid vs cuts ·
  `anticipation.py` cut-vs-accent timing · `hits.py` hit-vs-cut · `aggregate.py` tables
- `scripts/cards.py` card renderer (credit, hero_name, dotmatrix, title_build, lang_flip, flat, billing, beatflip, lyric, + strobe)
- `scripts/plan.py` templates · `scripts/build.py` frame-exact builder · `scripts/qc.py` frame QC
- `references/measurements.md` all numbers per video · `references/title-cards.md` every card frame by frame ·
  `references/trailer-grammar.md` · `references/song-promos.md` · `references/sound.md` ·
  `references/reverse-engineer.md` how to analyse a new reference and add it

## Characters
Shots of a consenting person built from their photos come from the **character-double** skill (sheet -> Blender double -> captured performance -> renders). Add those renders to the catalogue with honest tags (`hero`, `impact`, ...).
