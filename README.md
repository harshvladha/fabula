<div align="center">

<img src="assets/fabula.png" alt="Fabula logo: a print head laying down a glowing letter F" width="220" />

# Fabula

**Skills that teach an AI agent to design a part, write a real Bambu Studio project, and check it before you print.**

[![License: MIT](https://img.shields.io/badge/license-MIT-0aa)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-0aa)
![Made for Bambu Studio](https://img.shields.io/badge/made%20for-Bambu%20Studio-0aa)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-0aa)](CONTRIBUTING.md)

[Quick start](#quick-start) · [Skills](#skills) · [Lessons from real prints](#lessons-from-real-prints) · [Contribute](#contributing)

</div>

---

Ask an assistant for a 3D print and you usually get a bare STL. Bambu Studio then loads
"geometry only", and the colours, supports and settings are gone. Fabula covers the rest of the way:

```mermaid
flowchart LR
    A["Idea or image"] --> B["Printable geometry"]
    B --> C["Project 3MF<br/>colours, supports, settings"]
    C --> D["Check<br/>slice it as the app would"]
    D --> E["Print"]
    E -- "what failed becomes a rule" --> B
```

It works with Claude Code, or any assistant that can read a skill folder and run Python.

## Skills

| Skill | What it does | Tested on |
|---|---|---|
| [`bambu-print`](skills/bambu-print/) | Builds parts with a small NumPy geometry kit, writes **Bambu Studio project 3MFs** with settings, colours and supports inside, and checks each file by slicing it. | Bambu Lab P2S, 0.4 mm nozzle, AMS, PLA and ASA |
| [`image-to-3d`](skills/image-to-3d/) | Turns a **photo, logo or lettering** into clean printable solids: segment, trace, mesh, split to fit the bed, add mounting. Hands over to `bambu-print` for the final file. | One 450 mm nameplate project |

## Quick start

**With an AI agent:** point its skills directory at `skills/<skill-name>/`, or zip that folder as
`<skill-name>.skill` and import it. Then ask for what you want: *"Make me a wall hook for a 30 mm
pole, in black PLA."*

**With plain Python**, from the repository root:

```bash
pip install numpy
```

```python
import sys; sys.path.insert(0, "skills/bambu-print/scripts")
import geom, bambu3mf

m = geom.Mesh()
m.add(*geom.box(0, 0, 0, 40, 40, 40))
V, F = m.arrays()
bambu3mf.write_bambu_3mf("cube.3mf", [{"name": "cube", "parts": [("cube", V, F, 1)]}])
```

**Check the file** (needs Bambu Studio; tested on macOS with version 2.9.2):

```bash
python3 skills/bambu-print/scripts/check_3mf.py cube.3mf --detect-supports
```

It reports time, grams per filament, the settings the app will replace on load, how much support Bambu
Studio would add, and long first-layer jumps that can stop an outline from sticking.

> The bundled profile is for a **P2S with PLA in slots 1-2 and ASA in 3-4**. Change it for your own
> printer and filament before you print.

## Lessons from real prints

Each rule in the references came from something that went wrong. A few of them:

| What happened | The rule now |
|---|---|
| A tray's outline curled up twice. The nozzle was flying 290 mm across the plate before starting it. | Start the outline beside the skirt (`SEAM_CORNER`), limit travel speed, measure the jump. |
| A thin clip came off mid-print, leaving its brim behind. | Join the brim to the part and print thin parts slowly. |
| "No supports needed" was true only because supports were switched off. | Ask Bambu Studio how much support it would add (`--detect-supports`). |
| Black PLA was printing with ASA density, flow and cooling. | Copy one slot's material settings to every slot that holds the same material (`UNIFORM_SLOT`). |
| Settings looked right in the file and changed when the app opened it. | Register every override, and list what the app will still replace. |

The full set: [printability rules](skills/bambu-print/references/printability.md) and
[Bambu 3MF traps](skills/bambu-print/references/gotchas.md).
Nozzle blocked or motor overloaded? See [clearing a jam](skills/bambu-print/references/jams.md).

**Where they come from:** a door-hung basket in ASA (printed), a bonsai coaster holder in PLA (printed),
a drawer organizer in PLA (first parts printed, the rest in progress), and a folding laptop stand (designed and
sliced, not printed yet). Rules that are only calculated say so.

## Repository map

```
skills/bambu-print/     SKILL.md, scripts (geom, bambu3mf, check_3mf, test_geom), references
skills/image-to-3d/     SKILL.md, scripts (trace, mesh, solids, text), reference
fabula.skills.json      machine-readable index of the skills
AGENTS.md               how an AI agent should use and extend this repo
```

This repo holds skills only. Models and print files (`*.stl`, `*.3mf`, `*.step`, ...) are kept out by `.gitignore`.

## Contributing

People and AI agents are both welcome. Useful things to send: another printer profile, a lesson from
a failed print, a self-test, or a fix. Start with [`CONTRIBUTING.md`](CONTRIBUTING.md), or
[`AGENTS.md`](AGENTS.md) if you are an agent.

## Safety

Printers have hot surfaces and moving parts, and ASA/ABS needs ventilation. Open every generated file in your
slicer, check it against your own printer and filament, and supervise the print. You decide whether a printed
part is fit for its use. Please read [`DISCLAIMER.md`](DISCLAIMER.md).

## License

Code and docs are [MIT](LICENSE), provided as is, without warranty. The bundled
`project_settings_template.json` is a Bambu Studio profile export (© Bambu Lab / Bambu Studio), used as a
settings base.
