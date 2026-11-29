"""Stack copies of the model on Z inside one object, separated by an air gap.

The copies stay in the same object, so Bambu Studio keeps them floating at
their heights instead of dropping them to the bed. Everything else in the 3MF
(printer, filament and process settings) is kept.

usage: stack_3mf.py IN.3mf OUT.3mf --levels N [--gap 0.2] [--max-height 256] [--scale-z 0.333]
                    [--set key=value ...]
       --scale-z flattens each copy (quick separation tests); --set overrides
       project settings, e.g. --set enable_support=1 --set support_on_build_plate_only=0
       --levels 0 picks the most levels that fit under --max-height.
"""
import argparse
import re
import zipfile

import numpy as np

from mesh3mf import TRI_RE, VERTEX_RE, mesh_files, parse_mesh

ITEM_Z_RE = re.compile(r'(<(?:item|assemble_item)\b[^>]*?transform="(?:[-\d.eE+]+ ){11})([-\d.eE+]+)(")')


def fmt(x):
    return f"{x:.6f}".rstrip("0").rstrip(".")


def stack_mesh(data: bytes, levels: int, gap: float, scale_z: float = 1.0):
    v, t = parse_mesh(data)
    v[:, 2] *= scale_z
    zmin, zmax = v[:, 2].min(), v[:, 2].max()
    h = zmax - zmin
    total = levels * h + (levels - 1) * gap
    shift = (total - h) / 2  # keep the stacked mesh centered on the same origin
    verts, tris = [], []
    for k in range(levels):
        off = k * (h + gap) - shift
        vv = v.copy()
        vv[:, 2] += off
        verts.append(vv)
        tris.append(t + k * len(v))
    V, T = np.vstack(verts), np.vstack(tris)
    vtxt = "\n".join(f'     <vertex x="{fmt(a)}" y="{fmt(b)}" z="{fmt(c)}"/>' for a, b, c in V)
    ttxt = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in T)
    s = data.decode()
    s = re.sub(r"<vertices>.*?</vertices>", lambda _: f"<vertices>\n{vtxt}\n    </vertices>", s, flags=re.S)
    s = re.sub(r"<triangles>.*?</triangles>", lambda _: f"<triangles>\n{ttxt}\n    </triangles>", s, flags=re.S)
    return s.encode(), h, total, shift


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--levels", type=int, required=True)
    ap.add_argument("--gap", type=float, default=0.2, help="air gap between copies, mm (use a multiple of the layer height)")
    ap.add_argument("--max-height", type=float, default=256.0)
    ap.add_argument("--scale-z", type=float, default=1.0)
    ap.add_argument("--set", action="append", default=[], help="project setting override key=value")
    a = ap.parse_args()

    with zipfile.ZipFile(a.src) as zin:
        meshes = mesh_files(zin)
        if len(meshes) != 1:
            raise SystemExit(f"expected exactly one mesh object, found {len(meshes)}: {meshes}")
        v, _ = parse_mesh(zin.read(meshes[0]))
        h = (v[:, 2].max() - v[:, 2].min()) * a.scale_z
        levels = a.levels or int((a.max_height + a.gap) // (h + a.gap))
        total = levels * h + (levels - 1) * a.gap
        if total > a.max_height + 1e-6:
            raise SystemExit(f"{levels} levels = {total:.2f} mm, above the {a.max_height} mm limit")
        h0 = v[:, 2].max() - v[:, 2].min()
        # placements keep the bottom on the bed: the center moves by half the change in height
        shift = (total - h0) / 2

        with zipfile.ZipFile(a.dst, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == meshes[0]:
                    data, h, total, _ = stack_mesh(data, levels, a.gap, a.scale_z)
                elif item.filename == "Metadata/project_settings.config" and a.set:
                    import json
                    cfg = json.loads(data)
                    changed = []
                    for pair in a.set:
                        key, value = pair.split("=", 1)
                        old = cfg.get(key)
                        cfg[key] = [value] * len(old) if isinstance(old, list) else value
                        changed.append(key)
                    # Bambu Studio (GUI) resets every process key NOT listed here to the system
                    # preset when it opens the project; index 0 is the process preset.
                    diff = cfg.get("different_settings_to_system") or [""]
                    keys = [k for k in diff[0].split(";") if k] + [k for k in changed if k not in diff[0].split(";")]
                    diff[0] = ";".join(keys)
                    cfg["different_settings_to_system"] = diff
                    data = json.dumps(cfg, indent=4).encode()
                elif item.filename in ("3D/3dmodel.model", "Metadata/model_settings.config"):
                    s = data.decode()
                    if item.filename == "Metadata/model_settings.config" and a.set:
                        extra = "".join(f'\n    <metadata key="{k}" value="{v}"/>' for k, v in (pair.split("=", 1) for pair in a.set))
                        s = re.sub(r'(<object id="\d+">\s*<metadata key="name" value="[^"]*"/>)', lambda m: m.group(1) + extra, s, count=1)
                    # only items whose z is non-zero are placements; volume-level ones stay at 0
                    s = ITEM_Z_RE.sub(lambda m: m.group(1) + (fmt(float(m.group(2)) + shift) if abs(float(m.group(2))) > 1e-9 else m.group(2)) + m.group(3), s)
                    data = s.encode()
                elif item.filename.startswith("Metadata/plate_") and item.filename.endswith(".gcode"):
                    continue  # stale sliced output
                zout.writestr(item, data)
    print(f"levels={levels} part_height={h:.2f}mm gap={a.gap}mm total_height={total:.2f}mm -> {a.dst}")


if __name__ == "__main__":
    main()
