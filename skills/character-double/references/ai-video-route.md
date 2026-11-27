# Route 3 - photoreal AI video of the real person, driven by our Blender shot

This is how the online services get "the actual person moving like cinema": a **white-model (clay) control video**
fixes camera, lens, blocking and timing; the **character sheet / reference photos** fix identity; the video model
paints the photoreal frames. Combined from the installed skills (see table). Consent rule of SKILL.md applies
twice here: the person's photos go to a third-party service only with their OK, and outputs are labelled generated.

## Pipeline
| step | what | tool / skill |
| --- | --- | --- |
| 1 | measured sheet from photos (face ratios, palette, height) | `scripts/charsheet.py --consent ...` |
| 2 | AI identity pack: turnaround (front, 3/4, side, back), expressions, hero portrait, wardrobe close-ups - generated FROM the real photos, checked against the measured sheet | `ai-higgsfield` (references/character-sheet.md; strict-consistency line verbatim), `gy-geying-character-skill`, `kv-kirby-volumetric-character-consistency` (360 turntable conditioning), `kl-kling-character-image-workflow` (Kling Elements) |
| 3 | build the shot in Blender with the doubles (blocking, IK reach, camera) | `scripts/scene_sunflower_reach.py` etc. |
| 4 | clay control video + measured facts | `BL -b shot.blend -P scripts/clay_pass.py -- shot_clay.mp4 --pct 50 --samples 16` -> `shot_clay.mp4` + `shot_clay.json` |
| 5 | prompt: every number from shot_clay.json; every reference says what it passes on and what it must NOT | `ac-seedance-skill` rules, `tk-seedance-skill` 6 layers (Subject, Action, Environment, Camera, Style, Constraints), `kl-kling-cross-shot-consistency-prompt`, `kl-kling-prompt-quality-gate` |
| 6a | generate online (paid; confirm credits with the user each time, user connects their own account / key) | Higgsfield MCP (`rnh-higgsfield`, `ai-higgsfield`, `px-01-cinematic`, `px-10-music-video`), Seedance 2.0 reference-to-video via fal (`rns-seedance-skill`, `cc-character-consistency-skill`), Kling (`kl-*`), Jimeng / Volcengine (`op-seedance-white-model-video`) |
| 6b | or generate with open weights (no per-clip cost; needs a big GPU - use Colab) | `om-control-to-video` (Wan VACE / LTX depth+pose from the clay video), `om-ltx25-image-to-video`, `om-google-colab-runner`, `om-comfyui-connect` |
| 7 | QC + finish | `om-still-qa` (identity vs sheet), `om-continuity-check`, `om-video-upscale`, `om-frame-interpolation` (24->30 for the edit), our grade, then `tamil-promo-cut` |

## Known model limits (from the skills' own tests - say them)
- Two people interacting is the weak spot: they merge or swap identity. Keep both in frame with clear separation
  (the Vizhi shot has 1.3 m between them, side-on: good). Generate one shot at a time, 5-10 s each.
- Hands meeting / touching is unreliable - the clay video + "hands meet at <meet_time_s> s" helps; pick the best of
  several takes, or use the Blender beauty render for the touch frames.
- Kling durations round UP to N.0 / N.3 s (`kl-kling-duration-rounding`) - cut shots to those lengths.

## Vizhi shot 35 prompt template (fill <> from shot_clay.json and the two identity packs)
```
[References] @video1 = white-model control: inherit ONLY camera position, 85 mm lens, locked-off framing, both
people's positions, paths and timing, the hand reach; do NOT inherit its grey clay look, lighting or materials.
@image1 = <PERSON A> identity sheet: inherit face, hair, skin tone, body proportions, outfit; do NOT inherit its
background or pose. @image2 = <PERSON B> identity sheet: same rules.
[Subject] <A: age, build, hair, outfit> on the left and <B: ...> on the right, side-on to camera, 1.3 m apart.
[Action] they walk slowly toward each other through waist-high sunflowers, smiling, each reaches out one arm; their
hands meet at <meet_time_s> s and hold; gentle breathing, natural blinks, hair moving in a light breeze.
[Environment] endless sunflower field under a soft pale-mint overcast sky, dark green treeline on the horizon,
light breeze moving the flower heads.
[Camera] locked-off, <lens_mm> mm at <camera_height_m> m height (flower-head level), shallow depth of field
f/1.4-2: soft gold out-of-focus sunflowers in the lower foreground, focus on the couple.
[Style] Tamil film song, 35 mm film look, soft overcast light, gentle teal-green sky, rich golden flowers, fine grain.
[Constraints] two distinct people who never merge or swap faces; five fingers per hand; no text; no clay/plastic
look; no camera shake; <duration_s> s, 24 fps, 3:2 / 16:9.
```
