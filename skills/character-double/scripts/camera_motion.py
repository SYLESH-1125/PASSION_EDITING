"""Measure the camera move of a shot from optical flow (for rebuilding it in Blender).

Per frame pair (dense Farneback flow on a 480 px wide copy):
  pan_x, pan_y   median flow of the BACKGROUND band (top 30 % of frame) in px/frame @480w  -> pan / track
  fg_x           median flow of the FOREGROUND band (bottom 30 %)                           -> parallax
  zoom           mean radial divergence (flow . r / |r|^2)                                  -> push-in (+) / pull-out (-)
  rot            mean curl                                                                   -> roll
  shake          high-pass of pan (frame-to-frame jitter)                                    -> handheld
Classifies: static / pan / track (parallax fg >> bg) / push-in / pull-out / crane / handheld, and prints totals
(degrees of pan assuming a horizontal FOV, % zoom), plus the frame where subjects meet if --track is given.

usage: python -I camera_motion.py VIDEO START_S END_S [--hfov 60]
"""
import sys, json, math
import numpy as np, cv2

video, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
hfov = float(sys.argv[sys.argv.index("--hfov") + 1]) if "--hfov" in sys.argv else 60.0
cap = cv2.VideoCapture(video); fps = cap.get(cv2.CAP_PROP_FPS)
cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(a * fps)))
prev = None; rows = []
n = int(round((b - a) * fps))
for i in range(n):
    ok, fr = cap.read()
    if not ok: break
    g = cv2.cvtColor(cv2.resize(fr, (480, int(fr.shape[0] * 480 / fr.shape[1]))), cv2.COLOR_BGR2GRAY)
    if prev is not None:
        fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 3, 21, 3, 5, 1.2, 0)
        h, w = g.shape
        bg = fl[: int(h * 0.3)].reshape(-1, 2); fg = fl[int(h * 0.7):].reshape(-1, 2)
        yy, xx = np.mgrid[0:h, 0:w]; rx, ry = xx - w / 2, yy - h / 2; r2 = rx ** 2 + ry ** 2 + 1e-6
        div = float(np.mean((fl[..., 0] * rx + fl[..., 1] * ry) / r2)) * 100
        curl = float(np.mean((fl[..., 1] * rx - fl[..., 0] * ry) / r2)) * 100
        rows.append([float(np.median(bg[:, 0])), float(np.median(bg[:, 1])), float(np.median(fg[:, 0])), float(np.median(fg[:, 1])), div, curl])
    prev = g
R = np.array(rows)
if not len(R): sys.exit("no frames")
px, py, fx, fy, zm, rt = R.T
k = 5
smooth = np.convolve(px, np.ones(k) / k, mode="same")
shake = float(np.std(px - smooth) + np.std(py - np.convolve(py, np.ones(k) / k, mode="same")))
deg_per_px = hfov / 480.0
tot_pan = float(np.sum(px)) * deg_per_px          # +: content moves right = camera pans/tracks LEFT
tot_tilt = float(np.sum(py)) * deg_per_px
zoom_pct = float(np.sum(zm))                       # cumulative % scale change (approx)
parallax = float(np.median(np.abs(fx)) / (np.median(np.abs(px)) + 1e-3))
kind = []
if abs(zoom_pct) > 4: kind.append("push-in" if zoom_pct > 0 else "pull-out")
if abs(tot_pan) > 3:
    kind.append(("track" if parallax > 2.0 else "pan") + (" left" if tot_pan > 0 else " right"))
if abs(tot_tilt) > 3: kind.append("crane/tilt " + ("up" if tot_tilt > 0 else "down"))
if shake > 0.35: kind.append("handheld")
if not kind: kind.append("static" if shake < 0.2 else "handheld hold")
res = {"start": a, "end": b, "frames": len(R) + 1, "fps": round(fps, 3), "move": kind,
       "pan_deg_total": round(tot_pan, 1), "tilt_deg_total": round(tot_tilt, 1), "zoom_pct_total": round(zoom_pct, 1),
       "fg_bg_parallax_ratio": round(parallax, 2), "shake": round(shake, 3),
       "bg_px_per_frame_median": round(float(np.median(px)), 3), "fg_px_per_frame_median": round(float(np.median(fx)), 3),
       "speed_profile_thirds": [round(float(np.mean(np.abs(px[i * len(px) // 3:(i + 1) * len(px) // 3]))), 3) for i in range(3)]}
print(json.dumps(res))
