"""Print printer, key process settings and per-mesh geometry of a Bambu 3MF.

usage: inspect_3mf.py FILE.3mf
"""
import json
import sys
import zipfile

from mesh3mf import flat_faces, load_all, volume

KEYS = [
    "printer_model", "printer_settings_id", "printable_area", "printable_height",
    "layer_height", "initial_layer_print_height", "wall_loops", "sparse_infill_density",
    "enable_support", "support_type", "support_top_z_distance", "support_interface_top_layers",
    "filament_type", "filament_density", "curr_bed_type",
]


def main(path):
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        if "Metadata/project_settings.config" in names:
            cfg = json.loads(zf.read("Metadata/project_settings.config"))
            print("== settings")
            for k in KEYS:
                if k in cfg:
                    print(f"  {k}: {cfg[k]}")
    print("== meshes")
    for name, v, t in load_all(path):
        size = v.max(0) - v.min(0)
        up, down = flat_faces(v, t)
        print(f"  {name}: {len(v)} vertices, {len(t)} triangles")
        print(f"    size X×Y×Z: {size[0]:.2f} × {size[1]:.2f} × {size[2]:.2f} mm")
        print(f"    z range: {v[:,2].min():.3f} .. {v[:,2].max():.3f}")
        print(f"    volume: {volume(v, t)/1000:.2f} cm³")
        top = {z: round(a, 1) for z, a in sorted(up.items()) if a > 1}
        bot = {z: round(a, 1) for z, a in sorted(down.items()) if a > 1}
        print(f"    flat up-facing area by z (mm²): {top}")
        print(f"    flat down-facing area by z (mm²): {bot}")
        if top and bot:
            ztop, zbot = max(top), min(bot)
            if abs(top.get(ztop, 0) - bot.get(zbot, 0)) < 0.02 * max(top[ztop], 1):
                print("    -> top and bottom faces match: good candidate for Z stacking")


if __name__ == "__main__":
    main(sys.argv[1])
