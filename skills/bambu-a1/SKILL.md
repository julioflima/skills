---
name: bambu-a1
description: Bambu Lab A1 3D printing toolkit — inspect 3MF/STL files, count how many copies fit (bed packing and Z stacking), build stacked 3MF files with a separating gap, and slice locally with the Bambu Studio CLI to get real print time and grams. Use whenever the user mentions their Bambu A1, a .3mf/.stl to print, how many pieces fit on the plate, stacking prints on Z, print time or filament use, or slicing.
---

# Bambu A1 toolkit

The user prints on a **Bambu Lab A1** (0.4 nozzle, bed slinger). Bambu Studio is installed at
`/Applications/BambuStudio.app` (CLI binary `Contents/MacOS/BambuStudio`, v02.09). Never answer
print time or grams from guesswork: slice with the CLI.

Run scripts with the skill's venv (numpy + pillow):

```bash
PY=~/.claude/skills/bambu-a1/.venv/bin/python; SK=~/.claude/skills/bambu-a1/scripts
```

Copy downloaded models to a scratch folder first (file names with spaces break nothing, but keep
originals untouched).

## Scripts

| Script | What it does |
| --- | --- |
| `$PY $SK/inspect_3mf.py F.3mf` | printer + process settings, size, volume, flat top/bottom areas (tells if it stacks) |
| `$PY $SK/pack_footprint.py F.3mf --spacing 2 --png out.png` | how many copies fit on the 256×256 bed using the real outline with rotations |
| `$PY $SK/stack_3mf.py IN.3mf OUT.3mf --levels N --gap 0.2` | N copies stacked in Z inside one object (settings kept). `--levels 0` = max that fits |
| `$PY $SK/slice.py IN.3mf OUTDIR [--clones N]` | slices with Bambu Studio CLI; prints time, grams, warnings; writes `sliced.gcode.3mf` |

| `$PY $SK/cool_pause.py IN.gcode.3mf OUT.gcode.3mf --at 4.6 5.0 --seconds 45` | after slicing, before each listed layer: nozzle to 170 °C, fan 100%, head 5 mm above the part sweeping over its footprint, then reheats parked at X5; fixes the .md5 |

The A1 part fan is on the toolhead: parking the head away does NOT cool the part. Forced
cooling means keeping the head over the part (raised, nozzle cooled so it doesn't ooze on it).

For stacks, pause before the layer printed on top of each piece and before the first layer of
the next piece (find them with `grep '^; Z_HEIGHT:'` in the plate gcode).

`slice.py --clones N` clones object 1 to N copies and auto-arranges with rotations. For stacked
towers: build the stack with `stack_3mf.py`, then `slice.py --clones <columns>`.

## A1 limits

- Build volume 256 × 256 × 256 mm. Bambu Studio puts the model center (not bottom) at the item's
  transform Z — `stack_3mf.py` handles that.
- Bed slinger: tall, thin towers wobble as the bed moves in Y. Above ~100–130 mm of thin
  features, recommend slower outer walls, brim, or fewer levels.
- Always check filament: 1 kg spool. Multiply grams per piece from a real slice.

## Why Z stacking works (any FDM printer/slicer, not Bambu-specific)

Layers bond by thermal welding: (1) intimate contact — the nozzle sits one layer height above
the previous layer and squashes the hot bead onto it; (2) polymer chains diffuse across the
interface (reptation) while it stays above the glass transition; weld strength grows ~t^1/4.
Leave one layer of air and both factors collapse: the bead is laid as a bridge in the air
(no squish, fan-cooled), only sags onto the lower surface with tiny contact area and little heat,
so it tacks instead of welding. This is exactly the support "top Z distance" every slicer has
(Cura: Support Top Distance; PrusaSlicer: Top contact Z distance; Bambu/Orca: Top Z distance),
default ≈ one layer height. A different interface material (PLA vs PETG) goes further: the
polymers are immiscible, chains don't interdiffuse, so the bond is near zero. Stacking in Z is
standard in SLS/MJF (powder supports the parts); in FDM it's a known trick ("stack printing").

## Z stacking — what has been verified

Tested on the Flexi Rex (13 mm tall, identical flat top and bottom), 0.2 mm layers:

- **Gap = exactly one layer (0.2 mm)** slices fine. In the G-code the last layer of the lower
  piece is `Top surface` at Z 13.0, **there is no layer at 13.2**, and the upper piece starts at
  13.4 as `Bridge` + `Overhang wall`. So the slicer does NOT fill the gap; the upper part is
  bridged over a 0.2 mm air gap — the same distance Bambu uses by default for
  `support_top_z_distance` (0.2), which is what makes normal supports peel off.
  The slicer warns "floating cantilever" — expected, ignore.
- **Gap 0.4 mm fails** ("Object can't be printed for empty layer between 13 and 13.6").
  Bigger gaps need real supports or an interface material.
- Underside of upper pieces comes out bridge-rough (slightly stringy), like a supported surface.
- Cleaner separation needs a second material at the interface (AMS lite): PETG or Bambu
  "Support for PLA" between PLA parts; with a support material Bambu allows top Z distance 0.
- Always confirm with a 2–3 level test print before a full-height stack.
- **Real result (2026-11): the 0.2 mm single-material gap FUSED the Flexi Rex copies.** Don't
  recommend it again for PLA-on-PLA.
- Gaps > 1 layer only slice with supports enabled (otherwise "empty layer" error; manual support
  without enforcers also fails). Working recipe (sliced, not yet printed): gap 1.0 mm,
  `enable_support=1`, `support_type=normal(auto)`, `support_on_build_plate_only=0`,
  `support_threshold_angle=5`, `support_interface_top_layers=2`, `support_interface_bottom_layers=0`,
  `support_object_xy_distance=2.0` → a support sheet fills the gap (Support/Transition/Interface)
  with 0.2 mm air under dino 2, and the only other support is a fence around the outline from
  the bed (not inside joints). xy 0.35 (default) lets supports into narrow joint gaps.
- Gap 0.4 mm (2 layers) with the same support settings: the slicer puts 1 interface layer
  directly on the lower piece (bonded to it) + 0.2 mm air under the next piece. Upper piece
  releases easily; the interface sheet stays on the lower piece's top and must be peeled.
  0.6 mm is the minimum for air on both sides of the sheet.
- `--scale-z` flattens copies for quick tests; keep the result a multiple of the layer height
  (13 mm → 4.4 mm = 0.338462). Flattening makes slopes 3× shallower: joints of print-in-place
  toys won't articulate in such a test; it only tests separation.
- Field reports (Multiboard "Ironing Stack" files on Thangs, Gridfinity stack baseplates on
  Printables): single-material 0.2 mm gap works but can be hard to split — people pry with a
  screwdriver and have snapped thin features. Helpers: ironing on the top surface of each piece,
  gap 0.25 mm, disable thick bridges; or a PETG / Support-for-PLA interface layer (most reliable).
  Thin, articulated parts (flexi toys) are the risky case for prying.

To check a sliced stack yourself:

```bash
awk '/^; Z_HEIGHT:/{z=$3} /^; FEATURE:/{f=$0; sub("; FEATURE: ","",f)} /^G1 .*E[0-9.]+/{ if (z>=LO && z<=HI) c[z" | "f]++ } END{for(k in c) print k, c[k]}' LO=12.6 HI=13.8 OUTDIR/plate_1.gcode | sort -n
```

## CLI notes

- `--slice 0` slices all plates; `--export-3mf name.gcode.3mf` writes a file the printer accepts
  (Bambu Studio / Handy "print" on it). `result.json` in the outdir has `main_predication` (model
  time, s) and per-filament grams; `Metadata/slice_info.config` inside the 3MF has the printer's
  `prediction` (includes start gcode/heat-up).
- `--clone-objects`, `--arrange 1 --allow-rotations`, `--info` work. `--export-png 0` together with `--export-3mf` returns code -2 (invalid parameters): do not combine them.
- macOS: there is no `timeout` command; run the binary directly.
