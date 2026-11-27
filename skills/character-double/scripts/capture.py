"""Performance capture from an ordinary video (phone is fine) -> motion data for the Blender double.

Per frame (resampled to the target fps, default 30):
  face: 52 ARKit-named blendshapes (MediaPipe face landmarker) + head rotation (yaw/pitch/roll)
  body: 33 pose landmarks in metric 3D world coordinates (hips-centred) + visibility
Smoothing: One-Euro filter per channel (kills jitter, keeps fast moves) - the difference between "robotic" and
"human" motion. Gaps (face lost for a few frames) are filled by holding/blending, and reported.

Output: capture.json  {"fps", "frames", "face": [{bs..., "yaw","pitch","roll"} | null], "body": [[[x,y,z,vis]*33] | null],
                        "quality": {...}}
usage (python with mediapipe): python capture.py VIDEO OUT_JSON [--fps 30] [--start S] [--end S]
Only capture performers who agreed to it.
"""
import argparse, json, math, os, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from charsheet import M_FACE, M_POSE, yaw_pitch_roll


class OneEuro:
    """One-Euro filter (Casiez et al. 2012): adaptive low-pass, little lag on fast motion."""
    def __init__(self, fps, min_cutoff=1.2, beta=0.02, d_cutoff=1.0):
        self.f, self.mc, self.b, self.dc = fps, min_cutoff, beta, d_cutoff
        self.x = self.dx = None

    def a(self, c):
        te = 1.0 / self.f; r = 2 * math.pi * c * te; return r / (r + 1)

    def __call__(self, x):
        x = np.asarray(x, float)
        if self.x is None:
            self.x, self.dx = x, np.zeros_like(x); return x
        dx = (x - self.x) * self.f
        self.dx = self.dx + self.a(self.dc) * (dx - self.dx)
        cut = self.mc + self.b * np.abs(self.dx)
        al = np.vectorize(self.a)(cut) if np.ndim(cut) else self.a(cut)
        self.x = self.x + al * (x - self.x); return self.x


def frames(video, fps, start, end):
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                         "-of", "csv=p=0", video], capture_output=True, text=True).stdout.strip().split(",")
    w, h = int(pr[0]), int(pr[1]); s = min(1.0, 960 / max(w, h)); W, H = int(w * s) // 2 * 2, int(h * s) // 2 * 2
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(start)] if start else []) + ["-i", video] + (["-t", str(end - (start or 0))] if end else []) + \
          ["-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("out")
    ap.add_argument("--fps", type=int, default=30); ap.add_argument("--start", type=float); ap.add_argument("--end", type=float)
    a = ap.parse_args()
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    VM = vision.RunningMode.VIDEO
    face = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=M_FACE),
            running_mode=VM, num_faces=1, output_face_blendshapes=True, output_facial_transformation_matrixes=True))
    pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=M_POSE),
            running_mode=VM, num_poses=1))
    F, B = [], []
    for i, fr in enumerate(frames(a.video, a.fps, a.start, a.end)):
        ts = int(i * 1000 / a.fps)
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(fr))
        fr_r, po_r = face.detect_for_video(img, ts), pose.detect_for_video(img, ts)
        if fr_r.face_blendshapes:
            d = {c.category_name: float(c.score) for c in fr_r.face_blendshapes[0] if c.category_name != "_neutral"}
            d["yaw"], d["pitch"], d["roll"] = yaw_pitch_roll(fr_r.facial_transformation_matrixes[0])
            F.append(d)
        else:
            F.append(None)
        if po_r.pose_world_landmarks:
            B.append([[p.x, p.y, p.z, p.visibility] for p in po_r.pose_world_landmarks[0]])
        else:
            B.append(None)
    n = len(F)
    # fill short gaps (<= 6 f) by linear interpolation, report longer ones
    def fill(seq, vec, unvec):
        idx = [k for k, v in enumerate(seq) if v is not None]; gaps = []
        for k0, k1 in zip(idx, idx[1:]):
            if k1 - k0 > 1:
                if k1 - k0 - 1 <= 6:
                    v0, v1 = vec(seq[k0]), vec(seq[k1])
                    for k in range(k0 + 1, k1):
                        t = (k - k0) / (k1 - k0); seq[k] = unvec(v0 + (v1 - v0) * t)
                else:
                    gaps.append([k0 + 1, k1 - 1])
        return gaps
    keys = sorted(next((d for d in F if d), {}).keys())
    fg = fill(F, lambda d: np.array([d[k] for k in keys]), lambda v: dict(zip(keys, v.tolist())))
    bg = fill(B, lambda b: np.array(b, float), lambda v: v.tolist())
    # smoothing
    fe, be = OneEuro(a.fps, 1.5, 0.05), OneEuro(a.fps, 1.0, 0.3)
    for k in range(n):
        if F[k] is not None:
            v = fe(np.array([F[k][kk] for kk in keys])); F[k] = {kk: round(float(x), 4) for kk, x in zip(keys, v)}
        if B[k] is not None:
            arr = np.array(B[k]); arr[:, :3] = be(arr[:, :3]); B[k] = np.round(arr, 4).tolist()
    q = {"frames": n, "face_found": sum(1 for d in F if d) / max(1, n), "body_found": sum(1 for b in B if b) / max(1, n),
         "face_gaps_over_6f": fg, "body_gaps_over_6f": bg}
    json.dump({"fps": a.fps, "frames": n, "blendshape_names": keys, "face": F, "body": B, "quality": q}, open(a.out, "w"))
    print(json.dumps(q))


if __name__ == "__main__":
    main()
