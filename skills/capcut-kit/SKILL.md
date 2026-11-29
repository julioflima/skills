---
name: capcut-kit
description: Drive CapCut on macOS from the CLI - build/edit drafts by writing their JSON directly (replay, add-overlay, add-text, graphics, transform, keyframe) and drive the open editor via the accessibility tree (open, seek, split, trim, play, export, shot). Use whenever the user wants to edit video in CapCut, assemble a cut from an EDL/cuts.json, add captions or overlays to a draft, or export a CapCut project.
---

# CapCut Kit

Installed at `~/projects/capcut-kit`. Run every command from there:

```bash
cd ~/projects/capcut-kit && uv run capcut-bridge.py <command> ...
```

Run it with no arguments for the full command list.

**Before doing anything, read these in the kit:**
- `~/projects/capcut-kit/README.md` — the two lanes (file vs. live), the full
  command list, and the hard rules that fail silently if skipped.
- `~/projects/capcut-kit/INPUT-CONTRACT.md` — shape of `cuts.json` and
  `graphics-plan.json` (inputs to `replay` and `graphics`).
- `~/projects/capcut-kit/presets/` — the two caption looks.

Do not improvise around the README's hard rules (quit CapCut before file-lane
writes, keep footage under `~/Movies`, only ADD to a hand-edited draft, never
click through the post-export share screen).

Note: `capcut-templates/` is not in the repo — `add-text` and `graphics` need
it and will fail until those three material stubs are sourced from a real
draft's `draft_content.json` (README explains how). All other commands work.
