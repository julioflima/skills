"""Add forced-cooling pauses to a Bambu project (.3mf, not sliced) as per-layer custom G-code.

Unlike cool_pause.py (which edits an already sliced file), this writes
Metadata/custom_gcode_per_layer.xml, the same thing Bambu Studio stores when you
right-click a layer > "Add custom G-code". It survives every re-slice in the GUI.

The block (A1 part fan rides on the toolhead, so the head stays over the part):
nozzle to --idle-temp, fan 100%, head --lift mm above the previous layer sweeping
over the object's footprint for --seconds, then parks at --park-x and reheats.

usage: layer_cooling.py IN.3mf OUT.3mf --at 4.6 5.0 [--seconds 45] [--layer 0.2]
       [--lift 5] [--idle-temp 170] [--temp 220] [--margin 4]
"""
import argparse
import re
import zipfile
from xml.sax.saxutils import quoteattr

from cool_pause import sweep
from mesh3mf import load_all

CUSTOM = 4  # CustomGCode::Type::Custom in Bambu/Prusa (0 color change, 1 pause, 2 tool, 3 template)


def footprint_box(zf: zipfile.ZipFile, margin: float):
    _, v, _ = load_all(zf.filename)[0]
    model = zf.read("3D/3dmodel.model").decode()
    t = re.search(r'<item [^>]*transform="([^"]+)"', model).group(1).split()
    ox, oy = float(t[9]), float(t[10])
    return (v[:, 0].min() + ox - margin, v[:, 1].min() + oy - margin, v[:, 0].max() + ox + margin, v[:, 1].max() + oy + margin)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--at", type=float, nargs="+", required=True, help="height (print_z) of the layers to pause before")
    ap.add_argument("--seconds", type=int, default=45)
    ap.add_argument("--layer", type=float, default=0.2)
    ap.add_argument("--lift", type=float, default=5.0)
    ap.add_argument("--idle-temp", type=int, default=170)
    ap.add_argument("--temp", type=int, default=220)
    ap.add_argument("--park-x", type=float, default=5.0)
    ap.add_argument("--margin", type=float, default=4.0)
    a = ap.parse_args()

    with zipfile.ZipFile(a.src) as zin:
        box = footprint_box(zin, a.margin)
        layers = []
        for z in sorted(a.at):
            prev = round(z - a.layer, 3)
            moves, secs = sweep(box, a.lift, a.seconds)
            gcode = "\n".join([
                "; COOL_PAUSE start",
                f"M104 S{a.idle_temp} ; stop oozing while over the part",
                "M106 S255 ; part fan 100%",
                f"G1 Z{prev + a.lift:.2f} F600",
                *moves,
                f"G1 Z{prev + a.lift + 2:.2f} F600",
                f"G1 X{a.park_x:g} F12000 ; reheat away from the part",
                f"M109 S{a.temp}",
                "; COOL_PAUSE end",
            ])
            layers.append(f'<layer top_z="{z:g}" type="{CUSTOM}" extruder="1" color="" extra={quoteattr(gcode)} gcode={quoteattr(gcode)}/>')
        xml = ('<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n<plate>\n<plate_info id="1"/>\n'
               + "\n".join(layers) + '\n<mode value="SingleExtruder"/>\n</plate>\n</custom_gcodes_per_layer>\n')
        with zipfile.ZipFile(a.dst, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "Metadata/custom_gcode_per_layer.xml":
                    continue
                zout.writestr(item, zin.read(item.filename))
            zout.writestr("Metadata/custom_gcode_per_layer.xml", xml)
    print(f"custom cooling G-code at {sorted(a.at)}; sweep box X {box[0]:.1f}-{box[2]:.1f} Y {box[1]:.1f}-{box[3]:.1f}")


if __name__ == "__main__":
    main()
