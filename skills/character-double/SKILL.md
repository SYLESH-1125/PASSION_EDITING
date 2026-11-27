---
name: character-double
description: "Photos of a consenting person -> measured character sheet -> Blender digital double (MPFB human fitted to the sheet: face ratios, skin colour, true height, dressed, Mixamo rig, 51 ARKit face shapes) -> moving shots driven by a real captured performance (phone video -> body pose + face blendshapes) -> 30 fps MP4 clips for the tamil-promo-cut editor. Also a photoreal route (LivePortrait on Intel Arc) for portrait animation. Use when the user uploads photos of a person/actor and says: character sheet, turnaround, model sheet, digital double, make them move, animate this person, put them in the video/trailer, Blender character from photos, face capture, motion capture from video."
license: MIT
---

# Character Double

Photos in -> a character sheet you can trust -> a Blender double -> real human motion -> clips for the edit.

## Consent first (hard rule)
- Only people who agreed to be turned into an animated character (the user, their cast/crew, signed releases).
  `charsheet.py` refuses to run without `--consent "<who agreed, for what>"`; the sheet prints it.
- Never: public figures or anyone without consent, words/acts a real person did not agree to, anything meant to pass
  as real footage of them. Label generated shots as generated when published.

## Two routes (tell the user which gives what)
| route | looks like | where |
| --- | --- | --- |
| Blender double (this skill, verified) | high-end CG character with the person's proportions, skin tone, face ratios; any camera, any move | local: Blender 5.3 + MPFB |
| Photoreal portrait animation | the actual photo moving: expressions, head turns, talking (head and shoulders) | local: LivePortrait on the Intel Arc GPU, `S:\PROJECTS\editor\engines\lp_xpu.py` (InsightFace replaced by MediaPipe so it is usable commercially). Its first run was blocked by the permission check: the user runs it or allows it |
| Photoreal AI video (route 3) | the real person, photoreal, moving exactly as our Blender shot (camera, blocking, timing) | Blender shot -> `scripts/clay_pass.py` white-model control video -> Seedance / Kling / Higgsfield online, or Wan VACE / LTX open weights on Colab. Full steps, skills to use and the Vizhi prompt: `references/ai-video-route.md` |

## This machine
- Python with mediapipe + playwright: `~/.claude/skills/video-studio-core/.venv/Scripts/python.exe` (= PY)
- Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (= BL). Run it WITHOUT `--factory-startup`
  (that disables MPFB).
- MPFB (extension) + CC0 MakeHuman packs (system assets, faceunits01, visemes01) are installed - but inside the Claude
  app's sandbox (`%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Blender Foundation\...`). A copy is
  in `S:\PROJECTS\editor\engines\blender_extensions`; the user copies it to their real `%APPDATA%\Blender Foundation\Blender\5.3\extensions`
  so Blender started from the Start menu has MPFB too. Zips: `S:\PROJECTS\editor\engines\assetpacks`
  (re-install with `BL -b -P scripts/blender_install_packs.py -- pack.zip ...`).
- Models: `~/.cache/video-studio/` face_landmarker.task, pose_landmarker_heavy.task, selfie_multiclass_256x256.tflite.
- NPU (Intel AI Boost) is visible to OpenVINO (`engines/venv_xpu`); Arc GPU visible to torch XPU.

## Workflow (all steps verified on 2026-11-27 unless marked)
1. **Photos**: ask for the set in `references/photo-guide.md` (front neutral is required for mouth shape;
   3/4 L+R, profiles, back, full body A-pose front+side, expressions, height in cm). `characters/<name>/photos/`.
2. **Sheet**: `PY scripts/charsheet.py characters/<name>/photos characters/<name>/sheet --name "<Name>" --consent "<...>" [--height-cm N]`
   -> sheet.png, character.json (face_ratios, face_ratios_neutral, palette, body, missing_views), crops/. LOOK at it;
   ask for missing views; show flagged photos.
3. **Build double**: `BL -b -P scripts/blender_double.py -- build character.json base.blend --gender 0..1 --age YEARS --height-cm N [--race asian=.7,african=.2,caucasian=.1] [--hair short02|bob01|long01|ponytail01|afro01|braid01|none] [--clothes male_casualsuit01,shoes01] [--muscle 0..1] [--weight 0..1]`
   MPFB human, skin auto-matched to the measured face-skin colour (reports the colour distance), eyes/brows/lashes/
   teeth/tongue/hair, clothes (always dressed by default), Mixamo-compatible rig, 51 ARKit face units + visemes,
   rig scaled to the exact height (measured before clothes).
4. **Fit face**: `BL -b base.blend -P scripts/blender_double.py -- fit references/mpfb_face_calib.json character.json double.blend`
   solves 8 MPFB face controls to the sheet ratios (test: 7 ratios within 0.8 %, brow-to-chin 2.5 %). Mouth width and
   lip height are taken ONLY from neutral photos (skipped and reported otherwise - a smile would be baked in).
   Calibration (`probe` + `calibrate.py`) is only needed if MPFB's base mesh topology changes.
5. **QC**: `BL -b double.blend -P scripts/blender_double.py -- qc OUTDIR` -> face + body front/side/3-4; put next to the
   sheet and show the user.
6. **Performance**: performer films the move on a phone (30/60 fps, whole body in frame for body, face lit for face).
   `PY scripts/capture.py take.mp4 take.json [--start S --end S]` (One-Euro smoothed, gaps <= 6 f filled, reported).
7. **Apply**: `BL -b double.blend -P scripts/blender_capture.py -- take.json --save shot.blend [--bake 1] [--no-retarget 1 for face-only]`
   body: Mixamo bones aim at the captured joints (limbs at joints, spine/neck/head by direction so proportions don't
   matter), hips follow the performer's movement scaled by leg-length ratio; face: every ARKit key keyed per frame
   (test: 51/51 driven, smile/jaw/blink visible).
8. **Render**: `BL -b shot.blend -P scripts/blender_render.py -- clip.mp4 [--res 1920x1080] [--scope 2.39] [--cam 3q|front|close|<camera>] [--samples 32]`
   (~1 s/frame at 960x540 on the Arc). Add the clip to the tamil-promo-cut catalogue with honest tags.

## Known limits (say them; don't hide them)
- Monocular capture: depth is estimated; no finger capture; no bone twist from Damped Track; feet are not
  contact-locked (clean with blender-animation if the shot shows feet planting).
- The face likeness comes from proportions + skin tone, not the person's actual skin texture; photo-projected face
  texture is not built yet.
- Hair is chosen from the CC0 library (10 styles), not reconstructed.

## Files
scripts: charsheet.py · capture.py · calibrate.py · blender_install_packs.py · blender_refs.py · blender_double.py ·
blender_capture.py · blender_render.py · clay_pass.py · sunflower_asset.py · scene_sunflower_reach.py · vizhi_dress.py · vizhi_look.py(+.json) · render_frames.py · render_one.py · references: ai-video-route.md · vizhi_sunflower_reach.md · photo-guide.md · sheet-spec.md · mpfb_face_calib.json
