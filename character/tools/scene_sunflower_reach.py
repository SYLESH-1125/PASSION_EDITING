"""Blender: the Vizhi Veekura sunflower hand-reach shot (original shot #35, 235.625-251.292 s) as a template scene.

Measured on the original (24 fps, 3:2 1620x1080):
  length 376 frames (15.67 s); camera locked off at flower-head height (bg motion 0 px/f, fg flowers drift 1.6 px/f
  from wind); horizon at ~38 % from top with a treeline band; woman at x~22 %, man at x~62 % of frame width, both
  side-on, everything below the waist hidden by sunflowers; out-of-focus flower heads fill the bottom ~35 %;
  hands meet at +8.3 s (frame 199 of 376, 53 %), then they hold and sway to the end.
Measured on the UE5 breakdown recreation: same locked camera, light rain, hands meet at the end, character pairs
swapped by hard cuts with identical animation + camera.

run: blender -b -P scene_sunflower_reach.py -- A.blend B.blend OUT.blend [--meet-frame 199] [--frames 376]
     A = left character (double.blend from blender_double.py), B = right character.
Then render with blender_render.py (--res 1620x1080, 24 fps is set here) or the frames written by --test.
"""
import bpy, math, os, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
A, B, OUT = argv[0], argv[1], argv[2]
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
FR = int(opt("--frames", 376)); MEET = int(opt("--meet-frame", 199))
random.seed(7)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = FR
sc.render.resolution_x, sc.render.resolution_y = 1620, 1080
sc.render.engine = "CYCLES"
try:
    cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "ONEAPI"; cp.get_devices()
    for d in cp.devices: d.use = True
    sc.cycles.device = "GPU"
except Exception as e:
    print("GPU not available, CPU render:", e)
sc.cycles.samples = int(opt("--samples", 128)); sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 8


# ---------------- sunflowers: procedural asset collection (4 variants) ----------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sunflower_asset
SFCOL = sunflower_asset.build_sunflowers("SUNFLOWERS")
for o in SFCOL.objects: o.hide_render = False
HDRI = opt("--hdri", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engines", "hdri", "kloofendal_overcast_puresky_4k.hdr"))   # pure sky: nothing below the horizon, our own treeline in front


def mat(name, rgb, rough=0.6, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough
    return m


# ---------------- field: geometry nodes scatter with per-flower wind ----------------
bpy.ops.mesh.primitive_plane_add(size=1); ground = bpy.context.active_object; ground.name = "FIELD"
ground.scale = (46, 50, 1); ground.location = (0, 22, 0)   # near field (instanced); far field = carpet plane
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)   # GN instances inherit object scale
ground.data.materials.append(mat("soil", (0.10, 0.12, 0.05), 0.95))
ng = bpy.data.node_groups.new("SunflowerField", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
N = ng.nodes; Lk = ng.links.new
gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.distribute_method = "POISSON"
dist.inputs["Distance Min"].default_value = 0.24; dist.inputs["Density Max"].default_value = 9.0   # irregular: smaller min distance, lower max density
ci = N.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = SFCOL
ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
rpick = N.new("FunctionNodeRandomValue"); rpick.data_type = "INT"
inst = N.new("GeometryNodeInstanceOnPoints")
def sock(coll, name, typ):
    return next(x for x in coll if x.name == name and x.type == typ)
rnd_s = N.new("FunctionNodeRandomValue"); rnd_s.data_type = "FLOAT"
sock(rnd_s.inputs, "Min", "VALUE").default_value = 0.66; sock(rnd_s.inputs, "Max", "VALUE").default_value = 0.92   # heads ~0.75-1.1 m: below the waist line of the couple   # real-size asset: heads ~0.9-1.25 m = waist height
rnd_r = N.new("FunctionNodeRandomValue"); rnd_r.data_type = "FLOAT_VECTOR"
sock(rnd_r.inputs, "Min", "VECTOR").default_value = (-0.30, -0.18, -0.85)   # heads mostly face the camera (-Y)
sock(rnd_r.inputs, "Max", "VECTOR").default_value = (0.25, 0.18, 0.85)
rot = N.new("GeometryNodeRotateInstances")
pos = N.new("GeometryNodeInputPosition"); t = N.new("GeometryNodeInputSceneTime")
comb = N.new("ShaderNodeVectorMath"); comb.operation = "ADD"
sc4 = N.new("ShaderNodeCombineXYZ")
noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.35
mult = N.new("ShaderNodeVectorMath"); mult.operation = "SCALE"; sock(mult.inputs, "Scale", "VALUE").default_value = 0.10
sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0.5, 0.5, 0.5)
Lk(gi.outputs[0], dist.inputs["Mesh"]); Lk(dist.outputs["Points"], inst.inputs["Points"])
Lk(ci.outputs[0], inst.inputs["Instance"]); inst.inputs["Pick Instance"].default_value = True
sock(rpick.inputs, "Min", "INT").default_value = 0; sock(rpick.inputs, "Max", "INT").default_value = 3
Lk(sock(rpick.outputs, "Value", "INT"), inst.inputs["Instance Index"]); Lk(sock(rnd_s.outputs, "Value", "VALUE"), inst.inputs["Scale"]); Lk(sock(rnd_r.outputs, "Value", "VECTOR"), inst.inputs["Rotation"])
# wind: noise sampled at position + (time*0.6, 0, 0) -> small rotation per flower, gusts travel across the field
Lk(t.outputs["Seconds"], sc4.inputs["X"]); Lk(pos.outputs[0], comb.inputs[0]); Lk(sc4.outputs[0], comb.inputs[1])
Lk(comb.outputs[0], noise.inputs["Vector"]); Lk(noise.outputs["Color"], sub.inputs[0]); Lk(sub.outputs[0], mult.inputs[0])
Lk(inst.outputs["Instances"], rot.inputs["Instances"]); Lk(mult.outputs[0], rot.inputs["Rotation"])
Lk(rot.outputs["Instances"], go.inputs[0])
md = ground.modifiers.new("Sunflowers", "NODES"); md.node_group = ng

# sky: CC0 HDRI (Poly Haven "Belfast Open Field": open field, treeline horizon, soft overcast)
world = bpy.data.worlds.new("Overcast"); sc.world = world; world.use_nodes = True; wn = world.node_tree
env = wn.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.abspath(HDRI))
mapn = wn.nodes.new("ShaderNodeMapping"); tco = wn.nodes.new("ShaderNodeTexCoord")
mapn.inputs["Rotation"].default_value = (0, 0, math.radians(float(opt("--hdri-rot", 95))))
wn.links.new(tco.outputs["Generated"], mapn.inputs["Vector"]); wn.links.new(mapn.outputs[0], env.inputs["Vector"])
wn.links.new(env.outputs["Color"], wn.nodes["Background"].inputs["Color"]); wn.nodes["Background"].inputs["Strength"].default_value = 1.35
# camera sees the sky darker (clouds readable) while the scene keeps its light level
bg2 = wn.nodes.new("ShaderNodeBackground"); bg2.inputs["Strength"].default_value = float(opt("--sky-cam", 1.8))
tint = wn.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs["Factor"].default_value = 1.0
tint.inputs[7].default_value = (0.80, 0.92, 0.84, 1)            # pale mint overcast sky like the reference
SKY_CAM = opt("--sky-hdri", os.path.join(os.path.dirname(os.path.abspath(HDRI)), "kloofendal_48d_partly_cloudy_puresky_4k.hdr"))
if os.path.exists(SKY_CAM):   # textured clouds + a blue break for the camera; light still comes from the overcast HDRI
    env2 = wn.nodes.new("ShaderNodeTexEnvironment"); env2.image = bpy.data.images.load(os.path.abspath(SKY_CAM))
    map2 = wn.nodes.new("ShaderNodeMapping"); map2.inputs["Rotation"].default_value = (0, 0, math.radians(float(opt("--sky-rot", 40))))
    wn.links.new(tco.outputs["Generated"], map2.inputs["Vector"]); wn.links.new(map2.outputs[0], env2.inputs["Vector"])
    wn.links.new(env2.outputs["Color"], tint.inputs[6])
else:
    wn.links.new(env.outputs["Color"], tint.inputs[6])
wn.links.new(tint.outputs[2], bg2.inputs["Color"])
lp = wn.nodes.new("ShaderNodeLightPath"); mixs = wn.nodes.new("ShaderNodeMixShader")
wn.links.new(lp.outputs["Is Camera Ray"], mixs.inputs[0]); wn.links.new(wn.nodes["Background"].outputs[0], mixs.inputs[1]); wn.links.new(bg2.outputs[0], mixs.inputs[2])
wn.links.new(mixs.outputs[0], wn.nodes["World Output"].inputs["Surface"])


# far field: a carpet plane out to the horizon (yellow heads / green leaves at a distance) + instanced treeline
bpy.ops.mesh.primitive_plane_add(size=1); farp = bpy.context.active_object; farp.name = "FAR_FIELD"
farp.scale = (900, 700, 1); farp.location = (0, 47 + 350, 1.0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
fm = bpy.data.materials.new("far_carpet"); fm.use_nodes = True; fnt = fm.node_tree; fp = fnt.nodes["Principled BSDF"]
vor = fnt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 2600
nz = fnt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60
rmp = fnt.nodes.new("ShaderNodeValToRGB"); rmp.color_ramp.elements[0].position = 0.28; rmp.color_ramp.elements[0].color = (0.55, 0.26, 0.003, 1)
rmp.color_ramp.elements[1].position = 0.55; rmp.color_ramp.elements[1].color = (0.02, 0.05, 0.012, 1)
mx = fnt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = 0.6
fnt.links.new(vor.outputs["Distance"], mx.inputs[0]); fnt.links.new(nz.outputs["Fac"], mx.inputs[2]); fnt.links.new(mx.outputs[0], rmp.inputs[0])
fnt.links.new(rmp.outputs[0], fp.inputs["Base Color"]); fp.inputs["Roughness"].default_value = 1.0
if "Specular IOR Level" in fp.inputs: fp.inputs["Specular IOR Level"].default_value = 0.0   # matte: no sky reflection strip
farp.data.materials.append(fm)
import bmesh as _bm
tree_me = bpy.data.meshes.new("tree_clumps"); tb = _bm.new(); M = __import__("mathutils").Matrix
_bm.ops.create_cone(tb, cap_ends=True, segments=6, radius1=0.35, radius2=0.2, depth=2.0, matrix=M.Translation((0, 0, 1.0)))
for k in range(24):   # crown = many small leaf clumps in a tall ellipsoid
    r = random.uniform(0.9, 1.7); a_ = random.uniform(0, 6.283); rr = random.uniform(0, 1) ** 0.5
    _bm.ops.create_icosphere(tb, subdivisions=2, radius=r, matrix=M.Translation((math.cos(a_) * rr * 3.4, math.sin(a_) * rr * 3.4, random.uniform(1.6, 10.5))))
tb.to_mesh(tree_me); tb.free()
tree = bpy.data.objects.new("TREE_SRC", tree_me); sc.collection.objects.link(tree)
for pl in tree_me.polygons: pl.use_smooth = True
tm = bpy.data.materials.new("treeline"); tm.use_nodes = True; tnt = tm.node_tree; tp = tnt.nodes["Principled BSDF"]
oinf = tnt.nodes.new("ShaderNodeObjectInfo"); tvar = tnt.nodes.new("ShaderNodeValToRGB")
tvar.color_ramp.elements[0].color = (0.020, 0.040, 0.022, 1); tvar.color_ramp.elements[1].color = (0.045, 0.070, 0.040, 1)
tnt.links.new(oinf.outputs["Random"], tvar.inputs[0]); tnt.links.new(tvar.outputs[0], tp.inputs["Base Color"])
leafn = tnt.nodes.new("ShaderNodeTexVoronoi"); leafn.inputs["Scale"].default_value = 6.0
tbump = tnt.nodes.new("ShaderNodeBump"); tbump.inputs["Strength"].default_value = 0.9
tnt.links.new(leafn.outputs["Distance"], tbump.inputs["Height"]); tnt.links.new(tbump.outputs[0], tp.inputs["Normal"])
tp.inputs["Roughness"].default_value = 0.95
if "Specular IOR Level" in tp.inputs: tp.inputs["Specular IOR Level"].default_value = 0.15
tree_me.materials.append(tm)
for i in range(600):
    t = tree.copy(); sc.collection.objects.link(t)
    t.location = (-520 + (i % 200) * 5.2 + random.uniform(-2, 2), 225 + 18 * (i // 200) + random.uniform(-6, 6), 0.0)   # 3 tight rows = continuous wall
    sfac = random.uniform(0.75, 1.25); t.scale = (sfac * random.uniform(0.9, 1.3), sfac, sfac * random.uniform(0.85, 1.25)); t.rotation_euler = (0, 0, random.uniform(0, 6.28))
tree.hide_render = True; tree.hide_viewport = True


# ---------------- characters ----------------
def append_character(path, name_tag):
    with bpy.data.libraries.load(path, link=False) as (src_d, dst_d):
        dst_d.objects = [n for n in src_d.objects]
    objs = [o for o in dst_d.objects if o is not None]
    col = bpy.data.collections.new(name_tag); sc.collection.children.link(col)
    for o in objs:
        if o.name.startswith(("FACECAM", "BODYCAM", "SHOTCAM", "RENDERCAM", "KEY", "FILL", "RIM", "MP_", "Cube", "Camera", "Light")):
            continue
        col.objects.link(o)
    rig = next(o for o in objs if o.type == "ARMATURE")
    return rig


rigA = append_character(A, "CHAR_A"); rigB = append_character(B, "CHAR_B")
# blocking (metres): camera at y=0 looking +Y; characters ~9 m out, 2.6 m apart, side-on, facing each other
startA, endA = Vector((-1.55, 9.0, 0.10)), Vector((-0.95, 9.0, 0.10))   # on a furrow ridge: sits higher in the flowers (measured framing)
startB, endB = Vector((0.95, 9.0, 0.10)), Vector((0.35, 9.0, 0.10))   # 1.3 m apart at the meet (measured)
rigA.rotation_euler = (0, 0, math.radians(90))     # faces +X (towards B)
rigB.rotation_euler = (0, 0, math.radians(-90))    # faces -X
for rig, s, e in ((rigA, startA, endA), (rigB, startB, endB)):
    rig.location = s; rig.keyframe_insert("location", frame=1)
    rig.location = e; rig.keyframe_insert("location", frame=MEET)
    rig.location = e + (e - s) * 0.12; rig.keyframe_insert("location", frame=FR)


def hand_ik(rig, side, meet_pt, start_off):
    """IK on the reaching arm; the hand target travels from the hip to the meeting point (arrives at MEET)."""
    pb = rig.pose.bones
    fore = pb.get(f"mixamorig:{side}ForeArm"); hand = pb.get(f"mixamorig:{side}Hand")
    if fore is None: return None
    tgt = bpy.data.objects.new(f"HAND_{rig.name}_{side}", None); sc.collection.objects.link(tgt); tgt.empty_display_size = 0.05
    hand_rest = rig.matrix_world @ rig.data.bones[hand.name].head_local
    c = fore.constraints.new("IK"); c.target = tgt; c.chain_count = 2; c.use_tail = True
    tgt.location = hand_rest + start_off; tgt.keyframe_insert("location", frame=1)
    mid = (hand_rest + meet_pt) / 2 + Vector((0, 0, 0.25))
    tgt.location = mid; tgt.keyframe_insert("location", frame=int(MEET * 0.55))
    tgt.location = meet_pt; tgt.keyframe_insert("location", frame=MEET)
    # hold + gentle sway after the meet (both targets follow the same point -> hands stay joined)
    for f, dx in ((MEET + 40, 0.05), (MEET + 90, -0.04), (FR, 0.03)):
        tgt.location = meet_pt + Vector((dx, 0, 0.02)); tgt.keyframe_insert("location", frame=f)
    return tgt


bpy.context.view_layer.update()
meet = Vector(((endA.x + endB.x) / 2, 9.0, 1.46))
hand_ik(rigA, "Right", meet, Vector((0.05, 0, -0.05)))   # near-camera arms (A faces +X -> right side to camera)
hand_ik(rigB, "Left", meet, Vector((-0.05, 0, -0.05)))
def acting(rig, other, mesh_hint):
    pb = rig.pose.bones
    head_t = bpy.data.objects.new(f"LOOK_{rig.name}", None); sc.collection.objects.link(head_t)
    oh = other.pose.bones.get("mixamorig:Head")
    if oh:
        c = head_t.constraints.new("COPY_LOCATION"); c.target = other; c.subtarget = oh.name
    for bn, inf in (("mixamorig:Head", 0.75), ("mixamorig:Neck", 0.35)):
        b = pb.get(bn)
        if b:
            c = b.constraints.new("DAMPED_TRACK"); c.target = head_t; c.track_axis = "TRACK_Z"; c.influence = inf
    sp = pb.get("mixamorig:Spine1")
    if sp:   # lean into the reach, settle after the meet; subtle breathing on Spine2
        sp.rotation_mode = "XYZ"
        for f, lean in ((1, 0.0), (int(MEET * 0.6), 0.10), (MEET, 0.14), (MEET + 60, 0.06), (FR, 0.05)):
            sp.rotation_euler = (lean, 0, 0); sp.keyframe_insert("rotation_euler", frame=f)
    sp2 = pb.get("mixamorig:Spine2")
    if sp2:
        sp2.rotation_mode = "XYZ"
        for f in range(1, FR + 1, 36):
            sp2.rotation_euler = (0.025 * math.sin(f / 36 * math.pi), 0, 0); sp2.keyframe_insert("rotation_euler", frame=f)
    body = next((o for o in bpy.data.objects if o.parent == rig and o.type == "MESH" and o.data.shape_keys
                 and "eyeBlinkLeft" in o.data.shape_keys.key_blocks), None)
    if body:
        kb = body.data.shape_keys.key_blocks
        f = random.randint(20, 60)
        while f < FR - 6:   # blinks every 2.5-4.5 s, 5 frames long
            for dt, v in ((0, 0.0), (2, 1.0), (5, 0.0)):
                for side in ("eyeBlinkLeft", "eyeBlinkRight"):
                    kb[side].value = v; kb[side].keyframe_insert("value", frame=f + dt)
            f += random.randint(60, 108)
        for side in ("mouthSmileLeft", "mouthSmileRight"):
            for fr_, v in ((1, 0.12), (MEET - 10, 0.2), (MEET + 14, 0.55), (FR, 0.5)):
                kb[side].value = v; kb[side].keyframe_insert("value", frame=fr_)


acting(rigA, rigB, "A"); acting(rigB, rigA, "B")
for fc_owner in (rigA, rigB):
    if fc_owner.animation_data and fc_owner.animation_data.action:
        for fc in getattr(fc_owner.animation_data.action, "fcurves", []):
            for k in fc.keyframe_points: k.interpolation = "BEZIER"

# ---------------- camera: locked off, flower-head height, matched framing ----------------
cd = bpy.data.cameras.new("SHOT35"); cd.lens = 85   # pair spans 40 % of frame width at 9 m (measured); cd.sensor_width = 36
cd.dof.use_dof = True; cd.dof.aperture_fstop = float(opt("--fstop", 1.4))
cam = bpy.data.objects.new("SHOT35", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (-0.3, 0.0, 1.50); cam.rotation_euler = (math.radians(89.6), 0, 0)   # hands ~42 %, heads ~28 %, field line ~48 % (measured on the original)
focus = bpy.data.objects.new("FOCUS", None); sc.collection.objects.link(focus); focus.location = (meet.x, 9.0, 1.3)
cd.dof.focus_object = focus
# colour: soft film look (low contrast, teal sky, golden flowers)
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Punchy"
except Exception: pass
sc.view_settings.exposure = float(opt("--exposure", 0.0))
import vizhi_dress; vizhi_dress.dress()          # varied head directions + out-of-focus foreground band
import vizhi_look                                 # haze, sky, f/1.4, AgX grade, bloom, lens, vignette (vizhi_look.json)
sc["vizhi_shot"] = "35 sunflower hand reach"; sc["meet_frame"] = MEET
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
print("SCENE saved", OUT, "frames", FR, "meet", MEET)
