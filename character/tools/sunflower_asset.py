"""Procedural sunflower asset for Blender (no downloads, CC0 by construction).

build_sunflowers(collection_name="SUNFLOWERS") -> collection with 4 variants:
  SF_big, SF_mid, SF_old (drooping, darker petals), SF_bud (closed green bud)
Each: bent stem (curve->mesh), domed seed disc with a phyllotaxis seed shader, 2 rings of cupped/curled petals
(translucent, darker at the base), green bracts behind the head, a green back cup, 4-6 heart-shaped leaves with a
midrib, drooping. Object origin at the stem base, head faces -Y and nods down 10-25 deg. Real-world size (metres):
stem 1.0-1.25 m, head 0.26-0.34 m across with petals.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler


# ---------------- materials ----------------
def _p(m):
    return m.node_tree.nodes.get("Principled BSDF")


def mat_petal(name="SF_petal", hue=(0.92, 0.52, 0.0), base=(0.55, 0.18, 0.0)):   # linear: deep gold, burnt-orange base
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = _p(m)
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs[0], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (*base, 1)
    ramp.color_ramp.elements[1].position = 0.45; ramp.color_ramp.elements[1].color = (*hue, 1)
    nt.links.new(sep.outputs["Y"], ramp.inputs[0])            # V = 0 at petal base -> 1 at tip
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 60
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs["Factor"].default_value = 0.08
    nt.links.new(ramp.outputs[0], mix.inputs[6]); nt.links.new(noise.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.55
    for k, v in (("Subsurface Weight", 0.25), ("Transmission Weight", 0.12)):
        if k in p.inputs: p.inputs[k].default_value = v
    if "Subsurface Radius" in p.inputs: p.inputs["Subsurface Radius"].default_value = (0.6, 0.4, 0.1)
    vein = nt.nodes.new("ShaderNodeTexWave"); vein.wave_type = "BANDS"; vein.bands_direction = "X"
    vein.inputs["Scale"].default_value = 18; vein.inputs["Distortion"].default_value = 2.0
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
    nt.links.new(uv.outputs[0], vein.inputs["Vector"]); nt.links.new(vein.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], p.inputs["Normal"])
    return m


def mat_disc(name="SF_disc"):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = _p(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # phyllotaxis look: voronoi in a polar-warped space + radial colour ramp (green-brown centre -> near black -> brown rim)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs[0])
    sub_u = nt.nodes.new("ShaderNodeMath"); sub_u.operation = "SUBTRACT"; sub_u.inputs[1].default_value = 0.5
    sub_v = nt.nodes.new("ShaderNodeMath"); sub_v.operation = "SUBTRACT"; sub_v.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], sub_u.inputs[0]); nt.links.new(sep.outputs["Y"], sub_v.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(sub_u.outputs[0], comb.inputs[0]); nt.links.new(sub_v.outputs[0], comb.inputs[1])
    length = nt.nodes.new("ShaderNodeVectorMath"); length.operation = "LENGTH"; nt.links.new(comb.outputs[0], length.inputs[0])
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 85; vor.feature = "F1"
    nt.links.new(comb.outputs[0], vor.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); el = ramp.color_ramp.elements
    el[0].position = 0.0; el[0].color = (0.16, 0.13, 0.03, 1); el[1].position = 0.16; el[1].color = (0.035, 0.022, 0.01, 1)
    e2 = el.new(0.40); e2.color = (0.06, 0.035, 0.012, 1); e3 = el.new(0.5); e3.color = (0.22, 0.12, 0.03, 1)
    nt.links.new(length.outputs["Value"], ramp.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 0.55
    nt.links.new(ramp.outputs[0], mix.inputs[6]); nt.links.new(vor.outputs["Distance"], mix.inputs[7])
    nt.links.new(mix.outputs[2], p.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"]); nt.links.new(bump.outputs[0], p.inputs["Normal"])
    p.inputs["Roughness"].default_value = 0.85
    return m


def mat_green(name, rgb, rough=0.6, sss=0.15, vein=False):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = _p(m)
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 25
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.inputs["Factor"].default_value = 0.12
    mix.inputs[6].default_value = (*rgb, 1); nt.links.new(noise.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in p.inputs: p.inputs["Specular IOR Level"].default_value = 0.3   # foliage: no white sky sheen
    if "Subsurface Weight" in p.inputs: p.inputs["Subsurface Weight"].default_value = sss
    if "Transmission Weight" in p.inputs: p.inputs["Transmission Weight"].default_value = 0.0
    if vein:
        uv = nt.nodes.new("ShaderNodeUVMap"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs[0], sep.inputs[0])
        d = nt.nodes.new("ShaderNodeMath"); d.operation = "ABSOLUTE"
        s = nt.nodes.new("ShaderNodeMath"); s.operation = "SUBTRACT"; s.inputs[1].default_value = 0.5
        nt.links.new(sep.outputs["X"], s.inputs[0]); nt.links.new(s.outputs[0], d.inputs[0])
        w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 9; w.inputs["Distortion"].default_value = 1.5
        nt.links.new(uv.outputs[0], w.inputs["Vector"])
        add = nt.nodes.new("ShaderNodeMath"); add.operation = "MINIMUM"
        nt.links.new(d.outputs[0], add.inputs[0]); nt.links.new(w.outputs["Fac"], add.inputs[1])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.invert = True
        nt.links.new(add.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], p.inputs["Normal"])
    return m


# ---------------- geometry helpers ----------------
def _petal(bm, uv_layer, base, direction, normal, length, width, cup, curl, twist, mat_index, seg=6):
    """curved strip petal: base point, outward direction, face normal; cup = cross-section curvature, curl = backward bend."""
    side = direction.cross(normal).normalized()
    rows = []
    for i in range(seg + 1):
        t = i / seg
        w = width * math.sin(math.pi * min(1.0, t * 0.92 + 0.08)) * (1.0 - 0.35 * t)       # widest ~1/3, pointed tip
        bend = normal * (curl * t * t * length)                                              # tips bend back
        centre = base + direction * (length * t) + bend
        row = []
        for j, u in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
            tw = Matrix.Rotation(twist * t, 3, direction)
            off = tw @ (side * (u * w)) + normal * (cup * (1 - u * u) * w)                   # cupped cross-section
            row.append(bm.verts.new(centre + off))
        rows.append(row)
    for i in range(seg):
        for j in range(4):
            f = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
            f.material_index = mat_index; f.smooth = True
            for loop, (uu, vv) in zip(f.loops, ((j / 4, i / seg), ((j + 1) / 4, i / seg), ((j + 1) / 4, (i + 1) / seg), (j / 4, (i + 1) / seg))):
                loop[uv_layer].uv = (uu, vv)


def _leaf(bm, uv_layer, attach, out_dir, length, width, droop, mat_index, seg=8):
    up = Vector((0, 0, 1)); side = out_dir.cross(up).normalized()
    rows = []
    for i in range(seg + 1):
        t = i / seg
        # heart shape: wide near base, pointed tip
        w = width * (math.sin(math.pi * t) ** 0.7) * (1.15 - t) if t > 0 else 0.004
        centre = attach + out_dir * (length * t) - up * (droop * t * t * length) + up * (0.15 * length * t)
        row = []
        for u in (-1, -0.5, 0, 0.5, 1):
            row.append(bm.verts.new(centre + side * (u * w) + up * (0.18 * w * (1 - abs(u)))))    # V-fold along midrib
        rows.append(row)
    for i in range(seg):
        for j in range(4):
            f = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
            f.material_index = mat_index; f.smooth = True
            for loop, (uu, vv) in zip(f.loops, ((j / 4, i / seg), ((j + 1) / 4, i / seg), ((j + 1) / 4, (i + 1) / seg), (j / 4, (i + 1) / seg))):
                loop[uv_layer].uv = (uu, vv)


def build_variant(name, height=1.15, head_r=0.075, petal_len=0.085, n_petals=34, nod_deg=18, bud=False, old=False, seed=1):
    rnd = random.Random(seed)
    me = bpy.data.meshes.new(name); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    MAT_STEM, MAT_LEAF, MAT_DISC, MAT_PETAL, MAT_BRACT = 0, 1, 2, 3, 4
    # stem: polyline with an S-bend, tube of 8 sides, thinning upward
    pts = []
    for i in range(13):
        t = i / 12
        pts.append(Vector((0.03 * math.sin(t * 3.0 + seed), -0.05 * t * t, height * t)))
    rings = []
    for i, c in enumerate(pts):
        r = 0.016 * (1 - 0.45 * i / 12)
        tdir = (pts[min(i + 1, 12)] - pts[max(i - 1, 0)]).normalized()
        a1 = tdir.orthogonal().normalized(); a2 = tdir.cross(a1)
        rings.append([bm.verts.new(c + (a1 * math.cos(k * math.pi / 4) + a2 * math.sin(k * math.pi / 4)) * r) for k in range(8)])
    for i in range(12):
        for k in range(8):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % 8], rings[i + 1][(k + 1) % 8], rings[i + 1][k]))
            f.material_index = MAT_STEM; f.smooth = True
    top = pts[-1]
    # head frame: faces -Y, nodding down
    nod = math.radians(nod_deg + rnd.uniform(-4, 4))
    fwd = Vector((0, -math.cos(nod), -math.sin(nod))).normalized()      # head normal
    hup = Vector((0, -math.sin(nod), math.cos(nod)))
    hside = fwd.cross(hup).normalized()
    centre = top + fwd * 0.04 + hup * 0.02
    # back cup (green) + disc (domed)
    disc_r = head_r * (0.55 if bud else 1.0)
    rings_d = []
    for i in range(7):
        rr = disc_r * i / 6
        dome = (1 - (i / 6) ** 2) * disc_r * 0.18
        ring = [bm.verts.new(centre + fwd * dome + (hside * math.cos(a) + hup * math.sin(a)) * rr) for a in [2 * math.pi * k / 32 for k in range(32)]]
        rings_d.append(ring)
    for i in range(6):
        for k in range(32):
            f = bm.faces.new((rings_d[i][k], rings_d[i][(k + 1) % 32], rings_d[i + 1][(k + 1) % 32], rings_d[i + 1][k]))
            f.material_index = MAT_BRACT if bud else MAT_DISC; f.smooth = True
            for loop in f.loops:
                lv = loop.vert.co - centre
                loop[uvl].uv = (0.5 + lv.dot(hside) / (2.2 * disc_r), 0.5 + lv.dot(hup) / (2.2 * disc_r))
    back = [bm.verts.new(centre - fwd * (disc_r * 0.35) + (hside * math.cos(a) + hup * math.sin(a)) * disc_r * 0.55) for a in [2 * math.pi * k / 32 for k in range(32)]]
    for k in range(32):
        f = bm.faces.new((rings_d[6][k], back[k], back[(k + 1) % 32], rings_d[6][(k + 1) % 32])); f.material_index = MAT_BRACT; f.smooth = True
    # bracts (green, pointed) behind the petals
    for k in range(22):
        a = 2 * math.pi * k / 22 + rnd.uniform(-0.05, 0.05)
        d = (hside * math.cos(a) + hup * math.sin(a))
        L = petal_len * (0.55 if not bud else 0.9)
        _petal(bm, uvl, centre + d * disc_r * 0.95 - fwd * 0.012, (d - fwd * (0.9 if bud else 0.25)).normalized(), fwd if not bud else d,
               L, 0.014, 0.25, (-0.6 if bud else 0.35), 0.0, MAT_BRACT, seg=4)
    # petals: two rings, the inner one shorter, slight random length/twist; older heads droop their petals
    if not bud:
        for ring_i, (cnt, off, lmul, cup) in enumerate(((n_petals // 2, 0.0, 1.0, 0.35), (n_petals - n_petals // 2, 0.5, 0.88, 0.45))):
            for k in range(cnt):
                a = 2 * math.pi * (k + off) / cnt + rnd.uniform(-0.04, 0.04)
                d = (hside * math.cos(a) + hup * math.sin(a))
                L = petal_len * lmul * rnd.uniform(0.85, 1.12)
                curl = rnd.uniform(0.15, 0.35) + (0.6 if old else 0.0)
                outward = (d + fwd * (0.18 if ring_i else 0.08) - fwd * (0.55 if old else 0.0)).normalized()
                _petal(bm, uvl, centre + d * disc_r * 0.97 + fwd * (0.004 + 0.003 * ring_i), outward, fwd, L,
                       0.028 * rnd.uniform(0.85, 1.15), cup, -curl, rnd.uniform(-0.35, 0.35), MAT_PETAL)
    # leaves: 4-6 along the stem, alternating, larger low down
    # real plants carry many big leaves high up: in a field they form a continuous canopy under the heads
    nl = rnd.randint(12, 15)
    for i in range(nl):
        t = 0.30 + 0.62 * i / max(1, nl - 1)
        idx = min(11, int(t * 12)); a = rnd.uniform(0, 2 * math.pi) + i * 2.4
        out = Vector((math.cos(a), math.sin(a), 0.3)).normalized()
        _leaf(bm, uvl, pts[idx] + out * 0.012, out, 0.40 * (1.25 - 0.45 * t) * rnd.uniform(0.85, 1.15),
              0.20 * (1.2 - 0.4 * t) * rnd.uniform(0.85, 1.15), 0.5, MAT_LEAF)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    for m in (mat_green("SF_stem", (0.03, 0.07, 0.012), 0.8, 0.05), mat_green("SF_leaf", (0.012, 0.048, 0.004), 0.75, 0.08, vein=True),
              mat_disc(), mat_petal("SF_petal_old", (0.72, 0.28, 0.003), (0.35, 0.08, 0.0)) if old else mat_petal(),
              mat_green("SF_bract", (0.04, 0.09, 0.015), 0.6, 0.15)):
        me.materials.append(m)
    return ob


def build_sunflowers(collection_name="SUNFLOWERS"):
    col = bpy.data.collections.get(collection_name) or bpy.data.collections.new(collection_name)
    specs = [("SF_big", dict(height=1.2, head_r=0.085, petal_len=0.095, n_petals=36, nod_deg=15, seed=1)),
             ("SF_mid", dict(height=1.05, head_r=0.07, petal_len=0.08, n_petals=32, nod_deg=20, seed=2)),
             ("SF_old", dict(height=1.1, head_r=0.08, petal_len=0.075, n_petals=30, nod_deg=34, old=True, seed=3)),
             ("SF_bud", dict(height=0.95, head_r=0.06, petal_len=0.07, nod_deg=10, bud=True, seed=4))]
    for name, kw in specs:
        if bpy.data.objects.get(name): continue
        ob = build_variant(name, **kw); col.objects.link(ob)
    return col


if __name__ == "__main__":
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    col = build_sunflowers(); bpy.context.scene.collection.children.link(col)
    for i, o in enumerate(col.objects): o.location = (i * 0.6 - 0.9, 0, 0)
    if argv: bpy.ops.wm.save_as_mainfile(filepath=argv[0])
    print("SUNFLOWERS", [o.name for o in col.objects], [len(o.data.polygons) for o in col.objects])
