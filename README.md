# PASSION_EDITING

Tamil cinema promo editing + character doubles, built and verified on a Lenovo laptop (Core Ultra 7 258V,
Intel Arc 140V, NPU), Windows 11.

## What is here

| folder | what |
| --- | --- |
| `skills/tamil-promo-cut/` | Claude Code skill: Tamil trailer / teaser / title teaser / glimpse / song promo / lyric video editor, reverse-engineered frame by frame from 42 official uploads. Frame-exact 30 fps builder + QC. |
| `skills/character-double/` | Claude Code skill: photos of a consenting person -> measured character sheet -> Blender (MPFB) digital double -> captured performance -> MP4 clips. Includes the Vizhi Veekura sunflower hand-reach template. |
| `promo/tools/` | working copies: analyze, contact sheets, beat grid, accent timing, camera motion, cards (Tamil-safe Chromium render), plan, build, qc |
| `character/tools/` | working copies: charsheet, capture, calibrate, Blender scripts (double, refs, capture, render, install packs, sunflower scene) |
| `engines/lp_xpu.py` | LivePortrait on Intel Arc (XPU) with MediaPipe instead of InsightFace (commercial-safe chain) |
| `analysis/` | measurements only (JSON / tables) of every analysed reference; `REFERENCES.md` lists the videos |

Install the skills: copy `skills/*` to `~/.claude/skills/`.

### Third-party Blender skills used alongside (not vendored here: clone them yourself)
Installed into `~/.claude/skills/` with a name prefix so they don't clash with existing skills:
| prefix | repo |
| --- | --- |
| (as is) | https://github.com/mromidev/claude-blender-skills (blender-film, blender-forest, blender-car-film) |
| `ax-` | https://github.com/arjun988/blender-skills |
| `jo-` | https://github.com/jithinolickal/blender |
| `af-` | https://github.com/AndreiFlau/blender-mcp-skill |
| `kb-` | https://github.com/kevinbadi/blender-skills |
| `cr-` | https://github.com/calebrisc/blender-modeler |
| `sr-` | https://github.com/SamuelAsherRivello/ai-skills-blender |

Character-sheet and AI-video skills (route 3 of character-double: Blender clay control video -> photoreal AI video):
| prefix | repo |
| --- | --- |
| `ai-` | https://github.com/AIcentury/claude-higgsfield-skill (packaged `Higgsfield.skill`: character sheets, storyboards, Seedance/Kling prompts) |
| `rnh-` | https://github.com/robonuggets/higgsfield-skill |
| `px-` | https://github.com/pixelab-ch/higgsfield-skills |
| `om-` | https://github.com/mojomast/open-higgsfield-skills (open weights: Wan VACE, LTX, FLUX Klein via ComfyUI / Colab) |
| `ac-` | https://github.com/alchaincyf/seedance-skill (white-model driven Seedance) |
| `op-` | https://github.com/opcspace/blender-seedance-skills |
| `tk-` | https://github.com/timkoda/seedance-skill |
| `rns-` | https://github.com/robonuggets/seedance-skill |
| `gy-` | https://github.com/baicuya/geying-character-skill |
| `kv-` | https://github.com/markkirby125/kirby-volumetric-character-consistency |
| `cc-` | https://github.com/divolleggett/character-consistency-skill |
| `kl-` | https://github.com/wangdinwei/kling-ai-skills |

The Vizhi sunflower look pass (`character/tools/vizhi_look.py`) adapts blender-forest's mist-haze / bloom / lens / vignette
compositor and follows the ax-compositing and ax-lookdev rules (AgX-aware grade, one variable per test pass).

### Vizhi sunflower shot (shot 35 hand reach)
```
blender -b -P character/tools/scene_sunflower_reach.py -- A.blend B.blend shot.blend --hdri-rot 120
blender -b shot.blend -P character/tools/vizhi_dress.py -P character/tools/vizhi_look.py -P character/tools/render_one.py -- test.png 199 50
blender -b shot.blend -P character/tools/render_frames.py -- frames/ --pct 100 --samples 24 --fast   # ~103 s/frame at 1620x1080 on Arc 140V
ffmpeg -framerate 24 -i frames/f_%04d.png -c:v libx264 -crf 14 -pix_fmt yuv420p shot.mp4
```

## Not included (on purpose)
- Reference videos and frames taken from them (copyrighted). `analysis/REFERENCES.md` lists them; fetch privately with yt-dlp if needed.
- Model weights and packs (re-downloadable): MediaPipe models (`face_landmarker.task`, `pose_landmarker_heavy.task`,
  `selfie_multiclass_256x256.tflite` in `~/.cache/video-studio/`), LivePortrait weights (`KwaiVGI/LivePortrait`, human only),
  MakeHuman CC0 packs (system assets, faceunits01, visemes01), MPFB extension (Blender Get Extensions).
- Python environments, renders, test outputs, personal photos.

## Setup (Windows)
1. FFmpeg, Python 3.12, Blender 5.3, `pip install -r requirements.txt` (analysis + cards; playwright: `python -m playwright install chromium`).
2. MediaPipe models into `~/.cache/video-studio/`:
   - https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
   - https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task
   - selfie multiclass model (downloaded automatically by video-studio-core `matte.py`)
3. Blender: `blender -b --online-mode -c extension install --enable mpfb`, then
   `blender -b -P character/tools/blender_install_packs.py -- makehuman_system_assets_cc0.zip faceunits01.zip visemes01.zip`
   (packs from https://static.makehumancommunity.org/assets/assetpacks.html, CC0). Never use `--factory-startup` (disables MPFB).
4. LivePortrait (optional, photoreal portrait animation): `py -3.12 -m venv engines/venv_xpu`,
   `pip install torch torchvision --index-url https://download.pytorch.org/whl/xpu`, clone https://github.com/KwaiVGI/LivePortrait
   into `engines/LivePortrait`, download `liveportrait/*` weights, run `engines/lp_xpu.py`.

## Rules
- Character doubles only of people who consented (`charsheet.py` refuses without `--consent`).
- Real film footage, logos and songs are copyrighted: use your own or licensed material in anything you publish.
