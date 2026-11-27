# Title cards and credit cards, frame by frame (f30)

Read from frame strips (`contact.py strip`, every source frame) of the official uploads. Source 24 fps ->
1 source frame = 1.25 f30, so "3 f" below can be 2 or 4 f30 in one place and 3 in another; the plan rounds.

## 1. Crew credit card (Leo / Coolie / Vikram)
- Hard cut from action -> card. Card: role line small (DIRECTOR OF PHOTOGRAPHY, EDITING, ACTION, MUSIC),
  name line bold, both tracked caps, centred.
- Leo: gold serif on a dark ember-grunge background with drifting embers; entry = 3 f glow/brightness ramp
  (detector split it as L3 + L27), then hold 27 f -> **30 f total**, hard cut out.
- Coolie: small orange tracked sans on pure black, 30-31 f; cast names 40-74 f, small pre-line ("REAL STAR", "WITH").
- Vikram: silver tracked caps on black or over a dark city plate, crew 30-31 f, cast 44-47 f, PRODUCED BY 63 f.
- Placement: separated by 1-2 action shots of 8-45 f. Order (Leo): DOP/Editing/Art -> stunts -> music ->
  co-producer -> producer -> [TITLE] -> written & directed.
- `cards.py` type `credit` (color gold|silver|orange|white, texture embers|none).

## 2. Hero-name card (Leo "THALAPATHY VIJAY")
- Preceded by the hero reveal shot held **85 f** (longest shot of act 1).
- Card **76 f**: small prefix line + giant gold metallic serif name, dark textured background; 4 f entry.
- `hero_name`.

## 3. SUPER STAR dot-matrix card (Coolie title teaser 74.46-80.45 s; Jailer showcase; Hukum)
| f30 from card start | what happens |
| --- | --- |
| 0 | hard cut from scene to a black field of faint red LED dots |
| 0-34 | dots ripple (brightness wave) |
| 41-60 | "SUPER" lights up letter by letter left -> right |
| 64-79 | "STAR" lights up left -> right |
| 90-98 | a giant gold initial ("R") slams in at ~4x and settles to 1x in 8 f |
| 118-127 | the initial becomes the full name (RAJNI), gold, between the two red words |
| ~147-150 | letters flip / scramble into the Tamil name (ரஜினி) |
| 177 | hard cut to the next scene |
- Jailer/Hukum variant: the initial is a giant yellow-red 3D "R" flying at camera for 3 f.
- `dotmatrix` (word1, word2, name, name_native). Use only where the star's brand carries it.

## 4. Title build (Vikram trailer 139.71 s -> 143.70 s)
| f30 | what happens |
| --- | --- |
| 0 | hard cut to black |
| 0-45 | the Tamil logo assembles from fragments/strokes (centre outwards), silver |
| 45-90 | the ornamental frame/emblem draws on around it |
| 90-120 | hold |
| 120 | hard cut to the button scene (342 f), then director card 45 f, billing 60 f, label |
- First Glance: emblem 162 f, then a 102 f button, then "HAPPY BIRTHDAY ULAGA NAYAGAN" wide-tracked 154 f.
- `title_build` (title, color silver|gold, script tamil|latin).

## 5. Title through a story object (Leo 143.0 s)
- Last act-3 shot ends on a spinning gold coin edge-on (7 f) -> small coin on black (20 f) -> coin rotates (45 f)
  -> LEO coin face 72 f. Total ~144 f. Song promo (Bloody Sweet) re-uses the same coin as its title.
- Build it from the real prop shot + `title_build`/`lang_flip`, or a 3D render.

## 6. Pan-India language flip (Coolie title teaser 155.2-165.7 s)
| f30 | what happens |
| --- | --- |
| 0-15 | a hand swipe (motion-blur wipe) carries the emblem in; it slides in from the right along a spark line |
| 15-130 | Tamil கூலி held |
| 130-136 | coin flip, edge-on mid-flip (2-4 f) |
| then | Telugu ~52 f -> flip -> Kannada ~60 f -> flip -> Hindi ~55 f |
| end | cut back into the scene with a side slide |
- `lang_flip` (titles[], hold 55; flip 6 f).

## 7. Flat brand-colour cards (Master trailer)
- Solid brand yellow, black bold condensed type: "AN ANIRUDH" 54 f, "MASTER" chrome title 91 f, "WRITTEN & DIRECTED BY"
  55 f; date card on flat blue "JANUARY 29" 137 f. `flat`.

## 8. Billing block (every trailer)
- Static: title logo, the full credit block (unreadably small by design), release line/date, banner logos.
  50-120 f, then the label logo (Sony Music / Sun TV) 90 f. `billing`.

## 9. Song-promo cards
- Hook-teaser song card: song name big + "FIRST SINGLE (FROM)" + date, 104-354 f (Hukum 354, Kaavaalaa 104,
  Naa Ready "Naa Ready / FIRST SINGLE FROM / 22ND JUNE" 177 f over the hero silhouette).
- Strobe name card (Naa Ready): heraldic "THALAPATHY VIJAY" card alternating with black, 2-3 f on / 2-3 f off,
  8 cycles (~40 f), on the musical hit, then held. `strobe: [3,3,8]` on any card.
- Beat-flip credits (Kaavaalaa promo): flat illustrated tribal-pattern cards, colourway red <-> teal flips every
  beat (13-14 f at 132 BPM), masks/drums/hands animate in; presents 3 beats, superstar 8, music 4, writer-director 6.
  `beatflip`.
- Calligraphy credits over a blurred sepia freeze of the dance (Monica promo), script name + serif role, blood
  splatter on the star's name. Monica lyric video: gold script credits placed on props (ship hull, teacup, wrench).

## 10. Lyric type (Hukum / Monica / Kaavaalaa lyric videos)
- Tanglish word(s) in giant condensed caps (Impact-like), film-palette colour (Jailer yellow + red paint on B&W,
  Coolie gold on teal), bleeding off the frame edge, sitting BEHIND the singer (person matte).
- Second layer: small tracked serif (Monica) or small caps (Hukum) for the word actually being sung.
- Entry 2-3 f (scale 1.15 -> 1, blur -> sharp) on the vocal onset; one line per composition.
- English punch words in boxes ("hit", "fit", "set aanavan") as accents (Hukum).
- `lyric` item in build.py (mask=true uses video-studio-core matte.py).
