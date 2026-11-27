import bpy, sys
a = sys.argv[sys.argv.index("--")+1:]; sc = bpy.context.scene
sc.frame_set(int(a[1])); sc.render.resolution_percentage = int(a[2]) if len(a) > 2 else 100
sc.render.filepath = a[0]; bpy.ops.render.render(write_still=True); print("RENDERED", a[0])
