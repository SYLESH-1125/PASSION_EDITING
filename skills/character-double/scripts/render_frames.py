"""Resumable frame-sequence render (overnight-safe): skips frames already on disk, keeps scene data in GPU memory
between frames (persistent data), prints a per-frame time + ETA.

  blender -b shot.blend -P render_frames.py -- OUTDIR [--start 1 --end 376 --pct 100 --samples 64 --step 1]
then:  ffmpeg -framerate 24 -i OUTDIR/f_%04d.png -c:v libx264 -crf 14 -pix_fmt yuv420p -movflags +faststart shot.mp4
"""
import bpy, sys, os, time

a = sys.argv[sys.argv.index("--") + 1:]
out = os.path.abspath(a[0]); os.makedirs(out, exist_ok=True)
def opt(k, d): return type(d)(a[a.index(k) + 1]) if k in a else d
sc = bpy.context.scene
s, e = opt("--start", sc.frame_start), opt("--end", sc.frame_end)
sc.render.resolution_percentage = opt("--pct", 100)
if "--samples" in a: sc.cycles.samples = opt("--samples", 64)
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
frames = [f for f in range(s, e + 1, opt("--step", 1)) if not os.path.exists(os.path.join(out, f"f_{f:04d}.png"))]
print(f"FRAMES to render: {len(frames)} ({s}-{e}), {sc.render.resolution_x}x{sc.render.resolution_y} @ {sc.render.resolution_percentage}%")
t0 = time.time()
for i, f in enumerate(frames, 1):
    t = time.time(); sc.frame_set(f)
    sc.render.filepath = os.path.join(out, f"f_{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t; avg = (time.time() - t0) / i
    print(f"FRAME {f} {dt:.1f}s  done {i}/{len(frames)}  eta {avg * (len(frames) - i) / 60:.1f} min", flush=True)
print("ALL DONE", out)
