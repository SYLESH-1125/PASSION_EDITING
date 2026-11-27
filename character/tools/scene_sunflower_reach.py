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
sc.render.engine = "BLENDER_EEVEE"


# ---------------- sunflower (one mesh, instanced) ----------------
def mat(name, rgb, rough=0.6, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough
    if sss and "Subsurface Weight" in p.inputs: p.inputs["Subsurface Weight"].default_value = sss
    return m


def make_sunflower():
    import bmesh
    me = bpy.data.meshes.new("sunflower"); bm = bmesh.new()
    # stem
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.018, radius2=0.012, depth=1.45,
                          matrix=__import__("mathutils").Matrix.Translation((0, 0, 0.725)))
    stem_faces = list(bm.faces)
    # head disc (faces -Y, slightly down) at top
    head_c = Vector((0, -0.05, 1.47))
    disc = bmesh.ops.create_circle(bm, cap_ends=True, segments=24, radius=0.11)["verts"]
    for v in disc:
        v.co = Vector((v.co.x, 0, v.co.y)) + head_c
    disc_faces = list({f for v in disc for f in v.link_faces})
    # petals: 22 thin quads around the disc
    petal_faces = []
    for i in range(22):
        a = 2 * math.pi * i / 22
        d = Vector((math.cos(a), 0, math.sin(a))); t = Vector((-math.sin(a), 0, math.cos(a)))
        base = head_c + d * 0.10 + Vector((0, 0.005, 0))
        tip = head_c + d * 0.21 + Vector((0, 0.02, 0))
        vs = [bm.verts.new(base + t * 0.022), bm.verts.new(tip + t * 0.012), bm.verts.new(tip - t * 0.012), bm.verts.new(base - t * 0.022)]
        petal_faces.append(bm.faces.new(vs))
    # two leaves
    leaf_faces = []
    for z, side in ((0.75, 1), (1.05, -1)):
        c = Vector((0, 0, z)); vs = [bm.verts.new(c), bm.verts.new(c + Vector((side * 0.12, -0.03, 0.06))),
                                     bm.verts.new(c + Vector((side * 0.26, -0.02, 0.02))), bm.verts.new(c + Vector((side * 0.12, 0.03, -0.04)))]
        leaf_faces.append(bm.faces.new(vs))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("SUNFLOWER_SRC", me); sc.collection.objects.link(ob)
    for m in (mat("sf_stem", (0.10, 0.22, 0.05)), mat("sf_disc", (0.12, 0.07, 0.02), 0.9),
              mat("sf_petal", (0.95, 0.62, 0.03), 0.5, 0.2), mat("sf_leaf", (0.12, 0.28, 0.06), 0.55, 0.1)):
        me.materials.append(m)
    n_stem, n_disc, n_pet = len(stem_faces), len(disc_faces), len(petal_faces)
    for i, p in enumerate(me.polygons):
        p.material_index = 0 if i < n_stem else 1 if i < n_stem + n_disc else 2 if i < n_stem + n_disc + n_pet else 3
    ob.hide_render = True; ob.hide_viewport = True
    return ob


src = make_sunflower()

# ---------------- field: geometry nodes scatter with per-flower wind ----------------
bpy.ops.mesh.primitive_plane_add(size=1); ground = bpy.context.active_object; ground.name = "FIELD"
ground.scale = (40, 30, 1); ground.location = (0, 12, 0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)   # GN instances inherit object scale
ground.data.materials.append(mat("soil", (0.10, 0.12, 0.05), 0.95))
ng = bpy.data.node_groups.new("SunflowerField", "GeometryNodeTree")
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
N = ng.nodes; Lk = ng.links.new
gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.distribute_method = "POISSON"
dist.inputs["Distance Min"].default_value = 0.32; dist.inputs["Density Max"].default_value = 9.0
oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = src
inst = N.new("GeometryNodeInstanceOnPoints")
def sock(coll, name, typ):
    return next(x for x in coll if x.name == name and x.type == typ)
rnd_s = N.new("FunctionNodeRandomValue"); rnd_s.data_type = "FLOAT"
sock(rnd_s.inputs, "Min", "VALUE").default_value = 0.62; sock(rnd_s.inputs, "Max", "VALUE").default_value = 0.82   # heads at ~0.9-1.2 m: waist height, as in the original
rnd_r = N.new("FunctionNodeRandomValue"); rnd_r.data_type = "FLOAT_VECTOR"
sock(rnd_r.inputs, "Min", "VECTOR").default_value = (-0.08, -0.08, -0.5)   # heads mostly face the camera (-Y)
sock(rnd_r.inputs, "Max", "VECTOR").default_value = (0.08, 0.08, 0.5)
rot = N.new("GeometryNodeRotateInstances")
pos = N.new("GeometryNodeInputPosition"); t = N.new("GeometryNodeInputSceneTime")
comb = N.new("ShaderNodeVectorMath"); comb.operation = "ADD"
sc4 = N.new("ShaderNodeCombineXYZ")
noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.35
mult = N.new("ShaderNodeVectorMath"); mult.operation = "SCALE"; sock(mult.inputs, "Scale", "VALUE").default_value = 0.10
sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0.5, 0.5, 0.5)
Lk(gi.outputs[0], dist.inputs["Mesh"]); Lk(dist.outputs["Points"], inst.inputs["Points"])
Lk(oi.outputs["Geometry"], inst.inputs["Instance"]); Lk(sock(rnd_s.outputs, "Value", "VALUE"), inst.inputs["Scale"]); Lk(sock(rnd_r.outputs, "Value", "VECTOR"), inst.inputs["Rotation"])
# wind: noise sampled at position + (time*0.6, 0, 0) -> small rotation per flower, gusts travel across the field
Lk(t.outputs["Seconds"], sc4.inputs["X"]); Lk(pos.outputs[0], comb.inputs[0]); Lk(sc4.outputs[0], comb.inputs[1])
Lk(comb.outputs[0], noise.inputs["Vector"]); Lk(noise.outputs["Color"], sub.inputs[0]); Lk(sub.outputs[0], mult.inputs[0])
Lk(inst.outputs["Instances"], rot.inputs["Instances"]); Lk(mult.outputs[0], rot.inputs["Rotation"])
Lk(rot.outputs["Instances"], go.inputs[0])
md = ground.modifiers.new("Sunflowers", "NODES"); md.node_group = ng

# treeline band + sky
bpy.ops.mesh.primitive_plane_add(size=1); trees = bpy.context.active_object; trees.name = "TREELINE"
trees.scale = (90, 1, 6); trees.rotation_euler = (math.radians(90), 0, 0); trees.location = (0, 41, 3)
tm = mat("trees", (0.05, 0.09, 0.05), 1.0); trees.data.materials.append(tm)
world = bpy.data.worlds.new("Overcast"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.62, 0.70, 0.68, 1); bg.inputs[1].default_value = 1.6
sun = bpy.data.lights.new("SoftSun", "SUN"); sun.energy = 1.6; sun.angle = math.radians(25); sun.color = (1.0, 0.97, 0.9)
so = bpy.data.objects.new("SoftSun", sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(30))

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
startA, endA = Vector((-1.55, 9.0, 0)), Vector((-0.95, 9.0, 0))
startB, endB = Vector((0.95, 9.0, 0)), Vector((0.35, 9.0, 0))   # 1.3 m apart at the meet (measured)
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
meet = Vector(((endA.x + endB.x) / 2, 9.0, 1.30))
hand_ik(rigA, "Right", meet, Vector((0.05, 0, -0.05)))   # near-camera arms (A faces +X -> right side to camera)
hand_ik(rigB, "Left", meet, Vector((-0.05, 0, -0.05)))
for fc_owner in (rigA, rigB):
    if fc_owner.animation_data and fc_owner.animation_data.action:
        for fc in getattr(fc_owner.animation_data.action, "fcurves", []):
            for k in fc.keyframe_points: k.interpolation = "BEZIER"

# ---------------- camera: locked off, flower-head height, matched framing ----------------
cd = bpy.data.cameras.new("SHOT35"); cd.lens = 85   # pair spans 40 % of frame width at 9 m (measured); cd.sensor_width = 36
cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new("SHOT35", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (-0.3, 0.0, 1.35); cam.rotation_euler = (math.radians(88.1), 0, 0)   # horizon at 38 % from top
focus = bpy.data.objects.new("FOCUS", None); sc.collection.objects.link(focus); focus.location = (meet.x, 9.0, 1.3)
cd.dof.focus_object = focus
# colour: soft film look (low contrast, teal sky, golden flowers)
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Base Contrast"
except Exception: pass
sc["vizhi_shot"] = "35 sunflower hand reach"; sc["meet_frame"] = MEET
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
print("SCENE saved", OUT, "frames", FR, "meet", MEET)
