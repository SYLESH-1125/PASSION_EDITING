"""Map MediaPipe face landmarks to MPFB basemesh vertex indices (one-time per base mesh topology).
Input: probe dir from `blender_double.py probe` (face_front.png + probe.json with projected front-facing vertices).
Output: calib.json {"vertex_of": {landmark_name: vertex_index}, "px_error": {...}}
usage (python with mediapipe): python calibrate.py PROBE_DIR CALIB_JSON
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from charsheet import M_FACE, L
from PIL import Image

probe, out = sys.argv[1], sys.argv[2]
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=M_FACE), num_faces=1))
rgb = np.array(Image.open(os.path.join(probe, "face_front.png")).convert("RGB"))
h, w = rgb.shape[:2]
r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
if not r.face_landmarks:
    sys.exit("MediaPipe found no face on the probe render - check lighting/hair")
P = np.array([[p.x * w, p.y * h] for p in r.face_landmarks[0]])
pj = json.load(open(os.path.join(probe, "probe.json")))
V = np.array(pj["verts"], float)               # idx, x(0..1), y(0..1 top-down), depth
xy = V[:, 1:3] * [w, h]
need = dict(L); need.pop("iris_r", None); need.pop("iris_l", None)
vertex_of, err = {}, {}
for name, lid in need.items():
    d = np.linalg.norm(xy - P[lid], axis=1)
    near = np.nonzero(d < max(3.0, d.min() + 2.0))[0]
    k = near[np.argmin(V[near, 3])]            # closest to camera among the nearest few (front surface)
    vertex_of[name] = int(V[k, 0]); err[name] = round(float(d[k]), 2)
json.dump({"vertex_of": vertex_of, "px_error": err, "image": [w, h]}, open(out, "w"), indent=1)
print(json.dumps({"mapped": len(vertex_of), "max_px_error": max(err.values()), "mean_px_error": round(float(np.mean(list(err.values()))), 2)}))
