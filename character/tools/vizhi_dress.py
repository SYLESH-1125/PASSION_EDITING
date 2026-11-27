"""Field dressing for the Vizhi sunflower shot (run on a built scene, or imported by scene_sunflower_reach.py).

1. Heads face more varied directions (the original field is not a wall of faces looking at the lens).
2. A foreground band of TALL flowers 2.8-5.0 m from the lens, heads ~0.25 m below lens height, so they cross the frame
   big and out of focus at f/1.4 - the shallow-focus layer the original shot is built on.

  blender -b shot.blend -P vizhi_dress.py [-P vizhi_look.py] -P render_one.py -- out.png 199 50
  VIZHI_SAVE=1 blender -b shot.blend -P vizhi_dress.py
"""
import bpy, os


def sock(coll, name, typ):
    return next(x for x in coll if x.name == name and x.type == typ)


def dress(rot_min=(-0.45, -0.25, -1.35), rot_max=(0.35, 0.25, 1.35), fg_scale=(0.98, 1.10), fg_spacing=0.45):
    ng = bpy.data.node_groups["SunflowerField"]
    rnd = [n for n in ng.nodes if n.bl_idname == "FunctionNodeRandomValue" and n.data_type == "FLOAT_VECTOR"][0]
    sock(rnd.inputs, "Min", "VECTOR").default_value = rot_min
    sock(rnd.inputs, "Max", "VECTOR").default_value = rot_max
    old = bpy.data.objects.get("FG_FIELD")
    if old: bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new("FG_FIELD")
    me.from_pydata([(-3.2, 2.8, 0), (2.6, 2.8, 0), (2.6, 5.0, 0), (-3.2, 5.0, 0)], [], [(0, 1, 2, 3)])
    fg = bpy.data.objects.new("FG_FIELD", me); bpy.context.scene.collection.objects.link(fg)
    fg.hide_render = False
    g2 = ng.copy(); g2.name = "SunflowerFieldFG"
    dist = next(n for n in g2.nodes if n.bl_idname == "GeometryNodeDistributePointsOnFaces")
    dist.inputs["Distance Min"].default_value = fg_spacing; dist.inputs["Density Max"].default_value = 6.0
    dist.inputs["Seed"].default_value = 7
    rs = [n for n in g2.nodes if n.bl_idname == "FunctionNodeRandomValue" and n.data_type == "FLOAT"][0]
    sock(rs.inputs, "Min", "VALUE").default_value = fg_scale[0]; sock(rs.inputs, "Max", "VALUE").default_value = fg_scale[1]
    md = fg.modifiers.new("Sunflowers", "NODES"); md.node_group = g2
    # the field's own ground material keeps soil out of view between the stems
    fl = bpy.data.objects.get("FIELD")
    if fl and fl.data.materials: me.materials.append(fl.data.materials[0])
    print("VIZHI DRESS applied: rotation", rot_min, rot_max, "foreground band", fg_scale)


if __name__ == "__main__":
    dress()
    if os.environ.get("VIZHI_SAVE") == "1":
        bpy.ops.wm.save_mainfile(); print("VIZHI DRESS SAVED")
