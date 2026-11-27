"""Blender: set up the character sheet as true-scale orthographic references (+ cameras), ready for modelling /
MPFB fitting and for the multiview-fit-loop check.

run: blender -b -P blender_refs.py -- CHARACTER_JSON OUT_BLEND [--height-cm 172]
(or live through the Blender MCP: exec this file with sys.argv set the same way)

Coordinate contract (same as the orthographic-registration skill): metres, Z up, feet on Z=0, character faces -Y.
front ref in the XZ plane (seen from -Y), side ref in the YZ plane (seen from +X / -X), back ref seen from +Y.
Full-body crops from charsheet.py carry 4 % padding above the head and below the feet; that is compensated so the
person in the image is exactly height_cm tall in Blender.
"""
import bpy, json, math, os, sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
char_json, out_blend = argv[0], argv[1]
height_cm = None
if "--height-cm" in argv:
    height_cm = float(argv[argv.index("--height-cm") + 1])
C = json.load(open(char_json, encoding="utf-8"))
H = (height_cm or C.get("height_cm") or C["blender"].get("height_cm") or 170.0) / 100.0
PAD = 0.04  # charsheet.full_body() padding fraction (each end) relative to the person height

col = bpy.data.collections.get("CharacterRefs") or bpy.data.collections.new("CharacterRefs")
if col.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(col)


def ref(name, path, rot, loc, is_body):
    if not path or not os.path.exists(path):
        print("missing reference:", name); return None
    img = bpy.data.images.load(path, check_existing=True)
    w, h = img.size
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = "IMAGE"; ob.data = img
    # empty_display_size = size of the image's LARGER side in Blender units
    person_frac = 1.0 / (1 + 2 * PAD) if is_body else 1.0
    img_h_m = H / person_frac if is_body else H * 0.25          # head crop: tile ~ 1/4 of body height (approx)
    ob.empty_display_size = img_h_m * (max(w, h) / h)
    ob.empty_image_offset = (-0.5, -PAD / (1 + 2 * PAD) if is_body else -0.5)
    ob.rotation_euler = rot; ob.location = loc
    ob.empty_image_side = "FRONT"; ob.show_empty_image_perspective = False   # visible in ortho views only
    ob.color[3] = 0.6; ob.use_empty_image_alpha = True
    col.objects.link(ob); return ob


B = C["blender"]
fb = C.get("full_body", {})
ref("REF_front", B.get("front_ref"), (math.radians(90), 0, 0), (0, 0.5, 0), bool(fb.get("front")))
side = B.get("side_ref")
side_is_body = bool(fb.get("profile_left") or fb.get("profile_right"))
ref("REF_side", side, (math.radians(90), 0, math.radians(90)), (-0.5, 0, 0), side_is_body)
ref("REF_back", B.get("back_ref"), (math.radians(90), 0, math.radians(180)), (0, -0.5, 0), bool(fb.get("back")))

for name, loc, rot in (("CAM_front", (0, -6, H / 2), (math.radians(90), 0, 0)),
                       ("CAM_side", (6, 0, H / 2), (math.radians(90), 0, math.radians(90)))):
    cam = bpy.data.cameras.new(name); cam.type = "ORTHO"; cam.ortho_scale = H * 1.15
    ob = bpy.data.objects.new(name, cam); ob.location = loc; ob.rotation_euler = rot; col.objects.link(ob)

# height guide: head-height ticks from the measured head-heights (if any)
hh = C.get("body", {}).get("head_heights")
if hh:
    for k in range(int(math.ceil(hh)) + 1):
        e = bpy.data.objects.new(f"GUIDE_headheight_{k}", None); e.empty_display_type = "PLAIN_AXES"
        e.empty_display_size = 0.05; e.location = (0.35, 0, H - k * H / hh); col.objects.link(e)

bpy.context.scene["character_name"] = C["name"]; bpy.context.scene["character_height_m"] = H
bpy.context.scene.render.fps = 30
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_blend))
print("saved", out_blend, "height", H, "m")
