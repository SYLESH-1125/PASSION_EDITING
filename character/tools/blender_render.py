"""Render an animated double shot to an MP4 clip for the edit (tamil-promo-cut catalogue).

run: blender -b SHOT.blend -P blender_render.py -- OUT.mp4 [--start 1] [--end N] [--res 1920x1080] [--scope 2.39]
                [--cam front|3q|close|<CameraObjectName>] [--samples 32]
EEVEE, 30 fps, PNG frames then ffmpeg (H.264, yuv420p, crf 16). --scope crops to 2.39 with black bars like the trailers.
Capture helper empties (MP_*) are never rendered.
"""
import bpy, math, os, subprocess, sys, tempfile, shutil
argv = sys.argv[sys.argv.index("--") + 1:]
out = os.path.abspath(argv[0])
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
sc = bpy.context.scene
start, end = int(opt("--start", sc.frame_start)), int(opt("--end", sc.frame_end))
w, h = (int(v) for v in opt("--res", "1920x1080").split("x"))
sc.render.engine = "BLENDER_EEVEE"; sc.render.fps = 30
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
try: sc.eevee.taa_render_samples = int(opt("--samples", 32))
except Exception: pass
for o in bpy.data.objects:
    if o.name.startswith("MP_"): o.hide_render = True

arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
cam_name = opt("--cam", "3q")
cam = bpy.data.objects.get(cam_name)
if cam is None:
    cd = bpy.data.cameras.new("RENDERCAM"); cd.lens = {"front": 50, "3q": 50, "close": 135}.get(cam_name, 50)
    cam = bpy.data.objects.new("RENDERCAM", cd); sc.collection.objects.link(cam)
    pos = {"front": ((0, -5.2, 1.0), (88, 0, 0)), "3q": ((3.2, -4.6, 1.1), (87, 0, 35)), "close": ((0.9, -3.4, 1.55), (88, 0, 15))}[cam_name if cam_name in ("front", "3q", "close") else "3q"]
    cam.location = pos[0]; cam.rotation_euler = tuple(math.radians(a) for a in pos[1])
    if arm:   # follow the hips so the dancer stays framed
        hips = next((b for b in arm.pose.bones if b.name.lower().endswith("hips")), None)
        if hips:
            c = cam.constraints.new("TRACK_TO"); c.target = arm; c.subtarget = hips.name; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
            c.influence = 0.6 if cam_name != "close" else 0.0
sc.camera = cam
if not any(o.type == "LIGHT" for o in bpy.data.objects):
    for nm, loc, en in (("KEY", (2.5, -3.0, 3.0), 600), ("FILL", (-3.0, -2.0, 2.0), 250), ("RIM", (0.0, 3.0, 2.5), 400)):
        ld = bpy.data.lights.new(nm, "AREA"); ld.energy = en; ld.size = 2
        lo = bpy.data.objects.new(nm, ld); lo.location = loc; sc.collection.objects.link(lo)
        lo.rotation_euler = (math.radians(55), 0, math.atan2(loc[0], -loc[1]))
tmp = tempfile.mkdtemp(prefix="dbl_")
sc.frame_start, sc.frame_end = start, end
sc.render.filepath = os.path.join(tmp, "f_"); sc.render.image_settings.file_format = "PNG"
bpy.ops.render.render(animation=True)
vf = "format=yuv420p"
scope = opt("--scope")
if scope:
    ah = int(round(w / float(scope) / 2) * 2); top = (h - ah) // 2
    vf = f"drawbox=0:0:{w}:{top}:black:t=fill,drawbox=0:{h - top}:{w}:{top}:black:t=fill," + vf
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-start_number", str(start), "-i", os.path.join(tmp, "f_%04d.png"),
                "-vf", vf, "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30", out], check=True)
shutil.rmtree(tmp, ignore_errors=True)
print("RENDERED", out, end - start + 1, "frames")
