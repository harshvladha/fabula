# Fabula

Open-source **skills for 3D printing** — reusable capabilities that teach an AI agent
(Claude / Claude Code / Cowork) to design printable parts and, crucially, to deliver
**final, directly-printable Bambu Studio project files** instead of plain geometry that
loses its settings on import.

> This repo is **skills only**. 3D models and print files are intentionally not published
> here yet (see `.gitignore`).

## Skills

### `bambu-print`
Generate final, open→slice→print `.3mf` **Bambu Studio projects** for Bambu Lab printers
(default profile: **Bambu Lab P2S**, 0.4 mm, AMS), plus the part geometry itself.

What it gives an agent:
- **`scripts/geom.py`** — a tiny pure-NumPy solid-geometry kit (box, cylinder, tube,
  triangular prism, a self-supporting diamond vent lattice, binary-STL writer). No CAD
  libraries required, so it runs in locked-down sandboxes. Parts are built by *unioning*
  watertight primitives — the slicer unions overlapping solids, so no boolean CSG is needed.
- **`scripts/bambu3mf.py`** — `write_bambu_3mf(...)`, a Bambu Studio **project-3MF writer**
  reverse-engineered against a real P2S file. Bakes in printer/filament/process settings,
  per-part filament (colour) assignment, auto-tree supports, and an ASA anti-warp preset —
  and registers every override in `different_settings_to_system` so Bambu actually keeps them.
- **`references/gotchas.md`** — the five Bambu 3MF file-format traps that make a hand-written
  file silently fail (empty plate = missing `_rels`; sunk parts = centre-placement; ignored
  colours = per-part extruder; discarded settings = `different_settings_to_system`; dropped
  objects = magic UUIDs), plus the "you can't verify without opening Bambu" reality.
- **`references/printability.md`** — design rules learned from real failures (no thin tall
  bars → diamond lattices; 45° peaked openings; round hinge pins printed vertical; ASA warping
  levers; orientation).

## Install

**As a Claude / Cowork skill:** zip the `skills/bambu-print` folder into `bambu-print.skill`
(the folder as the top entry) and use your client's *Save skill* / import flow. Or point your
agent's skills directory at `skills/bambu-print`.

**As plain scripts:** `pip install numpy`, then `import geom, bambu3mf` from
`skills/bambu-print/scripts/` and call `write_bambu_3mf(...)` (see its docstring and `SKILL.md`).

## Notes & credits
- `scripts/project_settings_template.json` is a **Bambu Studio P2S profile export** used as the
  settings base (© Bambu Lab / Bambu Studio). The skill code and docs are MIT-licensed (see
  `LICENSE`). Adjust the AMS/filament layout for your own printer before use.
- Contributions of new printer profiles or skills welcome.
