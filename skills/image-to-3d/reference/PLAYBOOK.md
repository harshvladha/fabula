# Image → 3D Print: The Playbook (human edition)

How to turn any 2D image into a quality 3D print — distilled from a real project
(photo of a hand-made calligraphic metal house sign → 450 mm printed replica with
LED halo). The machine-readable version is this skill's `SKILL.md`; this file is the
same knowledge written for the human running the project.

## The one rule that matters

**Quality is decided by the source image, not by the 3D software.**
Every hour spent improving the input saves five fighting the output.

## Requirements checklist (before any modeling)

| Requirement | Threshold | If it fails |
|---|---|---|
| Resolution | ≥250 px per 100 mm of print (2500+ px ideal for 450 mm) | Ask for HD photo or AI-upscale. A 700 px source = visibly wobbly curves. MAKE OR BREAK. |
| Separability | Subject clearly distinct from background | Ask for a flat-silhouette version (below). MAKE OR BREAK. |
| Perspective | Near-frontal | Re-shoot or accept distortion |
| Completeness | Nothing important occluded/cropped | Missing parts must be invented |

## The silhouette shortcut (the single biggest lesson)

Photos bake in shadows, sheen, and texture; same-material relief (metal digits on a
metal plate) is flatly impossible to separate. Instead of fighting it, ask an AI image
tool (Gemini/GPT-image/etc.):

> "Show only the [lettering], flat 2D silhouette, single solid dark colour on plain
> white background, no shadows, no 3D depth, complete shapes."

In this project, days of segmentation engineering collapsed into a single threshold
the moment this image existed. Do this FIRST, not as a last resort.

## The pipeline (what actually ships)

1. **Separate** subject from background → clean black/white mask. Tools in order:
   silhouette image; colour channels (R−B for warm metals on grey); black top-hat for
   uneven light; per-region thresholds. Inspect visually after every operation.
2. **Vectorize with potrace** — converts the mask to smooth bezier curves (the same
   engine behind professional auto-trace). Never build geometry from raw pixels.
3. **Mesh as single-shell manifold solids** — one closed surface per part; blind
   mounting bores and multi-height plates built into the same shell. Validate: every
   edge shared by exactly two triangles (this is exactly what Bambu Studio checks).
4. **Split for the bed** at the thinnest stroke crossings; hide joints behind backing
   elements; zero-kerf cuts butt-glue invisibly. Floating dots/accents become raised
   relief on the backing plate.
5. **Mounting**: Ø2 blind holes + 1.75 mm filament pins for thin lettering;
   counterbored M4 + printed standoffs for plates and floating/halo looks.
6. **Deliver as Bambu 3MF** with settings embedded per-object (project-level configs
   are silently ignored unless complete): 0.16 mm, 4 walls, 15 % gyroid, no brim, no
   supports, textured PEI, top-surface ironing for glassy faces, filament change at
   relief height for two-tone plates.

## Process discipline

- Show the user labelled A/B/C visual options at every design fork; approve, then build.
- Render and inspect after each geometric step — meshing failures are silent.
- New better source mid-project → re-trace everything; never splice two sources.
- Battery LED tip for unwired walls: COB strip + light-sensor-with-timer controller;
  pure dusk-to-dawn drains a 10 Ah bank nightly, a 4 h timer gives 2–3 nights, PIR weeks.
