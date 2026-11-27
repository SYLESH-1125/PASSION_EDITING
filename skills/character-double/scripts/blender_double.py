"""Blender + MPFB: build a character's 3D double from character.json (charsheet.py), fit the face to the measured
ratios, rig it (Mixamo-compatible), add ARKit face units + visemes, scale to true height, render QC views.

stages (each: blender -b [FILE] -P blender_double.py -- <stage> ...):
  build   CHARACTER_JSON OUT_BLEND [--gender 0..1] [--age YEARS] [--race asian=.6,african=.3,caucasian=.1]
          [--muscle 0..1] [--weight 0..1] [--hair short02|none] [--skin auto|NAME] [--rig mixamo] [--height-cm N]
  probe   OUT_DIR              (on a built blend) renders face_front.png + vertex projection table for calibration
  fit     CALIB_JSON CHARACTER_JSON OUT_BLEND [--iters 6]   fit face controls to the sheet ratios
  qc      OUT_DIR              renders front / side / 3-4 views of the double (EEVEE)
"""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
stage = argv[0] if argv else "build"
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
from bl_ext.blender_org.mpfb.services import HumanService, TargetService, AssetService, LocationService
from bl_ext.blender_org.mpfb.services.faceservice import FaceService

# sheet ratio -> (MPFB control target base name, l/r pair?)   control value v>0 -> "-incr"/"-out" target, v<0 -> "-decr"/"-in"
CONTROLS = {
    "face_h_over_w": [("head-scale-vert-incr", "head-scale-vert-decr")],
    "jaw_w":         [("chin-width-incr", "chin-width-decr")],
    "eye_inner_gap": [("l-eye-trans-out", "l-eye-trans-in"), ("r-eye-trans-out", "r-eye-trans-in")],
    "eye_w":         [("l-eye-scale-incr", "l-eye-scale-decr"), ("r-eye-scale-incr", "r-eye-scale-decr")],
    "nose_w":        [("nose-scale-horiz-incr", "nose-scale-horiz-decr")],
    "nose_len":      [("nose-scale-vert-incr", "nose-scale-vert-decr")],
    "mouth_w":       [("mouth-scale-horiz-incr", "mouth-scale-horiz-decr")],
    "lips_h":        [("mouth-scale-vert-incr", "mouth-scale-vert-decr")],
}
# landmark ids (MediaPipe topology) needed to measure the ratios on the mesh - same pairs as charsheet.py
LM = dict(top=10, chin=152, cheek_r=234, cheek_l=454, jaw_r=172, jaw_l=397, eye_r_out=33, eye_r_in=133,
          eye_l_in=362, eye_l_out=263, nose_bridge=6, subnasale=2, alar_r=129, alar_l=358, mouth_r=61, mouth_l=291,
          lip_top=0, lip_bot=17, brow_r=105, brow_l=334)


def basemesh():
    return next(o for o in bpy.data.objects if o.type == "MESH" and o.get("mpfb_is_basemesh", o.name.lower().startswith("human")) and o.data.shape_keys)


def find_basemesh():
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.shape_keys and any(k.name.startswith("$md") or "macro" in k.name for k in o.data.shape_keys.key_blocks):
            return o
    cands = [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys]
    return max(cands, key=lambda o: len(o.data.vertices))


def mixed_coords(ob):
    """vertex positions with all shape keys mixed (pre-modifier, stable indices), object space"""
    kb = ob.data.shape_keys.key_blocks; n = len(ob.data.vertices)
    base = np.empty(n * 3, np.float32); kb[0].data.foreach_get("co", base); base = base.reshape(n, 3)
    out = base.copy()
    for k in kb[1:]:
        if abs(k.value) < 1e-6 or k.mute: continue
        c = np.empty(n * 3, np.float32); k.data.foreach_get("co", c)
        out += k.value * (c.reshape(n, 3) - base)
    return out


def skin_colour(mhmat):
    """median colour of the skin texture's painted area (sRGB 0..255). Blender's pixels of an 8-bit image are the
    stored sRGB values, so no conversion; the black unused UV area is excluded."""
    d = os.path.dirname(mhmat); tex = None
    for line in open(mhmat, encoding="utf-8", errors="ignore"):
        if line.lower().startswith("diffusetexture"):
            tex = os.path.join(d, os.path.basename(line.split(None, 1)[1].strip())); break
    if not tex or not os.path.exists(tex): return None
    img = bpy.data.images.load(tex); img.scale(64, 64)
    px = np.array(img.pixels[:]).reshape(-1, 4)[:, :3]; bpy.data.images.remove(img)
    px = px[px.mean(1) > 0.15]
    return np.median(px, 0) * 255 if len(px) else None


def pick_skin(char, gender, age):
    want = char.get("palette", {}).get("face_skin") or char.get("palette", {}).get("body_skin")
    skins = [str(p) for p in AssetService.list_mhmat_assets("skins")]
    g = "female" if gender < 0.5 else "male"
    a = "young" if age < 35 else ("middleage" if age < 60 else "old")
    pool = [s for s in skins if f"_{g}" in os.path.basename(s) and os.path.basename(s).startswith(a) and "special" not in s] or skins
    if not want: return pool[0], None
    t = np.array([int(want[0]["hex"][i:i + 2], 16) for i in (1, 3, 5)], float)
    scored = []
    for s in pool:
        c = skin_colour(s)
        if c is not None: scored.append((float(np.linalg.norm(c - t)), s))
    d, s = min(scored)
    return s, round(d, 1)


def age_macro(years):  # MakeHuman: 0 -> 1 y, 0.1875 -> 11 y, 0.5 -> 25 y, 1 -> 90 y
    if years <= 11: return max(0, (years - 1) / 10 * 0.1875)
    if years <= 25: return 0.1875 + (years - 11) / 14 * 0.3125
    return min(1.0, 0.5 + (years - 25) / 65 * 0.5)


def stage_build():
    char_json, out = argv[1], argv[2]
    C = json.load(open(char_json, encoding="utf-8"))
    gender, age = float(opt("--gender", 0.5)), float(opt("--age", 30))
    race = {"asian": 0.34, "caucasian": 0.33, "african": 0.33}
    if opt("--race"):
        race = {k: float(v) for k, v in (p.split("=") for p in opt("--race").split(","))}
    skin = opt("--skin", "auto")
    skin_path, dist = pick_skin(C, gender, age) if skin == "auto" else (AssetService.find_asset_absolute_path(skin, "skins"), None)
    hair = opt("--hair", "short02")
    hi = HumanService._create_default_human_info_dict()
    hi["name"] = C["name"]
    hi["phenotype"].update({"gender": gender, "age": age_macro(age), "muscle": float(opt("--muscle", 0.5)),
                            "weight": float(opt("--weight", 0.5)), "race": race})
    hi["rig"] = opt("--rig", "mixamo")
    hi["eyes"] = "high-poly/high-poly.mhclo"; hi["eyebrows"] = "eyebrow001/eyebrow001.mhclo"
    hi["eyelashes"] = "eyelashes01/eyelashes01.mhclo"; hi["teeth"] = "teeth_base/teeth_base.mhclo"; hi["tongue"] = "tongue01/tongue01.mhclo"
    hi["hair"] = "" if hair == "none" else f"{hair}/{hair}.mhclo"
    rel = os.path.join(os.path.basename(os.path.dirname(skin_path)), os.path.basename(skin_path)).replace(os.sep, "/") if skin_path else ""
    hi["skin_mhmat"] = rel   # MPFB resolves a relative fragment under its skins roots; hi["skin_material_type"] = "ENHANCED_SSS"
    hi["alternative_materials"] = {}
    for o in list(bpy.data.objects):          # clear the start-up scene (cube, camera, light)
        bpy.data.objects.remove(o, do_unlink=True)
    st = HumanService.get_default_deserialization_settings()
    bm = HumanService.deserialize_from_dict(hi, st)
    # true height: measured BEFORE clothes (MPFB masks the body under clothes), uniform scale on the rig (parent)
    rig = bm.parent
    dg = bpy.context.evaluated_depsgraph_get()
    ev = bm.evaluated_get(dg); me = ev.to_mesh(); zs = [(ev.matrix_world @ v.co).z for v in me.vertices]; ev.to_mesh_clear()
    h_now = max(zs) - min(zs)
    h_cm = float(opt("--height-cm", 0) or C.get("height_cm") or 0)
    if h_cm and rig:
        s = (h_cm / 100.0) / h_now; rig.scale = tuple(v * s for v in rig.scale)
    # always dressed (CC0 MakeHuman system assets); --clothes "a,b" overrides, "none" only for proportion checks
    cl = opt("--clothes", "female_casualsuit01,shoes01" if gender < 0.5 else "male_casualsuit01,shoes01")
    dressed = []
    if cl != "none":
        for c in cl.split(","):
            pth = AssetService.find_asset_absolute_path(f"{c}/{c}.mhclo", "clothes")
            if pth:
                HumanService.add_mhclo_asset(pth, bm, asset_type="Clothes", material_type="MAKESKIN"); dressed.append(c)
            else:
                print("clothes not found:", c)
    skin_err = None
    if skin_path and not bm.data.materials:
        try:
            HumanService.set_character_skin(skin_path, bm, skin_type="ENHANCED_SSS", material_instances=False)
        except Exception as e:
            skin_err = repr(e)
            try:
                HumanService.set_character_skin(skin_path, bm, skin_type="MAKESKIN", material_instances=False)
            except Exception as e2:
                skin_err += " | makeskin: " + repr(e2)
    bm["mpfb_is_basemesh"] = True
    for o in bpy.data.objects:
        if hair != "none" and o.name.endswith("." + hair):
            o["is_hair"] = True
    try:
        FaceService.load_targets(bm, load_microsoft_visemes=True, load_meta_visemes=False, load_arkit_faceunits=True)
        face_ok = True
    except Exception as e:
        print("face units not loaded:", e); face_ok = False
    keys = [k.name for k in bm.data.shape_keys.key_blocks]
    arkit = [k for k in keys if k[:1].islower() and k in ("jawOpen", "eyeBlinkLeft", "mouthSmileLeft", "browInnerUp")]
    info = {"basemesh": bm.name, "rig": rig.name if rig else None, "skin": os.path.basename(skin_path or ""), "skin_colour_distance": dist,
            "height_before_m": round(h_now, 3), "height_target_cm": h_cm or None, "rig_scale": round(rig.scale[0], 4) if rig else None, "face_units_loaded": face_ok,
            "arkit_sample_keys_found": arkit, "n_shape_keys": len(keys),
            "body_materials": [m.name for m in bm.data.materials if m], "skin_error": skin_err, "clothes": dressed}
    bpy.context.scene["double_info"] = json.dumps(info)
    bpy.context.scene.render.fps = 30
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    print("BUILD", json.dumps(info))


def face_camera(bm, out_png, res=1024):
    """front camera on the head (long lens like the photo guide), returns camera object"""
    co = mixed_coords(bm); W = np.array(bm.matrix_world)
    wc = (np.c_[co, np.ones(len(co))] @ W.T)[:, :3]
    top = wc[:, 2].max(); head = wc[wc[:, 2] > top - 0.28]
    cx, cz = head[:, 0].mean(), top - 0.12
    cam_d = bpy.data.cameras.new("FACECAM"); cam_d.lens = 200; cam_d.sensor_width = 36
    cam = bpy.data.objects.new("FACECAM", cam_d); bpy.context.scene.collection.objects.link(cam)
    dist = 0.30 / (36 / 200)            # frame ~0.30 m wide
    cam.location = (cx, wc[:, 1].min() - dist, cz); cam.rotation_euler = (math.radians(90), 0, 0)
    sc = bpy.context.scene; sc.camera = cam
    sc.render.resolution_x = sc.render.resolution_y = res; sc.render.film_transparent = False
    sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE_NEXT"
    if not sc.world: sc.world = bpy.data.worlds.new("W")
    sc.world.use_nodes = True; bg = sc.world.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value = (0.6, 0.6, 0.62, 1); bg.inputs[1].default_value = 1.0
    if not any(o.type == "LIGHT" for o in bpy.data.objects):
        for nm, loc, en in (("KEY", (0.6, -2.0, 1.9), 70), ("FILL", (-0.8, -1.6, 1.7), 30)):
            ld = bpy.data.lights.new(nm, "AREA"); ld.energy = en; ld.size = 1.5
            lo = bpy.data.objects.new(nm, ld); lo.location = loc; sc.collection.objects.link(lo)
            lo.rotation_euler = (Vector((cx, 0, cz)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    return cam, wc


def stage_probe():
    out = argv[1]; os.makedirs(out, exist_ok=True)
    bm = find_basemesh()
    for o in bpy.data.objects:          # calibration needs the whole face visible
        if o.get("is_hair"): o.hide_render = True
    cam, wc = face_camera(bm, os.path.join(out, "face_front.png"))
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    # front-facing vertices only: normals of the basis mesh pointing to -Y
    bm.data.calc_normals_split() if hasattr(bm.data, "calc_normals_split") else None
    n = np.empty(len(bm.data.vertices) * 3, np.float32); bm.data.vertices.foreach_get("normal", n); n = n.reshape(-1, 3)
    head_z = wc[:, 2].max() - 0.30
    rows = []
    for i in np.nonzero((wc[:, 2] > head_z) & (n[:, 1] < -0.15))[0]:
        p = world_to_camera_view(sc, cam, Vector(wc[i]))
        if 0 <= p.x <= 1 and 0 <= p.y <= 1:
            rows.append([int(i), float(p.x), float(1 - p.y), float(p.z)])
    json.dump({"res": sc.render.resolution_x, "verts": rows}, open(os.path.join(out, "probe.json"), "w"))
    print("PROBE", len(rows), "front vertices")


def ratios(co):
    P = {k: co[v] for k, v in CAL.items()}
    d = lambda a, b: float(np.linalg.norm(P[a][[0, 2]] - P[b][[0, 2]]))   # front projection (x, z)
    FW, FH = d("cheek_r", "cheek_l"), d("top", "chin")
    return {"face_h_over_w": FH / FW, "jaw_w": d("jaw_r", "jaw_l") / FW, "eye_outer_span": d("eye_r_out", "eye_l_out") / FW,
            "eye_inner_gap": d("eye_r_in", "eye_l_in") / FW, "eye_w": (d("eye_r_out", "eye_r_in") + d("eye_l_in", "eye_l_out")) / 2 / FW,
            "nose_w": d("alar_r", "alar_l") / FW, "nose_len": d("nose_bridge", "subnasale") / FH, "mouth_w": d("mouth_r", "mouth_l") / FW,
            "lips_h": d("lip_top", "lip_bot") / FH, "brow_to_chin": ((d("brow_r", "chin") + d("brow_l", "chin")) / 2) / FH}


def stage_fit():
    global CAL
    calib, char_json, out = argv[1], argv[2], argv[3]
    CAL = {k: int(v) for k, v in json.load(open(calib))["vertex_of"].items()}
    C = json.load(open(char_json, encoding="utf-8"))
    target = {k: v["mean"] for k, v in C["face_ratios"].items()}
    neutral = C.get("face_ratios_neutral") or {}
    skipped = []
    for k in ("mouth_w", "lips_h"):          # expression-dependent: only from neutral photos
        if k in neutral: target[k] = neutral[k]["mean"]
        else: target.pop(k, None); skipped.append(k)
    bm = find_basemesh()
    # load control targets at 0
    for pairs in CONTROLS.values():
        for pos, neg in pairs:
            for t in (pos, neg):
                if t not in bm.data.shape_keys.key_blocks:
                    TargetService.load_target(bm, TargetService.target_full_path(t), weight=0.0, name=t)
    val = {k: 0.0 for k in CONTROLS}

    def apply(k, v):
        for pos, neg in CONTROLS[k]:
            bm.data.shape_keys.key_blocks[pos].value = max(0.0, v)
            bm.data.shape_keys.key_blocks[neg].value = max(0.0, -v)
    before = ratios(mixed_coords(bm))
    for it in range(int(opt("--iters", 6))):
        for k in CONTROLS:
            if k not in target: continue
            r0 = ratios(mixed_coords(bm))[k]
            apply(k, val[k] + 0.1); r1 = ratios(mixed_coords(bm))[k]; apply(k, val[k])
            g = (r1 - r0) / 0.1
            if abs(g) < 1e-5: continue
            step = (target[k] - r0) / g
            val[k] = float(np.clip(val[k] + 0.8 * step, -1.0, 1.0)); apply(k, val[k])
    after = ratios(mixed_coords(bm))
    rep = {k: {"sheet": round(target[k], 4), "before": round(before[k], 4), "after": round(after[k], 4),
               "err_pct": round(100 * abs(after[k] - target[k]) / target[k], 2), "control": round(val.get(k, 0), 3)}
           for k in target if k in after}
    rep["_skipped_no_neutral_photo"] = skipped
    bpy.context.scene["face_fit"] = json.dumps(rep)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    print("FIT", json.dumps(rep))


def stage_qc():
    out = argv[1]; os.makedirs(out, exist_ok=True)
    bm = find_basemesh()
    cam, wc = face_camera(bm, os.path.join(out, "qc_face_front.png"))
    sc = bpy.context.scene; H = wc[:, 2].max() - wc[:, 2].min()
    cd = bpy.data.cameras.new("BODYCAM"); cd.type = "ORTHO"; cd.ortho_scale = H * 1.1
    bc = bpy.data.objects.new("BODYCAM", cd); sc.collection.objects.link(bc); sc.camera = bc
    sc.render.resolution_x, sc.render.resolution_y = 700, 1100
    for nm, loc, rot in (("front", (0, -8, H / 2), (90, 0, 0)), ("side", (8, 0, H / 2), (90, 0, 90)), ("3q", (5.6, -5.6, H / 2), (90, 0, 45))):
        bc.location = loc; bc.rotation_euler = tuple(math.radians(r) for r in rot)
        sc.render.filepath = os.path.join(out, f"qc_body_{nm}.png"); bpy.ops.render.render(write_still=True)
    print("QC rendered to", out)


{"build": stage_build, "probe": stage_probe, "fit": stage_fit, "qc": stage_qc}[stage]()
