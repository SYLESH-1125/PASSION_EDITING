# Character sheet: what every field is and how it is measured

| field | how | trust |
| --- | --- | --- |
| view | head yaw from the MediaPipe facial transformation matrix (|yaw| < 15 front, < 45 three-quarter, else profile); side = subject's own left/right from the nose offset; no face -> body pose (nose hidden + shoulders = back; ear visibility asymmetry = profile) | high for front/3-4; profiles beyond ~70 deg often lose face landmarks, then body pose decides |
| expression | blendshapes: eyeBlink > 0.6 eyes_closed; smile > 0.5 & jawOpen > 0.25 laugh; smile > 0.45 smile; jawOpen > 0.35 & browInnerUp > 0.3 surprised; browDown > 0.35 intense; else neutral | medium; check on the sheet |
| face ratios | front photos only (|yaw| < 15); distances between landmark pairs (cheeks 234/454, top 10, chin 152, jaw 172/397, eye corners 33/133/362/263, alar 129/358, bridge 6, subnasale 2, mouth 61/291, lips 0/17, brows 105/334) / face width (or face height); mean +- sd across photos | high if 3+ front photos and a long lens; selfies distort |
| consistency | robust z-score of the ratio vector per front photo; >= 3 ratios beyond 5 MAD -> flagged | geometric only, NOT face recognition: always confirm visually |
| head-heights | full-body photos: (feet - top of person mask) / (chin - top of person mask) | approx +-0.2; needs a straight-on full-body photo |
| shoulder / head width | pose shoulders 11-12 distance / face box width | approx |
| palette | selfie multiclass segmentation classes (hair, face skin, body skin, clothes), k-means 3 per photo, pooled weighted by area, shades closer than 18 RGB merged | lighting dependent: use photos in neutral light |
| turnaround crops | affine: eye centre to 42 % height, face height 46 % of tile, eyes levelled on front views | exact alignment of what the photos show |
| full-body crops | person mask box + 4 % pad top and bottom, centred, 900 px tall | blender_refs.py compensates the pad for true scale |
| missing_views | any turnaround slot or full body without a photo | - |
