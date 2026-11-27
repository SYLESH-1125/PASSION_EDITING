# Reference: "Vizhi Veekura" (Sai Abhyankkar ft. Sai Smriti, Think Music India) - sunflower hand-reach

Analysed 2026-11-27 from the official music video (_e45NEdNMXE, 24 fps, 1620x1080 = 3:2) and the UE5
"Vizhi Veekura Animation Breakdown" reel (Praveen Kumar, 9:16, 75.8 s). Analysis only - the song and footage are
copyrighted; a recreation uses the user's own characters and licensed audio.

## Whole video
44 cuts in 293 s (9/min), median shot 85 f30; long steadicam takes with HIDDEN transitions (camera passes a wall
edge / doorway), handwritten credits appear on a teal wall as the camera pans (30-73 s), cinema dance party,
black-and-white corridor dance, sunflower field intercut with the dance from 168 s. Cuts are not beat-driven
(on-beat 0.16 vs 0.19 chance at 112 BPM).

## Sunflower shots (original timing, camera measured with scripts/camera_motion.py)
| # | in-out (s) | len f24 | framing | camera |
| --- | --- | --- | --- | --- |
| 15 | 168.29-176.38 | 194 | two-shot facing each other, field path | slow pull-out + slight crane down (-87 % scale over the shot) |
| 16 | 176.38-184.71 | 200 | OTS past him onto her, ends on hands touching | push-in + pan left (13.7 deg), arcs round them |
| 30 | 219.96-225.42 | 131 | high wide, they run through the field | push-in + track right, accelerating (0.24 -> 1.85 px/f) |
| 33 | 227.96-232.13 | 100 | they walk down the path holding hands | push-in through foreground flowers (fg parallax 16x) |
| 35 | 235.63-251.29 | 376 | THE REACH: side-on medium-wide, arms outstretched | locked off (bg 0 px/f), foreground flower heads sway |
| 36-38 | 251.29-258.13 | 28/28/108 | lying in the flowers, close-ups, then top-down | handheld hold / static / slow push-in |
| 43 | 266.25-275.71 | 227 | lone sunflower, couple sitting; title appears | push-in + crane up (tilt 8.9 deg), title "Vizhi Veekura" handwritten |

## Shot 35 (the one the Blender/UE recreations copy)
- 376 frames @24 (15.67 s). Woman left (x ~22 %), man right (x ~62 %), 1.3 m apart at the meet, ~9 m from camera,
  85 mm equivalent, camera at flower-head height (1.35 m), horizon 38 % from top, treeline band.
- Hands meet at +8.3 s = frame 199 (53 %), then hold and sway.
- Below the waist hidden by flowers (heads at 0.9-1.2 m); 2-3 big out-of-focus heads in the bottom third.
- Look: overcast teal-grey sky, golden flowers, low contrast, light grain.
- UE5 recreation: same locked camera, rain, pairs of characters swapped by hard cuts every 1.5-6 s, hands meet at
  the end (~13.5 s of 13.8 s). The Blender animatic (PrototypesOfPrakash) used a locked camera, grey mannequins.

## Template (verified 2026-11-27, look v12)
`BL -b -P scripts/scene_sunflower_reach.py -- A.blend B.blend out.blend [--meet-frame 199 --frames 376 --hdri-rot 120 --samples 64]`
Needs CC0 HDRIs (Poly Haven) in engines/hdri: kloofendal_overcast_puresky_4k (lights the scene) and
kloofendal_48d_partly_cloudy_puresky_4k (sky the camera sees, tinted mint).
Layers, front to back:
1. foreground band (scripts/vizhi_dress.py): tall flowers 2.8-5.0 m from the lens, heads ~0.25 m below lens height, f/1.4 -> big soft gold shapes in the lower half
2. near field: procedural sunflowers (scripts/sunflower_asset.py, 4 variants) GN Poisson scatter, heads turned +-1.35 rad, noise wind
3. couple at 9 m, side-on, IK hands meet at z 1.46 on the meet frame; look-at, breathing, blinks, smile after the meet
4. far field carpet plane (matte), treeline of 600 clump trees at 225-261 m
5. sky: camera-ray split world
Look (scripts/vizhi_look.py + vizhi_look.json, applied on a built scene so tests take ~70 s, not a 6 min rebuild):
mist-pass aerial haze (strength 0.14, mint-grey), AgX Punchy, lift/gamma/gain warm gain, saturation 1.08, bloom 0.10,
lens distortion -0.008 + dispersion 0.004, vignette 0.2. Technique adapted from the blender-forest skill's look.py.
Test a change: `BL -b shot.blend -P scripts/vizhi_dress.py -P scripts/vizhi_look.py -P render_one.py -- out.png 199 50`
Final: `BL -b shot.blend -P scripts/render_frames.py -- OUTDIR --pct 100 --samples 64` (resumable, skips done frames), then ffmpeg 24 fps.
Remaining gap vs the original: the doubles themselves (placeholder test doubles look CG) - final likeness comes from the real
people's photos; sky slightly bluer than the reference.
