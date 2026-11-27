"""Install MakeHuman asset packs (zip) into MPFB's user data dir, exactly like MPFB's 'Load pack from zip' button.
run: blender -b -P blender_install_packs.py -- PACK1.zip [PACK2.zip ...]
"""
import sys, os
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
from bl_ext.blender_org.mpfb.services import LocationService, AssetService
data_dir = LocationService.get_user_data()
print("MPFB user data:", data_dir)
for z in argv:
    bad = AssetService.check_asset_pack_zip(z)
    if bad:
        print("SKIP", z, "->", bad); continue
    res = AssetService.fix_and_extract_asset_pack_zip(z, data_dir)
    print("installed" if res is None else "result", os.path.basename(z), res or "")
AssetService.update_all_asset_lists()
for sub in ("skins", "eyes", "hair", "eyebrows", "eyelashes", "clothes", "targets", "packs"):
    p = os.path.join(data_dir, sub)
    print(sub, len(os.listdir(p)) if os.path.isdir(p) else "-")
