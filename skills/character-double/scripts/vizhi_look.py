"""Realism / look pass for the Vizhi sunflower shot, applied to an already built scene (no 6-min rebuild per test).

Technique borrowed from the installed blender-forest skill (look.py: mist-pass haze, bloom, lift/gamma/gain,
lens dispersion, vignette) and the ax-compositing / ax-lookdev rules (AgX-aware grade, one variable per pass).
Everything is driven by vizhi_look.json (or the file in env VIZHI_LOOK).

  blender -b shot.blend -P vizhi_look.py -P render_one.py -- out.png 199 50     # test still
  VIZHI_SAVE=1 blender -b shot.blend -P vizhi_look.py                              # bake into the .blend
"""
import bpy, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.environ.get("VIZHI_LOOK", os.path.join(HERE, "vizhi_look.json")), encoding="utf-8"))
sc = bpy.context.scene


def pick(sockets, name, kind=None):
    return next(s for s in sockets if s.name == name and (kind is None or s.type == kind))


def world():
    w = P["world"]; nt = sc.world.node_tree
    for n in nt.nodes:
        if n.type == "BACKGROUND":
            camside = any(l.to_socket.node.type == "MIX_SHADER" and l.to_socket == l.to_socket.node.inputs[2] for l in n.outputs[0].links)
            n.inputs["Strength"].default_value = w["sky_cam_strength"] if camside else w["light_strength"]
        if n.type == "MIX" and getattr(n, "blend_type", "") == "MULTIPLY":
            n.inputs[7].default_value = (*w["sky_tint"], 1.0)
    m = sc.world.mist_settings
    m.start, m.depth, m.falloff = P["haze"]["start"], P["haze"]["depth"], "LINEAR"


def camera():
    c = P["camera"]; cd = sc.camera.data
    cd.dof.aperture_fstop = c["fstop"]
    cd.dof.aperture_blades = c.get("blades", 0)          # 0 = round bokeh
    cd.dof.aperture_ratio = c.get("anamorphic_ratio", 1.0)
    sc.render.motion_blur_shutter = c.get("shutter", 0.5)


def colour():
    c = P["colour"]; vs = sc.view_settings
    vs.view_transform = "AgX"
    try: vs.look = c["look"]
    except Exception: pass
    vs.exposure, vs.gamma = c["exposure"], c["gamma"]


def compositor():
    bpy.context.view_layer.use_pass_mist = True
    ng = bpy.data.node_groups.get("VizhiLook") or bpy.data.node_groups.new("VizhiLook", "CompositorNodeTree")
    ng.nodes.clear()
    if not ng.interface.items_tree:
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, Lk = ng.nodes.new, ng.links.new
    rl = N("CompositorNodeRLayers"); out = N("NodeGroupOutput")

    # aerial haze: far field + treeline melt into a pale mint veil (sky itself excluded: mist == 1)
    h = P["haze"]
    notsky = N("ShaderNodeMath"); notsky.operation = "LESS_THAN"
    Lk(rl.outputs["Mist"], notsky.inputs[0]); notsky.inputs[1].default_value = 0.999
    m1 = N("ShaderNodeMath"); m1.operation = "MULTIPLY"
    Lk(rl.outputs["Mist"], m1.inputs[0]); Lk(notsky.outputs[0], m1.inputs[1])
    fac = N("ShaderNodeMath"); fac.operation = "MULTIPLY"
    Lk(m1.outputs[0], fac.inputs[0]); fac.inputs[1].default_value = h["strength"]
    haze = N("ShaderNodeMix"); haze.data_type = "RGBA"
    Lk(fac.outputs[0], pick(haze.inputs, "Factor", "VALUE"))
    Lk(rl.outputs["Image"], pick(haze.inputs, "A", "RGBA"))
    pick(haze.inputs, "B", "RGBA").default_value = (*h["color"], 1.0)
    img = pick(haze.outputs, "Result", "RGBA")

    g = P["glare"]
    gl = N("CompositorNodeGlare")
    for t in ("Bloom", "BLOOM", "Fog Glow", "FOG_GLOW"):
        try: gl.inputs["Type"].default_value = t; break
        except Exception: pass
    gl.inputs["Threshold"].default_value = g["threshold"]; gl.inputs["Strength"].default_value = g["strength"]
    if "Size" in gl.inputs: gl.inputs["Size"].default_value = g["size"]
    Lk(img, gl.inputs["Image"]); img = gl.outputs["Image"]

    gr = P["grade"]
    cb = N("CompositorNodeColorBalance")
    for nm in ("Lift", "Gamma", "Gain"):
        pick(cb.inputs, nm, "RGBA").default_value = (*gr[nm.lower()], 1.0)
    Lk(img, cb.inputs["Image"]); img = cb.outputs["Image"]
    hs = N("CompositorNodeHueSat"); hs.inputs["Saturation"].default_value = gr["saturation"]
    Lk(img, hs.inputs["Image"]); img = hs.outputs["Image"]

    ld = N("CompositorNodeLensdist")
    ld.inputs["Distortion"].default_value = P["lens"]["distortion"]
    ld.inputs["Dispersion"].default_value = P["lens"]["dispersion"]
    if "Fit" in ld.inputs: ld.inputs["Fit"].default_value = True
    Lk(img, ld.inputs["Image"]); img = ld.outputs["Image"]

    em = N("CompositorNodeEllipseMask"); em.inputs["Size"].default_value = (0.95, 0.95)
    bl = N("CompositorNodeBlur"); bl.inputs["Size"].default_value = (300, 300)
    Lk(em.outputs["Mask"], bl.inputs["Image"])
    vf = N("ShaderNodeMath"); vf.operation = "MULTIPLY_ADD"
    Lk(bl.outputs["Image"], vf.inputs[0]); vf.inputs[1].default_value = P["vignette"]; vf.inputs[2].default_value = 1.0 - P["vignette"]
    vg = N("ShaderNodeMix"); vg.data_type = "RGBA"; vg.blend_type = "MULTIPLY"
    pick(vg.inputs, "Factor", "VALUE").default_value = 1.0
    Lk(img, pick(vg.inputs, "A", "RGBA")); Lk(vf.outputs[0], pick(vg.inputs, "B", "RGBA"))
    Lk(pick(vg.outputs, "Result", "RGBA"), out.inputs[0])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True


world(); camera(); colour(); compositor()
print("VIZHI LOOK applied")
if os.environ.get("VIZHI_SAVE") == "1":
    bpy.ops.wm.save_mainfile(); print("VIZHI LOOK SAVED")
