# Printability-first design rules (FDM, learned on a Bambu P2S)

Design the geometry so it prints cleanly the first time. These rules came from real failures.

## Geometry
- **Cylinder face winding.** `geom.cyl_x` and `geom.cyl_y` orient both side walls and caps
  outward for positive radii, increasing axis bounds, and at least three facets. Adjacent
  triangles traverse each shared edge in opposite directions, as required by the
  [3MF mesh orientation rules](https://github.com/3MFConsortium/spec_core/blob/master/3MF%20Core%20Specification.md#41-meshes).
  Run the self-test in `scripts/test_geom.py` before exporting; slicer verification is still required.
- **No tiny standalone posts/columns.** A 3×3 mm pillar that only touches its neighbours at an
  edge prints as a disconnected island (the slicer starts it in mid-air). Fuse features with a
  real face overlap, or don't add them.
- **No thin tall bars.** Bars < ~10 mm wide at > ~100 mm tall lose quality with height (wobble,
  ringing). For ventilation use a **self-supporting diamond lattice** instead (`diamond_window`
  in geom.py): every hole tops out in a 45° point, so no bridging and no skinny towers.
- **Openings in vertical walls need a 45° peaked (gable) top,** not a flat lintel. A flat top edge
  wider than ~10 mm is an unsupported bridge; a gable is self-supporting. If a flap must cover the
  opening, hinge it at the gable peak so the flap spans the whole pentagon.
- **Wide openings can't use a full gable** — the peak outgrows the wall. Printable alternative:
  45° corner chamfers (~35 mm) up to a short **bridged lintel** (bridging a narrowed span is fine).
- **Size every opening against the ACTUAL object it must pass.** Measure the real object first
  (a "500 ml pouch" is ~140×95×55 mm when filled, not its nominal size). A geometrically elegant
  opening that fails the real object fails the project.
- **Solid connected floors.** For a box, a solid floor prints perfectly (first layers on the
  plate) and gives a big adhesion footprint. Slatted floors risk disconnected islands.
- **Walls ≥ 3.6 mm** for large boxes (stiffness + fewer thin-feature artefacts).

## Hinges (all-printed)
- Pin diameter 8 mm is a good default. Body (fixed) knuckle bore = pin + 0.15 mm (press fit);
  moving knuckle bore = pin + 0.45 mm (free rotation).
- **Print hinge pins ROUND and VERTICAL.** A round rod lying flat touches the bed on a tangent
  line → peels off in ASA. Options: flatten the bottom into a D-profile (breaks "round"), or
  stand it up. Standing it up keeps it round; print **head-down** (a wider head = the tower's
  base), wide brim, slowed outer wall. Caveat: a very tall pin (aspect > ~15:1) can topple —
  fallback is a round pin lying flat **on a raft**.
- Give a pin's retaining head the SAME height as the rod (a box, not a fat cylinder) so it lies
  flush — a taller head props the rod into a floating cantilever the slicer rejects.

## Mounts
- T-slot / dovetail: sliding clearance ~0.4 mm; always print a small fit-test coupon first.
- French-cleat / T-slot mounts should positively capture (a wide head that can't pass the narrow
  mouth), not just rest two faces together.

## ASA process (the material that fights back)
- ASA WARPING is the main enemy on big flat parts (a large body lifted a corner mid-print and
  collided with the toolhead). It is NOT a nozzle-temp problem (260 °C is correct). Anti-warp
  levers, biggest first: **draft_shield enabled**, **bed 100 °C**, **fan 5–20 %** (off for the
  first ~5 layers), **wide brim** (20 mm+ on big parts), `brim_object_gap 0`.
- Bed temp and fan are FILAMENT settings → register them in the per-filament slots of
  `different_settings_to_system` (see gotchas.md #4) or they revert.
- **`overhang_fan_speed` is a hidden ASA killer** — presets ramp fan to 100 % over overhangs,
  which cracks/warps ASA. Cap at ~30 % (filament-scoped → per-filament slot, see gotchas.md #4).
- Physical aids that matter as much as settings: clean the textured PEI with IPA, a glue-stick
  layer, keep the enclosure shut for a warm chamber.
- If a part detaches mid-print it can dislodge the nozzle sock: pause, clear debris, reseat the
  sock before resuming.

## Supports — decide per PART, by geometry
- Check where the part actually sits AFTER its print-orientation transform — don't assume. A flat
  panel with a centred hinge barrel gets propped a few mm off the bed by the barrel → the panel
  floats → support ON. The same barrel placed above the slab → slab lands on the bed → support OFF.
- **Under large flat panels use `normal(auto)`, NOT tree.** Tree fans out sparsely under a flat
  face and peels off mid-print (observed in ASA). Tree is fine for compact internal overhangs
  (slot roofs, caps).
- **`support_threshold_angle` must be ABOVE the design's self-supporting angle.** Designs built
  on 45° features (diamond lattices, gables, chamfers) get buried in micro-supports at the
  default ~35° — they peel and scar the surface. Use ~55° so 45° faces stay free and only
  near-horizontal overhangs get support.
- Orient parts so text/decorative faces point AWAY from supports (supports touch the blank side).
- **No draft shield on plates of tall thin parts** (e.g. vertical pins): the shield is a
  single-wall loop as tall as the tallest object — a bigger topple hazard than the parts.
- Bake the chosen support settings into the delivered file and register them (gotchas.md #4).
  Never leave the toggle to the user — files must be open→slice→print.

## Orientation
- Deliver one `print_N_*.3mf` per part, each pre-oriented flat and (ideally) support-free.
- Floors down / open side up for boxes; flat panels lie on their face; pins stand vertical.
