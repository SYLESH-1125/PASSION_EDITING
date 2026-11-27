"""Photo -> character sheet (measured, not drawn).

For every photo of ONE person: MediaPipe face landmarker (478 pts + 52 blendshapes + head pose), pose landmarker
(33 body pts), selfie multiclass segmenter (hair / face skin / body skin / clothes). From that:
  - view per photo: front / 3q_left / 3q_right / profile_left / profile_right / back (subject's left/right)
  - expression per photo (neutral, smile, laugh, surprised, intense, eyes_closed) from blendshapes
  - face geometry ratios averaged over front photos (+ spread = consistency)
  - body proportions in head-heights from full-body photos (approx, labelled so)
  - palette: face skin, body skin, hair, clothes (dominant colours, hex)
  - aligned crops: eye line and face scale normalised so the turnaround reads as one person
  - identity consistency check: geometric outliers flagged (NOT face recognition - confirm on the sheet)
  - missing views listed, so the user knows which photos to add
Outputs: OUT/character.json, OUT/sheet.html, OUT/sheet.png, OUT/crops/*.png

usage (python with mediapipe + playwright, e.g. video-studio-core venv):
  python charsheet.py PHOTOS_DIR OUT_DIR --name "Name" --consent "how consent was given" [--height-cm 172]
Refuses to run without --consent: only people who agreed to be animated.
"""
import argparse, json, math, os, sys, glob, datetime
import numpy as np, cv2
from PIL import Image, ImageOps

CACHE = os.path.join(os.path.expanduser("~"), ".cache", "video-studio")
M_FACE = os.path.join(CACHE, "face_landmarker.task")
M_POSE = os.path.join(CACHE, "pose_landmarker_heavy.task")
M_SEG = os.path.join(CACHE, "selfie_multiclass_256x256.tflite")
SEG_CLASSES = {1: "hair", 2: "body_skin", 3: "face_skin", 4: "clothes", 5: "accessories"}

# face landmark indices (MediaPipe 468/478 topology)
L = dict(top=10, chin=152, cheek_r=234, cheek_l=454, jaw_r=172, jaw_l=397, eye_r_out=33, eye_r_in=133,
         eye_l_in=362, eye_l_out=263, nose_tip=1, nose_bridge=6, subnasale=2, alar_r=129, alar_l=358,
         mouth_r=61, mouth_l=291, lip_top=0, lip_bot=17, brow_r=105, brow_l=334, iris_r=468, iris_l=473)


def load_rgb(path, max_side=2048):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    s = max_side / max(im.size)
    if s < 1:
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    return np.array(im)


def models():
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    face = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_path=M_FACE), num_faces=4, output_face_blendshapes=True,
        output_facial_transformation_matrixes=True, min_face_detection_confidence=0.4))
    pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_path=M_POSE), num_poses=2, min_pose_detection_confidence=0.4))
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=mpt.BaseOptions(model_asset_path=M_SEG), output_category_mask=True))
    return mp, face, pose, seg


def yaw_pitch_roll(M):
    R = np.array(M)[:3, :3]
    yaw = math.degrees(math.atan2(R[0, 2], R[2, 2]))
    pitch = math.degrees(math.asin(max(-1, min(1, -R[1, 2]))))
    roll = math.degrees(math.atan2(R[1, 0], R[1, 1]))
    return yaw, pitch, roll


def expression(bs):
    g = lambda *k: float(np.mean([bs.get(x, 0) for x in k]))
    smile, jaw = g("mouthSmileLeft", "mouthSmileRight"), g("jawOpen")
    blink, bdown, binner = g("eyeBlinkLeft", "eyeBlinkRight"), g("browDownLeft", "browDownRight"), g("browInnerUp")
    if blink > 0.6: return "eyes_closed"
    if smile > 0.5 and jaw > 0.25: return "laugh"
    if smile > 0.45: return "smile"
    if jaw > 0.35 and binner > 0.3: return "surprised"
    if bdown > 0.35: return "intense"
    return "neutral"


def dominant(pixels, k=3, min_px=50):
    if len(pixels) < min_px: return []
    px = pixels[np.random.default_rng(0).choice(len(pixels), min(len(pixels), 6000), replace=False)].astype(np.float32)
    k = min(k, len(px))
    _, lab, cen = cv2.kmeans(px, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    cnt = np.bincount(lab.flatten(), minlength=k)
    order = np.argsort(-cnt); res = []
    for i in order:   # merge near-identical shades (< 18 RGB distance) into the bigger one
        hit = next((r for r in res if np.linalg.norm(r["_c"] - cen[i]) < 18), None)
        if hit: hit["share"] += float(cnt[i] / cnt.sum()); continue
        res.append({"_c": cen[i], "hex": "#%02x%02x%02x" % tuple(int(c) for c in cen[i]), "share": float(cnt[i] / cnt.sum())})
    return [{"hex": r["hex"], "share": round(r["share"], 3)} for r in res]


def analyse(path, mp, face, pose, seg):
    rgb = load_rgb(path); h, w = rgb.shape[:2]
    img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
    fr, pr, sr = face.detect(img), pose.detect(img), seg.segment(img)
    cat = sr.category_mask.numpy_view().copy()
    if cat.ndim == 3: cat = cat[..., 0]
    cat = cv2.resize(cat, (w, h), interpolation=cv2.INTER_NEAREST)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    out = {"file": os.path.basename(path), "path": os.path.abspath(path), "w": w, "h": h, "notes": []}
    # face: largest
    fi = None
    if fr.face_landmarks:
        areas = []
        for lm in fr.face_landmarks:
            xs, ys = [p.x * w for p in lm], [p.y * h for p in lm]
            areas.append((max(xs) - min(xs)) * (max(ys) - min(ys)))
        fi = int(np.argmax(areas))
        if len(fr.face_landmarks) > 1: out["notes"].append(f"{len(fr.face_landmarks)} faces in photo - used the largest")
        lm = fr.face_landmarks[fi]
        P = np.array([[p.x * w, p.y * h, p.z * w] for p in lm])
        yaw, pitch, roll = yaw_pitch_roll(fr.facial_transformation_matrixes[fi])
        mid = (P[L["cheek_r"], 0] + P[L["cheek_l"], 0]) / 2
        fw = abs(P[L["cheek_l"], 0] - P[L["cheek_r"], 0]) + 1e-6
        nose_off = (P[L["nose_tip"], 0] - mid) / fw          # >0: nose towards image right
        side = "right" if nose_off > 0 else "left"            # image side the face turns to
        subj = "left" if side == "right" else "right"         # = subject's own side
        a = abs(yaw)
        view = "front" if a < 15 else (f"3q_{subj}" if a < 45 else f"profile_{subj}")
        bs = {c.category_name: c.score for c in fr.face_blendshapes[fi]}
        x0, y0, x1, y1 = P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max()
        sharp = float(cv2.Laplacian(gray[int(max(0, y0)):int(y1), int(max(0, x0)):int(x1)], cv2.CV_64F).var()) if y1 > y0 and x1 > x0 else 0
        out.update({"face": True, "landmarks": P[:, :2].round(1).tolist(), "yaw": round(yaw, 1), "pitch": round(pitch, 1),
                    "roll": round(roll, 1), "nose_offset": round(float(nose_off), 3), "view": view,
                    "expression": expression(bs), "blendshapes": {k: round(v, 3) for k, v in bs.items() if v > 0.05},
                    "face_box": [round(float(v), 1) for v in (x0, y0, x1, y1)], "face_px": round(float(y1 - y0), 1), "sharpness": round(sharp, 1)})
        if a < 15:
            d = lambda i, j: float(np.linalg.norm(P[L[i], :2] - P[L[j], :2]))
            FW, FH = d("cheek_r", "cheek_l"), d("top", "chin")
            out["face_ratios"] = {
                "face_h_over_w": FH / FW, "jaw_w": d("jaw_r", "jaw_l") / FW, "eye_outer_span": d("eye_r_out", "eye_l_out") / FW,
                "eye_inner_gap": d("eye_r_in", "eye_l_in") / FW, "eye_w": (d("eye_r_out", "eye_r_in") + d("eye_l_in", "eye_l_out")) / 2 / FW,
                "nose_w": d("alar_r", "alar_l") / FW, "nose_len": d("nose_bridge", "subnasale") / FH, "mouth_w": d("mouth_r", "mouth_l") / FW,
                "lips_h": d("lip_top", "lip_bot") / FH, "brow_to_chin": ((d("brow_r", "chin") + d("brow_l", "chin")) / 2) / FH}
    else:
        out["face"] = False
    # pose
    if pr.pose_landmarks:
        best = max(pr.pose_landmarks, key=lambda lm: np.ptp([p.y for p in lm]))
        K = np.array([[p.x * w, p.y * h, p.visibility] for p in best])
        out["pose"] = K.round(2).tolist()
        vis = lambda *i: min(K[j, 2] for j in i)
        out["full_body"] = bool(vis(0) > 0.4 and max(K[27, 2], K[28, 2]) > 0.5 and max(K[29, 2], K[30, 2], K[31, 2], K[32, 2]) > 0.4)
        if not out["face"]:
            ear_r, ear_l, nose = K[8, 2], K[7, 2], K[0, 2]
            if nose < 0.3 and vis(11, 12) > 0.5: out["view"] = "back"
            elif abs(ear_r - ear_l) > 0.3: out["view"] = "profile_" + ("right" if ear_r > ear_l else "left")
            else: out["view"] = "unknown"
            out["notes"].append("no face landmarks; view from body pose")
        person = (cat > 0).astype(np.uint8)
        ys, xs = np.nonzero(person)
        if out["full_body"] and len(ys):
            head_top = float(ys.min()); feet = float(max(K[29:33, 1].max(), K[27:29, 1].max()))
            out["height_px"] = round(feet - head_top, 1)
            if out["face"]:
                chin = out["landmarks"][L["chin"]][1]
                head_h = chin - head_top
                out["head_heights"] = round(out["height_px"] / head_h, 2) if head_h > 0 else None
                out["shoulder_over_head_w"] = round(float(np.linalg.norm(K[11, :2] - K[12, :2])) /
                                                    max(1, out["face_box"][2] - out["face_box"][0]), 2)
        out["person_box"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(ys) else None
    else:
        out["full_body"] = False
        if not out["face"]:
            out["view"] = "none"; out["notes"].append("no person found")
    # palette per class
    out["palette"] = {name: dominant(rgb[cat == c]) for c, name in SEG_CLASSES.items() if (cat == c).sum() > 400}
    out["_rgb_shape"] = [h, w]
    return out


def aligned_head(rec, out_png, size=420):
    """Crop head-and-shoulders with eye line at 42 % height and face height = 46 % of tile."""
    rgb = load_rgb(rec["path"]); h, w = rgb.shape[:2]
    if rec.get("face"):
        P = np.array(rec["landmarks"])
        eye = (P[L["eye_r_out"]] + P[L["eye_l_out"]] + P[L["eye_r_in"]] + P[L["eye_l_in"]]) / 4
        fh = rec["face_px"]; s = size * 0.46 / fh
        dx, dy = P[L["eye_l_out"]] - P[L["eye_r_out"]]
        ang = math.degrees(math.atan2(dy, dx)) if rec["view"] == "front" else 0.0   # level the eyes on front views
        M = cv2.getRotationMatrix2D((float(eye[0]), float(eye[1])), ang, s)
        M[0, 2] += size / 2 - eye[0]; M[1, 2] += size * 0.42 - eye[1]
    elif rec.get("pose"):
        K = np.array(rec["pose"]); c = (K[11, :2] + K[12, :2]) / 2
        sw = np.linalg.norm(K[11, :2] - K[12, :2]) + 1e-6; s = size * 0.55 / sw
        M = np.array([[s, 0, size / 2 - c[0] * s], [0, s, size * 0.80 - c[1] * s]], np.float32)
    else:
        return None
    tile = cv2.warpAffine(rgb, M, (size, size), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(20, 20, 24))
    Image.fromarray(tile).save(out_png); return out_png


def full_body(rec, out_png, height=900):
    if not rec.get("person_box"): return None
    rgb = load_rgb(rec["path"]); x0, y0, x1, y1 = rec["person_box"]
    pad = int(0.04 * (y1 - y0)); y0 = max(0, y0 - pad); y1 = min(rgb.shape[0], y1 + pad)
    cx = (x0 + x1) // 2; half = int((y1 - y0) * 0.30)
    crop = rgb[y0:y1, max(0, cx - half):min(rgb.shape[1], cx + half)]
    s = height / crop.shape[0]
    Image.fromarray(crop).resize((max(1, int(crop.shape[1] * s)), height), Image.LANCZOS).save(out_png); return out_png


def pick(recs, view, prefer_neutral=True):
    c = [r for r in recs if r.get("view") == view and r.get("flag") is None]
    if not c: return None
    def score(r):
        sc = r.get("face_px", 100) / 100 + math.log1p(r.get("sharpness", 1)) * 0.5
        if prefer_neutral and r.get("expression") == "neutral": sc += 3
        if view == "front": sc -= abs(r.get("yaw", 0)) * 0.2
        return sc
    return max(c, key=score)


def consistency(recs):
    F = [r for r in recs if "face_ratios" in r]
    if len(F) < 3: return {"checked": len(F), "note": "need 3+ front photos for a consistency check"}
    keys = ["face_h_over_w", "jaw_w", "eye_outer_span", "eye_inner_gap", "nose_w", "nose_len", "brow_to_chin"]  # mouth excluded (expression)
    X = np.array([[r["face_ratios"][k] for k in keys] for r in F])
    med = np.median(X, 0); mad = np.median(np.abs(X - med), 0) + 1e-3
    z = np.abs(X - med) / mad
    flagged = []
    for r, zz in zip(F, z):
        if (zz > 5).sum() >= 3:
            r["flag"] = "face geometry differs from the other photos - different person or strong lens distortion? check it"
            flagged.append(r["file"])
    return {"checked": len(F), "flagged": flagged,
            "note": "geometric check only (not face recognition); always confirm on the sheet that every photo is the same person"}


def build_sheet(char, out_dir):
    from playwright.sync_api import sync_playwright
    def tile(p, label, need=False):
        if not p: return f'<div class="tile need"><span>NEED PHOTO<br>{label}</span></div>'
        return f'<div class="tile"><img src="{os.path.relpath(p, out_dir).replace(os.sep, "/")}"><b>{label}</b></div>'
    t = char["turnaround"]
    views = [("front", "FRONT"), ("3q_left", "3/4 LEFT"), ("profile_left", "PROFILE LEFT"), ("3q_right", "3/4 RIGHT"),
             ("profile_right", "PROFILE RIGHT"), ("back", "BACK")]
    row1 = "".join(tile(t.get(k), lab) for k, lab in views)
    row2 = "".join(f'<div class="body"><img src="{os.path.relpath(p, out_dir).replace(os.sep, "/")}"><b>{v.upper()}</b></div>'
                   for v, p in char["full_body"].items()) or '<div class="tile need wide"><span>NEED a full-body photo (head to feet, straight on)</span></div>'
    row3 = "".join(tile(p, e.upper()) for e, p in char["expressions"].items())
    sw = ""
    for part, cols in char["palette"].items():
        sw += f'<div class="pal"><b>{part.replace("_", " ").upper()}</b>' + "".join(
            f'<div class="sw" style="background:{c["hex"]}"><i>{c["hex"]}</i></div>' for c in cols[:3]) + "</div>"
    fr = char["face_ratios"]
    rows = "".join(f"<tr><td>{k.replace('_', ' ')}</td><td>{v['mean']:.3f}</td><td>&plusmn;{v['sd']:.3f}</td></tr>" for k, v in fr.items())
    b = char["body"]
    body_txt = (f"{b['head_heights']} head-heights tall (approx, from {b['n']} full-body photo(s))" if b.get("head_heights") else "no full-body measurement yet") + \
               (f" &middot; {char['height_cm']} cm" if char.get("height_cm") else "")
    miss = ", ".join(char["missing_views"]) or "none"
    flag = ", ".join(char["consistency"].get("flagged", [])) or "none"
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;background:#141418;color:#e8e6e1;font-family:'Segoe UI',Arial,sans-serif;width:2520px;padding:40px;box-sizing:border-box}}
h1{{font-size:56px;margin:0;letter-spacing:.04em}} .meta{{color:#9a978f;font-size:20px;margin:6px 0 26px}}
h2{{font-size:22px;letter-spacing:.25em;color:#d9b45a;margin:30px 0 12px;border-bottom:1px solid #333;padding-bottom:6px}}
.row{{display:flex;gap:12px;flex-wrap:wrap}} .tile{{width:384px;height:430px;position:relative;background:#1d1d22;border-radius:6px;overflow:hidden;box-sizing:border-box}}
.tile img{{width:384px;height:384px;object-fit:cover;display:block}} .tile b{{position:absolute;bottom:8px;left:12px;font-size:18px;letter-spacing:.15em}}
.need{{border:3px dashed #a8483a;display:flex;align-items:center;justify-content:center;text-align:center;color:#e07a62;font-size:22px;letter-spacing:.1em}}
.wide{{width:800px;height:200px}} .body{{height:960px;position:relative}} .body img{{height:900px;display:block;border-radius:6px}}
.body b{{display:block;font-size:18px;letter-spacing:.15em;margin-top:8px}}
.pal{{background:#1d1d22;padding:14px;border-radius:6px;min-width:300px}} .pal b{{font-size:16px;letter-spacing:.15em;color:#bbb}}
.sw{{height:70px;margin-top:8px;border-radius:4px;position:relative}} .sw i{{position:absolute;bottom:4px;left:8px;font-size:15px;color:#fff;text-shadow:0 1px 3px #000;font-style:normal}}
table{{border-collapse:collapse;font-size:19px}} td{{padding:5px 22px 5px 0;border-bottom:1px solid #2a2a30}} .note{{color:#9a978f;font-size:17px;max-width:1400px}}
</style></head><body>
<h1>{char['name']}</h1>
<div class="meta">character sheet &middot; {len(char['photos'])} photos analysed &middot; {char['created']} &middot; consent: {char['consent']}</div>
<h2>TURNAROUND (eye line &amp; face scale normalised)</h2><div class="row">{row1}</div>
<h2>FULL BODY</h2><div class="row">{row2}</div>
<h2>EXPRESSIONS</h2><div class="row">{row3 or '<div class="note">only one expression found</div>'}</div>
<h2>PALETTE (measured from segmentation)</h2><div class="row">{sw}</div>
<h2>MEASUREMENTS</h2><div class="row"><div><table><tr><td><b>face ratio</b></td><td><b>mean</b></td><td><b>spread</b></td></tr>{rows}</table></div>
<div class="note" style="margin-left:60px">BODY: {body_txt}<br><br>MISSING VIEWS: {miss}<br><br>CONSISTENCY FLAGS: {flag}<br>
{char['consistency'].get('note', '')}<br><br>Ratios are fractions of face width (or face height for nose length, lips, brow-to-chin),
averaged over front photos only.</div></div>
</body></html>"""
    hp = os.path.join(out_dir, "sheet.html"); open(hp, "w", encoding="utf-8").write(html)
    with sync_playwright() as p:
        br = p.chromium.launch(); pg = br.new_page(viewport={"width": 2520, "height": 1000})
        pg.goto("file:///" + os.path.abspath(hp).replace(os.sep, "/")); pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(out_dir, "sheet.png"), full_page=True); br.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos"); ap.add_argument("out")
    ap.add_argument("--name", required=True); ap.add_argument("--consent", required=True,
                    help="how this person agreed to be turned into an animated character (refused without it)")
    ap.add_argument("--height-cm", type=float)
    a = ap.parse_args()
    if len(a.consent.strip()) < 8:
        sys.exit("refused: describe the consent (who agreed, for what use)")
    files = sorted(f for e in ("jpg", "jpeg", "png", "webp", "JPG", "JPEG", "PNG", "WEBP") for f in glob.glob(os.path.join(a.photos, "*." + e)))
    files = sorted(set(files))
    if not files: sys.exit("no photos found")
    os.makedirs(os.path.join(a.out, "crops"), exist_ok=True)
    mp, face, pose, seg = models()
    recs = []
    for f in files:
        try:
            r = analyse(f, mp, face, pose, seg); recs.append(r)
            print(f"{r['file']}: view={r.get('view')} expr={r.get('expression', '-')} yaw={r.get('yaw', '-')} full_body={r.get('full_body')} {'; '.join(r['notes'])}")
        except Exception as e:
            print(f"{os.path.basename(f)}: FAILED {e}")
    cons = consistency(recs)
    crops = os.path.join(a.out, "crops")
    turn = {}
    for v in ("front", "3q_left", "profile_left", "3q_right", "profile_right", "back"):
        r = pick(recs, v)
        turn[v] = aligned_head(r, os.path.join(crops, f"head_{v}.png")) if r else None
        if r: r["used_as"] = r.get("used_as", []) + [f"turnaround:{v}"]
    expr = {}
    for e in ("neutral", "smile", "laugh", "surprised", "intense", "eyes_closed"):
        c = [r for r in recs if r.get("expression") == e and r.get("view") in ("front", "3q_left", "3q_right") and not r.get("flag")]
        if c:
            r = max(c, key=lambda r: r.get("face_px", 0) - abs(r.get("yaw", 0)) * 3)
            expr[e] = aligned_head(r, os.path.join(crops, f"expr_{e}.png"))
    fb = {}
    for v in ("front", "3q_left", "3q_right", "profile_left", "profile_right", "back"):
        c = [r for r in recs if r.get("full_body") and r.get("view") == v and not r.get("flag")]
        if c:
            r = max(c, key=lambda r: r.get("height_px", 0)); fb[v] = full_body(r, os.path.join(crops, f"body_{v}.png"))
    # palette: pool by part over all non-flagged photos, weighted by share
    pal = {}
    for part in ("face_skin", "body_skin", "hair", "clothes"):
        pool = [c for r in recs if not r.get("flag") for c in r.get("palette", {}).get(part, [])[:2]]
        if pool:
            hexes = np.array([[int(c["hex"][i:i + 2], 16) for i in (1, 3, 5)] for c in pool], np.float32)
            pal[part] = dominant(np.repeat(hexes, [max(1, int(c["share"] * 20)) for c in pool], axis=0), 3, min_px=1)
    F = [r["face_ratios"] for r in recs if "face_ratios" in r and not r.get("flag")]
    fr = {k: {"mean": float(np.mean([x[k] for x in F])), "sd": float(np.std([x[k] for x in F]))} for k in (F[0] if F else {})}
    # mouth/lip shape changes with expression: keep ratios from NEUTRAL front photos separately (the 3D fit uses these)
    FN = [r["face_ratios"] for r in recs if "face_ratios" in r and not r.get("flag") and r.get("expression") == "neutral"]
    fr_neutral = {k: {"mean": float(np.mean([x[k] for x in FN])), "sd": float(np.std([x[k] for x in FN])), "n": len(FN)}
                  for k in (FN[0] if FN else {})}
    HH = [r["head_heights"] for r in recs if r.get("head_heights") and not r.get("flag")]
    missing = [v for v, p in turn.items() if not p] + ([] if fb else ["full_body"]) + ([] if FN else ["neutral_front"])
    char = {"name": a.name, "consent": a.consent, "created": datetime.date.today().isoformat(), "height_cm": a.height_cm,
            "photos": [{k: v for k, v in r.items() if k not in ("landmarks", "_rgb_shape")} for r in recs],
            "turnaround": turn, "expressions": expr, "full_body": fb, "palette": pal, "face_ratios": fr,
            "face_ratios_neutral": fr_neutral,
            "body": {"head_heights": round(float(np.median(HH)), 2) if HH else None, "n": len(HH)},
            "consistency": cons, "missing_views": missing,
            "blender": {"front_ref": fb.get("front") or turn.get("front"), "side_ref": fb.get("profile_left") or fb.get("profile_right")
                        or turn.get("profile_left") or turn.get("profile_right"), "back_ref": fb.get("back") or turn.get("back"),
                        "height_cm": a.height_cm}}
    json.dump(char, open(os.path.join(a.out, "character.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # landmarks kept separately (large)
    json.dump({r["file"]: r.get("landmarks") for r in recs}, open(os.path.join(a.out, "landmarks.json"), "w"))
    build_sheet(char, a.out)
    print(json.dumps({"views": {k: bool(v) for k, v in turn.items()}, "expressions": list(expr), "full_body": list(fb),
                      "missing": missing, "flagged": cons.get("flagged", []), "sheet": os.path.join(a.out, "sheet.png")}, indent=1))


if __name__ == "__main__":
    main()
