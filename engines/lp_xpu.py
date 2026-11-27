"""LivePortrait on Intel Arc (XPU) with MediaPipe instead of InsightFace.

Animates a still photo of a (consenting) person with the face/head performance of a driving video:
expressions, eye blinks, lip movement, head turns - photoreal, at the photo's own resolution of the face region,
pasted back into the full photo (stitching on).

Changes vs upstream (KwaiVGI/LivePortrait, MIT):
  - device: networks moved to torch 'xpu' (Intel Arc), fp16 autocast on xpu
  - face detection + 106-pt crop landmarks: MediaPipe face landmarker (Apache-2.0) instead of InsightFace
    buffalo_l (non-commercial research licence). LivePortrait's own 203-pt landmark model (MIT) still refines.

usage: venv_xpu python lp_xpu.py --source PHOTO --driving VIDEO --out OUT.mp4 [--cpu] [--no-paste]
"""
import argparse, os, sys, time, types
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.join(HERE, "LivePortrait")
sys.path.insert(0, LP)
M_FACE = os.path.join(os.path.expanduser("~"), ".cache", "video-studio", "face_landmarker.task")

# MediaPipe 478 -> the InsightFace-106 slots LivePortrait's crop actually reads
EYE_A = [33, 133, 159, 145]      # subject's right eye (image left)  -> 106 idx 33,35,40,39
EYE_B = [362, 263, 386, 374]     # subject's left eye (image right)  -> 106 idx 87,89,94,93
LIP_UP, LIP_LO = 13, 14          # inner lip centre top / bottom      -> 106 idx 52 / 61
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149,
        150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


class MPFace:
    """Drop-in for LivePortrait's FaceAnalysisDIY: .prepare(), .warmup(), .get(img_bgr, ...) -> [face]."""
    def __init__(self, *a, **k):
        import mediapipe as mp
        from mediapipe.tasks import python as mpt
        from mediapipe.tasks.python import vision
        self.mp = mp
        self.det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=mpt.BaseOptions(model_asset_path=M_FACE), num_faces=4, min_face_detection_confidence=0.4))

    def prepare(self, *a, **k): pass
    def warmup(self, *a, **k): pass

    def get(self, img_bgr, flag_do_landmark_2d_106=True, direction="large-small", max_face_num=0, **k):
        h, w = img_bgr.shape[:2]
        rgb = np.ascontiguousarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
        r = self.det.detect(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb))
        faces = []
        for lm in r.face_landmarks:
            P = np.array([[p.x * w, p.y * h] for p in lm], np.float32)
            pt = np.zeros((106, 2), np.float32)
            ov = P[OVAL]
            for i in range(106):
                pt[i] = ov[i % len(ov)]                      # outline everywhere -> correct crop box
            for dst, src in zip((33, 35, 40, 39), EYE_A): pt[dst] = P[src]
            for dst, src in zip((87, 89, 94, 93), EYE_B): pt[dst] = P[src]
            pt[52], pt[61] = P[LIP_UP], P[LIP_LO]
            x0, y0 = P.min(0); x1, y1 = P.max(0)
            f = types.SimpleNamespace(bbox=np.array([x0, y0, x1, y1], np.float32), landmark_2d_106=pt,
                                      kps=np.stack([P[468] if len(P) > 468 else P[33], P[473] if len(P) > 473 else P[263],
                                                    P[1], P[61], P[291]]), det_score=0.99)
            faces.append(f)
        faces.sort(key=lambda f: -(f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
        return faces[:max_face_num] if max_face_num else faces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True); ap.add_argument("--driving", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--cpu", action="store_true"); ap.add_argument("--no-paste", action="store_true")
    ap.add_argument("--no-half", action="store_true")
    a = ap.parse_args()
    import torch
    import src.utils.cropper as cropper_mod
    cropper_mod.FaceAnalysisDIY = MPFace
    from src.config.argument_config import ArgumentConfig
    from src.config.inference_config import InferenceConfig
    from src.config.crop_config import CropConfig
    from src.live_portrait_pipeline import LivePortraitPipeline

    dev = "cpu" if a.cpu or not torch.xpu.is_available() else "xpu"
    args = ArgumentConfig()
    args.source, args.driving = a.source, a.driving
    args.output_dir = os.path.dirname(os.path.abspath(a.out))
    args.flag_force_cpu = True                      # build on CPU, then move to the Arc GPU below
    args.flag_pasteback = not a.no_paste
    args.flag_use_half_precision = (dev == "xpu") and not a.no_half
    args.flag_do_torch_compile = False
    inf = InferenceConfig(); crop = CropConfig()
    for k, v in vars(args).items():
        if hasattr(inf, k): setattr(inf, k, v)
        if hasattr(crop, k): setattr(crop, k, v)
    t0 = time.time()
    pipe = LivePortraitPipeline(inference_cfg=inf, crop_cfg=crop)
    w = pipe.live_portrait_wrapper
    if dev == "xpu":
        for name in ("appearance_feature_extractor", "motion_extractor", "warping_module", "spade_generator",
                     "stitching_retargeting_module"):
            m = getattr(w, name, None)
            if m is None: continue
            if isinstance(m, dict):
                for kk in m: m[kk] = m[kk].to(dev)
            else:
                setattr(w, name, m.to(dev))
        w.device = dev
    print(f"device={dev} half={args.flag_use_half_precision} load {time.time() - t0:.1f}s")
    t1 = time.time()
    res = pipe.execute(args)
    dt = time.time() - t1
    out = res[0] if isinstance(res, (tuple, list)) else res
    if out and os.path.exists(out) and os.path.abspath(out) != os.path.abspath(a.out):
        os.replace(out, a.out)
    print(f"done in {dt:.1f}s -> {a.out}")


if __name__ == "__main__":
    main()
