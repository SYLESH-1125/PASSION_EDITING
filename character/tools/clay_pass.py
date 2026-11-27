"""White-model (clay) pass of any built shot: the control video for AI video models (Seedance / Kling / Higgsfield /
LTX control-to-video). Same camera, lens, blocking and timing as the Blender shot; every surface a neutral clay
so the model takes motion + space from it and looks from the character sheet / reference photos.
Method from the installed ac-seedance-skill / op-seedance-white-model-video / om-control-to-video skills.

  blender -b shot.blend -P clay_pass.py -- OUT.mp4 [--pct 50 --samples 16 --start 1 --end 376 --step 1]
Also writes OUT.json: camera/lens/distances/meet frame measured from the scene, for the prompt (never hand-typed numbers).
"""
import bpy, sys, os, json, math, subprocess, shutil, tempfile

a = sys.argv[sys.argv.index("--") + 1:]
out = os.path.abspath(a[0])
def opt(k, d): return type(d)(a[a.index(k) + 1]) if k in a else d
sc = bpy.context.scene; vl = bpy.context.view_layer

clay = bpy.data.materials.get("CLAY") or bpy.data.materials.new("CLAY")
clay.use_nodes = True
b = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (0.72, 0.72, 0.70, 1); b.inputs["Roughness"].default_value = 0.85
vl.material_override = clay
w = sc.world.node_tree
for n in w.nodes:
    if n.type == "BACKGROUND": n.inputs["Strength"].default_value = 1.0
sc.render.use_compositing = False
sc.view_settings.view_transform = "Standard"
try: sc.view_settings.look = "None"
except Exception: pass
sc.view_settings.exposure = 0.0
sc.cycles.samples = opt("--samples", 16); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3; sc.cycles.transmission_bounces = 0
sc.render.resolution_percentage = opt("--pct", 50); sc.render.use_persistent_data = True
if sc.camera: sc.camera.data.dof.use_dof = False     # control video wants everything readable

s, e, st = opt("--start", sc.frame_start), opt("--end", sc.frame_end), opt("--step", 1)
tmp = tempfile.mkdtemp(prefix="clay_")
sc.render.image_settings.file_format = "PNG"
for i, f in enumerate(range(s, e + 1, st)):
    sc.frame_set(f); sc.render.filepath = os.path.join(tmp, f"c_{i:04d}.png")
    bpy.ops.render.render(write_still=True)
fps = sc.render.fps / st
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(tmp, "c_%04d.png"),
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
shutil.rmtree(tmp, ignore_errors=True)

cam = sc.camera; cd = cam.data
facts = {"duration_s": round((e - s + 1) / sc.render.fps, 2), "fps": sc.render.fps,
         "resolution": [sc.render.resolution_x, sc.render.resolution_y], "lens_mm": cd.lens,
         "fstop_beauty": cd.dof.aperture_fstop, "camera_height_m": round(cam.location.z, 2),
         "camera_move": "locked off" if not (cam.animation_data and cam.animation_data.action) else "animated"}
if "meet_frame" in sc: facts["meet_time_s"] = round((sc["meet_frame"] - s) / sc.render.fps, 2)
rigs = [o for o in sc.objects if o.type == "ARMATURE"]
facts["subjects"] = [{"name": r.name, "distance_m": round((r.matrix_world.translation - cam.matrix_world.translation).length, 2)} for r in rigs]
json.dump(facts, open(os.path.splitext(out)[0] + ".json", "w"), indent=1)
print("CLAY", out, facts)
