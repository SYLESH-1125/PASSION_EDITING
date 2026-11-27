"""Blender: bake capture.json (from capture.py) into the scene.

1. BODY: 33 animated empties "MP_<name>" (metric, hips-centred, converted to Blender Z-up, facing -Y) - the
   retarget targets. Constrain the character rig to them (Damped Track / IK per limb) or use the blender-animation
   skill's retarget; then bake to keyframes.
2. FACE: every ARKit blendshape name found as a shape key on the target mesh is keyframed per frame
   (MPFB / ARKit-named faces; see the blender-facial-shapekeys skill to create the 52 keys). Head yaw/pitch/roll go
   to the custom properties "head_yaw/pitch/roll" on the empty MP_head for a driver or bone constraint.

run: blender -b FILE.blend -P blender_capture.py -- CAPTURE_JSON [--mesh HeadMesh] [--rig Armature] [--bake 1]
                                                   [--no-retarget 1] [--start 1] [--save OUT.blend]
   default: finds the MPFB basemesh (has jawOpen) and the armature, binds Mixamo bones to the capture targets
"""
import bpy, json, math, sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
cap = json.load(open(argv[0]))
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
mesh_name, start, save = opt("--mesh"), int(opt("--start", 1)), opt("--save")
if mesh_name is None:   # MPFB basemesh = the mesh carrying ARKit shape keys
    mesh_name = next((o.name for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys
                      and "jawOpen" in o.data.shape_keys.key_blocks), None)
NAMES = ["nose", "eye_inner_l", "eye_l", "eye_outer_l", "eye_inner_r", "eye_r", "eye_outer_r", "ear_l", "ear_r",
         "mouth_l", "mouth_r", "shoulder_l", "shoulder_r", "elbow_l", "elbow_r", "wrist_l", "wrist_r", "pinky_l",
         "pinky_r", "index_l", "index_r", "thumb_l", "thumb_r", "hip_l", "hip_r", "knee_l", "knee_r", "ankle_l",
         "ankle_r", "heel_l", "heel_r", "foot_index_l", "foot_index_r"]   # MediaPipe order (l/r = subject's)
scn = bpy.context.scene
scn.render.fps = cap["fps"]; scn.frame_start = start; scn.frame_end = start + cap["frames"] - 1
col = bpy.data.collections.get("Capture") or bpy.data.collections.new("Capture")
if col.name not in scn.collection.children:
    scn.collection.children.link(col)
emp = []
for n in NAMES:
    e = bpy.data.objects.get("MP_" + n) or bpy.data.objects.new("MP_" + n, None)
    e.empty_display_type = "SPHERE"; e.empty_display_size = 0.03
    if e.name not in col.objects: col.objects.link(e)
    emp.append(e)
head = bpy.data.objects.get("MP_head") or bpy.data.objects.new("MP_head", None)
if head.name not in col.objects: col.objects.link(head)

# MediaPipe world: x right (image), y DOWN, z towards camera(-)/away; metres, hips centre origin.
# Blender: X right, Z up, character faces -Y (towards a front camera at -Y)  ->  (x, y, z)_mp -> (x, z_mp, -y_mp)
hip_z = None
for k, frame in enumerate(cap["body"]):
    if frame is None: continue
    f = start + k
    pts = [(p[0], p[2], -p[1]) for p in frame]
    if hip_z is None:   # put the lowest foot point of the first frame on the floor
        hip_z = -min(pts[i][2] for i in (27, 28, 29, 30, 31, 32))
    for e, (x, y, z) in zip(emp, pts):
        e.location = (x, y, z + hip_z); e.keyframe_insert("location", frame=f)

# helper targets: hip / shoulder midpoints and a head-top point
for k, frame in enumerate(cap["body"]):
    if frame is None: continue
    f = start + k
    P = [(p[0], p[2], -p[1] + hip_z) for p in frame]
    hm = [(P[23][i] + P[24][i]) / 2 for i in range(3)]; sm = [(P[11][i] + P[12][i]) / 2 for i in range(3)]
    em = [(P[7][i] + P[8][i]) / 2 for i in range(3)]
    up = [em[i] - sm[i] for i in range(3)]; n = math.sqrt(sum(x * x for x in up)) or 1
    sp = [sm[i] - hm[i] for i in range(3)]; ns = math.sqrt(sum(x * x for x in sp)) or 1
    # direction-only aim targets 3 m out: proportions of performer vs character no longer matter
    for name, loc in (("MP_hip_mid", hm), ("MP_shoulder_mid", sm),
                      ("MP_head_top", [em[i] + up[i] / n * 0.12 for i in range(3)]),
                      ("MP_spine_aim", [hm[i] + sp[i] / ns * 3.0 for i in range(3)]),
                      ("MP_head_aim", [sm[i] + up[i] / n * 3.0 for i in range(3)])):
        e = bpy.data.objects.get(name) or bpy.data.objects.new(name, None)
        if e.name not in col.objects: col.objects.link(e)
        e.empty_display_type = "CUBE"; e.empty_display_size = 0.04
        e.location = loc; e.keyframe_insert("location", frame=f)

rig_name = opt("--rig")
rig = bpy.data.objects.get(rig_name) if rig_name else next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
AIM = {  # Mixamo bone -> target it points at (character's Left = MediaPipe subject left)
    "mixamorig:Spine": "MP_spine_aim", "mixamorig:Spine1": "MP_spine_aim", "mixamorig:Spine2": "MP_spine_aim",
    "mixamorig:Neck": "MP_head_aim", "mixamorig:Head": "MP_head_aim",
    "mixamorig:LeftArm": "MP_elbow_l", "mixamorig:LeftForeArm": "MP_wrist_l", "mixamorig:LeftHand": "MP_index_l",
    "mixamorig:RightArm": "MP_elbow_r", "mixamorig:RightForeArm": "MP_wrist_r", "mixamorig:RightHand": "MP_index_r",
    "mixamorig:LeftUpLeg": "MP_knee_l", "mixamorig:LeftLeg": "MP_ankle_l", "mixamorig:LeftFoot": "MP_foot_index_l",
    "mixamorig:RightUpLeg": "MP_knee_r", "mixamorig:RightLeg": "MP_ankle_r", "mixamorig:RightFoot": "MP_foot_index_r"}
bound = []
if rig and opt("--no-retarget") is None:
    pb = rig.pose.bones
    names = {b.name.split(":")[-1].lower(): b.name for b in pb}
    def bone(n):
        return pb.get(n) or pb.get(names.get(n.split(":")[-1].lower(), ""))
    hips = bone("mixamorig:Hips")
    if hips:
        # hips follow the performer's MOVEMENT from the first frame, scaled by leg-length ratio (not their absolute height)
        rest = rig.matrix_world @ rig.data.bones[hips.name].head_local
        lu, ll = bone("mixamorig:LeftUpLeg"), bone("mixamorig:LeftLeg")
        char_leg = ((rig.matrix_world @ rig.data.bones[lu.name].tail_local) - (rig.matrix_world @ rig.data.bones[lu.name].head_local)).length +                    ((rig.matrix_world @ rig.data.bones[ll.name].tail_local) - (rig.matrix_world @ rig.data.bones[ll.name].head_local)).length
        f0 = next(k for k, fr in enumerate(cap["body"]) if fr)
        P0 = cap["body"][f0]
        dist = lambda a, b: math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))
        perf_leg = (dist(P0[23], P0[25]) + dist(P0[25], P0[27]) + dist(P0[24], P0[26]) + dist(P0[26], P0[28])) / 2
        ratio = char_leg / max(perf_leg, 1e-3)
        hm0 = None
        drv = bpy.data.objects.get("MP_hip_drive") or bpy.data.objects.new("MP_hip_drive", None)
        if drv.name not in col.objects: col.objects.link(drv)
        for k, frame in enumerate(cap["body"]):
            if frame is None: continue
            P = [(p[0], p[2], -p[1]) for p in frame]
            hm = [(P[23][i] + P[24][i]) / 2 for i in range(3)]
            if hm0 is None: hm0 = hm
            drv.location = tuple(rest[i] + (hm[i] - hm0[i]) * ratio for i in range(3)); drv.keyframe_insert("location", frame=start + k)
        print(f"hips: leg ratio character/performer = {ratio:.3f}")
        c = hips.constraints.new("COPY_LOCATION"); c.target = drv; c.name = "MP_loc"
        c = hips.constraints.new("DAMPED_TRACK"); c.target = bpy.data.objects["MP_spine_aim"]; c.name = "MP_aim"
        bound.append(hips.name)
    for bn, tgt in AIM.items():
        b = bone(bn)
        if b is None: continue
        c = b.constraints.new("DAMPED_TRACK"); c.target = bpy.data.objects[tgt]; c.name = "MP_aim"; bound.append(b.name)
    if opt("--bake"):
        bpy.context.view_layer.objects.active = rig; rig.select_set(True)
        bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.select_all(action="SELECT")
        bpy.ops.nla.bake(frame_start=scn.frame_start, frame_end=scn.frame_end, only_selected=True, visual_keying=True,
                         clear_constraints=True, bake_types={"POSE"})
        bpy.ops.object.mode_set(mode="OBJECT")
print("retarget bones bound:", len(bound), "rig:", rig.name if rig else None)

mesh = bpy.data.objects.get(mesh_name) if mesh_name else None
keys = mesh.data.shape_keys.key_blocks if mesh and mesh.data.shape_keys else {}
hit = set()
for k, d in enumerate(cap["face"]):
    if d is None: continue
    f = start + k
    for name, v in d.items():
        if name in ("yaw", "pitch", "roll"):
            head["head_" + name] = math.radians(v); head.keyframe_insert(f'["head_{name}"]', frame=f)
        elif name in keys:
            keys[name].value = v; keys[name].keyframe_insert("value", frame=f); hit.add(name)
print(f"baked {cap['frames']} frames; body empties {len(emp)}; shape keys driven {len(hit)}/{len(cap['blendshape_names']) - 3}")
if mesh is not None and len(hit) < 10:
    print("WARNING: few ARKit shape keys on", mesh_name, "- create them first (blender-facial-shapekeys)")
if save:
    bpy.ops.wm.save_as_mainfile(filepath=save)
