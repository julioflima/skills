"""Slice a 3MF with the Bambu Studio CLI and report time and filament.

usage: slice.py IN.3mf OUTDIR [--clones N] [--arrange]
  --clones N   total copies of object 1 on the plate (uses --clone-objects)
  --arrange    let Bambu Studio arrange the plate, rotations allowed

Writes OUTDIR/sliced.gcode.3mf (ready to send to the printer / open in Bambu
Studio), OUTDIR/plate_1.gcode and OUTDIR/result.json.
"""
import argparse
import json
import os
import subprocess
import sys
import zipfile

BAMBU = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"


def hms(s):
    s = int(s)
    return f"{s//3600}h{(s%3600)//60:02d}m"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("outdir")
    ap.add_argument("--clones", type=int, default=0)
    ap.add_argument("--arrange", action="store_true")
    a = ap.parse_args()

    os.makedirs(a.outdir, exist_ok=True)
    cmd = [BAMBU]
    if a.clones > 1:
        cmd += ["--clone-objects", str(a.clones - 1)]
    if a.arrange or a.clones > 1:
        cmd += ["--arrange", "1", "--allow-rotations"]
    cmd += ["--slice", "0", "--outputdir", a.outdir, "--export-3mf", "sliced.gcode.3mf"]
    cmd.append(os.path.abspath(a.src))
    print("$", " ".join(cmd), file=sys.stderr)
    r = subprocess.run(cmd, capture_output=True, text=True)
    res_path = os.path.join(a.outdir, "result.json")
    if not os.path.exists(res_path):
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit(f"slicer failed (exit {r.returncode})")
    res = json.load(open(res_path))
    print(f"return_code={res.get('return_code')} {res.get('error_string')}")
    for p in res.get("sliced_plates", []):
        grams = sum(f.get("total_used_g", 0) for f in p.get("filaments", []))
        print(f"plate {p['id']}: model time {hms(p.get('main_predication', 0))}, filament {grams:.1f} g, objects {len(p.get('objects', []))}")
        w = p.get("warning_message")
        if w:
            print("  warning:", w if isinstance(w, str) else "; ".join(w))
    out3mf = os.path.join(a.outdir, "sliced.gcode.3mf")
    if os.path.exists(out3mf):
        with zipfile.ZipFile(out3mf) as zf:
            info = zf.read("Metadata/slice_info.config").decode()
        import re
        pred = re.search(r'key="prediction" value="(\d+)"', info)
        wt = re.search(r'key="weight" value="([\d.]+)"', info)
        if pred:
            print(f"printer estimate (with start/end gcode): {hms(int(pred.group(1)))}, {wt.group(1) if wt else '?'} g")
        print(f"output: {out3mf}")


if __name__ == "__main__":
    main()
