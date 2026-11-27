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
