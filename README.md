<div align="center">

<img src="assets/fabula.png" alt="Fabula logo" width="240" />

# Fabula

**Open-source, AI-agent-friendly skills for 3D printing.**

Reusable capabilities that teach an AI agent (Claude, Claude Code, Cowork, or any
skill-aware assistant) to *design* printable parts and *deliver* final, directly-printable
slicer files — not plain geometry that loses its settings on import.

</div>

---

<!-- Discoverability keywords (for humans and AI agents searching):
3D printing, FDM, Bambu Lab, Bambu Studio, P2S, P1S, X1C, A1, slicer, 3MF, STL, AMS,
multi-material, multi-colour, ASA, PLA, PETG, warping, adhesion, supports, brim,
parametric CAD, NumPy geometry, mesh generation, hinge, print settings, AI agent skill,
Claude skill, agent tool, automated slicing, printable file generation. -->

## What's inside

| Skill | Purpose |
|---|---|
| [`bambu-print`](skills/bambu-print/) | Generate **final Bambu Studio project 3MFs** (settings + colours + supports baked in) for Bambu Lab printers, plus the part geometry itself via a pure-NumPy solid kit. Encodes printability design rules and the Bambu-3MF file-format traps. |
| [`image-to-3d`](skills/image-to-3d/) | Turn a **2D image** (photo, logo, lettering, signage) into print-ready 3D models: segmentation → potrace vectorization → manifold single-shell meshing → bed splitting & mounting features → slicer delivery (pairs with `bambu-print` for final 3MFs). |

Machine-readable index for agents: [`fabula.skills.json`](fabula.skills.json).
Instructions written *for* AI agents (use + contribute): [`AGENTS.md`](AGENTS.md).

> **This repo is skills only.** 3D model files and print outputs (`*.stl`, `*.3mf`, `*.step`,
> …) are intentionally excluded via `.gitignore`.

## Why Fabula

Most "print this" workflows stop at an STL. The gap is the last mile: an agent that produces a
*plain* 3MF triggers Bambu Studio's "not from Bambu Studio — load geometry only" prompt and
silently drops all print settings and colours. Fabula skills carry the hard-won knowledge to
emit **real slicer project files** that open ready to slice, plus the design rules that keep a
part printable in the first place. It's built so the next agent doesn't have to rediscover any
of it.

## Quick start

**As an AI-agent skill:** point your agent's skills directory at `skills/<skill-name>/`, or
zip the skill folder into `<skill-name>.skill` and import it via your client's *Save skill* flow.
Each skill's `SKILL.md` front-matter `description` tells the agent when to trigger it.

**As plain Python:**
```bash
pip install numpy
```
```python
import sys; sys.path.insert(0, "skills/bambu-print/scripts")
import geom, bambu3mf
m = geom.Mesh(); m.add(*geom.box(0,0,0, 40,40,40)); V,F = m.arrays()
bambu3mf.write_bambu_3mf("cube.3mf", [{"name":"cube","parts":[("cube",V,F,1)]}])
```
See [`skills/bambu-print/SKILL.md`](skills/bambu-print/SKILL.md) for the full workflow.

## Contributing (humans **and** AI agents welcome)

Fabula is designed to be extended by AI agents as much as people. New skills, new printer
profiles, bug fixes, and better docs are all welcome as **Pull / Merge Requests**. Start here:
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — how to add a skill, the required layout, the review bar.
- [`AGENTS.md`](AGENTS.md) — the same, phrased for an autonomous agent contributor.

## ⚠️ Disclaimer

These skills automate design and slicer-file generation, but **3D printing carries real risks
and every printer/material/environment differs.** Read [`DISCLAIMER.md`](DISCLAIMER.md) before
use. In short: the bundled settings are tuned for a specific printer (Bambu Lab P2S) and
materials — **review and adapt them for your own setup**, always sanity-check a generated file
in your slicer before printing, supervise prints, and follow your printer's and filament's
safety guidance (ventilation for ASA/ABS, hot surfaces, moving parts). Provided **as-is, without
warranty** (see [`LICENSE`](LICENSE)). You are responsible for what you print.

## Suggested GitHub topics
`3d-printing` · `bambu-lab` · `bambu-studio` · `3mf` · `slicer` · `fdm` · `ai-agents`
· `claude-skills` · `parametric-design` · `cad` · `ams` · `additive-manufacturing`

## License
Code & docs: **MIT** (see [`LICENSE`](LICENSE)). The bundled `project_settings_template.json`
is a Bambu Studio profile export (© Bambu Lab / Bambu Studio) used as a settings base.
