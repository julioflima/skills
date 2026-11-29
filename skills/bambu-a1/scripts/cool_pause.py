"""Insert forced-cooling pauses into a sliced Bambu .gcode.3mf before chosen layers.

The A1's part-cooling fan rides on the toolhead and blows at the nozzle, so the
head must stay over the part to cool it. Before each layer whose Z_HEIGHT is
listed (after the slicer's own wipe and retraction):

  1. nozzle down to --idle-temp (stops oozing onto the part), fan 100%
  2. head up --lift mm and sweeps back and forth over the footprint printed on
     the previous layer for --seconds, blowing air on the whole surface
  3. head parks at the bed edge (--park-x) and reheats to the print temperature
     there, so any ooze falls off the part
  4. the layer goes on as sliced: its own travel brings the head back and its
     own prime refills the retraction

Updates the plate's .md5.

usage: cool_pause.py IN.gcode.3mf OUT.gcode.3mf --at 4.6 5.0 [--seconds 45]
       [--lift 5] [--idle-temp 170] [--park-x 5]
"""
import argparse
import hashlib
import math
import re
import zipfile

MOVE_RE = re.compile(r"^G[123]\b")
X_RE, Y_RE, E_RE = re.compile(r"X(-?[\d.]+)"), re.compile(r"Y(-?[\d.]+)"), re.compile(r"E(-?[\d.]+)")


def sweep(box, z_lift, seconds, feed=3000.0, step=12.0):
    """Zig-zag passes over the box until the time at --feed adds up to the pause."""
    x0, y0, x1, y1 = box
    rows = max(2, int((y1 - y0) / step) + 1)
    ys = [y0 + (y1 - y0) * i / (rows - 1) for i in range(rows)]
    path = []
    for i, y in enumerate(ys):
        path += [(x0, y), (x1, y)] if i % 2 == 0 else [(x1, y), (x0, y)]
    path += path[::-1]  # back to the start, so passes can repeat
    length = sum(math.dist(path[i], path[i + 1]) for i in range(len(path) - 1))
    loops = max(1, round(seconds / (length / (feed / 60))))
    out = [f"G1 X{path[0][0]:.2f} Y{path[0][1]:.2f} F12000"]
    for _ in range(loops):
        out += [f"G1 X{x:.2f} Y{y:.2f} F{feed:.0f}" for x, y in path[1:]]
    return out, loops * length / (feed / 60)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--at", type=float, nargs="+", required=True, help="Z_HEIGHT of the layers to pause before")
    ap.add_argument("--seconds", type=int, default=45, help="time blowing over the part")
    ap.add_argument("--lift", type=float, default=5.0, help="mm above the last layer while blowing")
    ap.add_argument("--idle-temp", type=int, default=170)
    ap.add_argument("--park-x", type=float, default=5.0)
    a = ap.parse_args()

    wanted = {round(z, 3) for z in a.at}
    done = []

    with zipfile.ZipFile(a.src) as zin, zipfile.ZipFile(a.dst, "w", zipfile.ZIP_DEFLATED) as zout:
        gcodes = {}
        for item in zin.infolist():
            if not re.fullmatch(r"Metadata/plate_\d+\.gcode", item.filename):
                continue
            lines = zin.read(item.filename).decode().split("\n")
            temp = next((m.group(1) for l in lines if (m := re.match(r"; nozzle_temperature = (\d+)", l))), "220")
            out, i, z, x, y = [], 0, 0.0, None, None
            box = [math.inf, math.inf, -math.inf, -math.inf]  # extrusion extent of the current layer
            while i < len(lines):
                line = lines[i]
                out.append(line)
                if MOVE_RE.match(line):
                    mx, my, me = X_RE.search(line), Y_RE.search(line), E_RE.search(line)
                    nx = float(mx.group(1)) if mx else x
                    ny = float(my.group(1)) if my else y
                    if me and float(me.group(1)) > 0 and nx is not None and ny is not None:
                        box = [min(box[0], nx), min(box[1], ny), max(box[2], nx), max(box[3], ny)]
                    x, y = nx, ny
                m = re.match(r"; Z_HEIGHT: ([\d.]+)$", line)
                if m:
                    new_z = float(m.group(1))
                    if round(new_z, 3) in wanted and box[0] < math.inf:
                        j = i + 1  # past the layer-change wipe and retraction
                        while j < len(lines) and not lines[j].startswith("; layer num"):
                            out.append(lines[j])
                            j += 1
                        moves, secs = sweep(box, a.lift, a.seconds)
                        out += [
                            "; COOL_PAUSE start",
                            f"M104 S{a.idle_temp} ; stop oozing while over the part",
                            "M106 S255 ; part fan 100%",
                            f"G1 Z{z + a.lift:.2f} F600",
                            *moves,
                            f"G1 Z{z + a.lift + 2:.2f} F600",
                            f"G1 X{a.park_x:g} F12000 ; reheat away from the part",
                            f"M109 S{temp}",
                            "; COOL_PAUSE end",
                        ]
                        done.append((round(new_z, 3), round(secs)))
                        i = j
                        z = new_z
                        box = [math.inf, math.inf, -math.inf, -math.inf]
                        continue
                    z = new_z
                    box = [math.inf, math.inf, -math.inf, -math.inf]
                i += 1
            gcodes[item.filename] = "\n".join(out).encode()
        for item in zin.infolist():
            if item.filename in gcodes:
                zout.writestr(item, gcodes[item.filename])
            elif item.filename.endswith(".gcode.md5") and item.filename[:-4] in gcodes:
                old = zin.read(item.filename).decode().strip()
                digest = hashlib.md5(gcodes[item.filename[:-4]]).hexdigest()
                zout.writestr(item, digest.upper() if old.isupper() else digest)
            else:
                zout.writestr(item, zin.read(item.filename))
    missing = wanted - {zz for zz, _ in done}
    print("pauses (Z_HEIGHT, seconds blowing):", done + ([("NOT FOUND", sorted(missing))] if missing else []))


if __name__ == "__main__":
    main()
