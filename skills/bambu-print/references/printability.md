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
- **Large PLA parts without a brim: add a 2-loop skirt and slow the first layer.** Real failure: a
  231 × 186 mm tray started straight on its outline at 50 mm/s and the first centimetres curled up
  at the seam corner. Changed to `skirt_loops 2`, outline 25 mm/s, infill 50 mm/s, plate 65 °C for
  layer 1. Clean the plate first; edges get touched the most.
- **Then check where the outline starts.** With the skirt the same corner lifted again: the skirt ended
  at one corner and the outline started at the opposite one, 290 mm away. The nozzle oozes on such a
  jump and the new line starts weak. Set `bambu3mf.SEAM_CORNER` (paints the seam at the front-left
  corner) so the outline starts beside the skirt's end, limit `travel_speed` to 300 and set
  `first_x_layer_fan_speed 0`. The outline then stuck on the next try and the whole tray printed well.
  `infill_direction 315` also starts the floor at that corner; measure it in the G-code. This part is only sliced: the
  tray that printed still used 45, and its floor stuck after a 230 mm jump at 300 mm/s.
  On a rounded corner make `SEAM_CORNER` larger than the corner radius: only triangles fully inside that square are
  painted. On 5 mm corners a value of 2 painted no wall, and four PLA trays still had 166-221 mm jumps before a layer-1
  wall. A value of 9 cut that to 5-6 mm (sliced only, not printed).
  For a row of long narrow parts use `bambu3mf.zigzag(containers)`: alternate parts start at opposite ends,
  so layer 1 has no long jumps (nine dividers: 560 mm of jumps down to 0; not yet printed).
  Turning the part 180° does not help: the slicer picks the corner by plate position. A long jump is
  a risk, not a certain failure: small flat parts with 150-215 mm jumps stuck fine on the same printer.
- **When the slicer picks the start itself (sliced only, laptop stand parts).** Painted seams work only on the real
  layer-1 outline: points slightly off it were ignored, so snap them to the outline of the sliced layer. On a honeycomb tray the
  slicer always began in the middle. A loose dot, 6 mm wide and one layer thick, in the cell nearest the centre now takes
  the 153 mm jump, and the tray starts 8 mm from it. `check_3mf.py` still warns, because it also counts the jump to the dot.
- **Keep the ends of long narrow parts away from the plate edge.** Real failure (white PLA, textured PEI, P2S):
  a 227 mm divider with a 5 mm brim ended 10 mm from the front edge. The first brim line pulled loose at that
  end, in the U-turn, at 25 mm/s and 65 °C, and every later line tangled in it. Five shorter parts further in
  stuck on the same layer. Cause not proven: cooler edge or finger grease. New layout: part on the diagonal, ends about
  40 mm inside, brim at 15 mm/s. **Update:** with this layout the brim stuck twice. The first of those runs stopped when the
  filament jammed (jams.md). The second had a freshly cleaned plate, and the whole first layer went down flat from end to end. The
  finished part is not confirmed yet, and position, speed and cleaning all changed, so we cannot say which one helped. `bambu3mf.py` takes `pos` and `infill` per part
  for this. If one part fails on a full plate, pause and use Bambu's skip-object button; the others can finish.
- **Thin upright parts (1–2 mm legs, clips, springs, dividers) need their own process settings,**
  in PLA too. Real failure: a 28 mm tall clip with a 1 mm finger came off the plate at stock speeds
  (190–260 mm/s) with `brim_object_gap 0.1`; the brim stayed behind as an empty outline. Changed to
  `brim_object_gap 0`, `elefant_foot_compensation 0`, walls and infill 60–80 mm/s, lower
  acceleration and travel speed. A plate of the same clips then printed cleanly. Check in the G-code that the brim line
  really touches the wall: line spacing should be about one line width. Clean the plate first. A brim
  fused like this does not snap off; it has to be cut with a blade.
- **Leaning branches and arms: about 43° from vertical, and widen slowly.** A branch fails where it
  leans further or suddenly gets thicker, such as a socket at its tip. Steeper branches and a long tapered
  flare cut the support Bambu Studio wanted from 18 g to 0 g at its normal setting. Rounding the thin
  ridges on the underside made it worse. The printed tree still had supports on as a safety net.
- **Shallow trays: one 0.6 mm wall line can be enough.** `wall_loops 1`, `outer_wall_line_width 0.6`, 15 % gyroid and 4 bottom
  layers cut a 231 x 186 x 40 mm PLA tray with 1.6 mm fluted walls from 6 h 37 and 197 g (three wall loops) to 3 h 59 and 154 g,
  both slicer figures. The lighter version printed well. Its strength in use is not tested. For big boxes keep the thicker walls above.
  Pick the wall thickness to match: with these settings four PLA boxes with flat 1.8 mm walls took more plastic than the
  same boxes with decorative flutes (508 g against 482 g of wall). At 1.2 mm, two 0.6 mm lines, they
  took 377 g. Slicer figures only; strength of 1.2 mm walls up to 100 mm tall is not tested.
  For light drawer boxes, model a two-line wall at the width two lines really cover, about 2 x line width - 0.04 mm at 0.2 mm
  layers: 0.86 mm for 0.45 mm lines. A 0.84 mm wall with 0.42 mm lines used the same plastic as a 0.80 mm one, which points to a hairline gap.
  0.86 mm walls and a 1.0 mm floor (from 1.6) cut a five-piece set from 741 g to 485 g (sliced only, not printed).
- **Pretty flat parts: colour by height.** Full layers of one colour, then another, need only one change
  per colour boundary for the whole plate. A 4.2 mm two-tone coaster with raised veins needed two changes for three
  coasters. Print it flat, face up, with ironing on the top; the back takes the plate's texture.
- **Raised name on the front of a box: print the box on its back, in one piece.** We first made a flat name panel that slid into
  a frame, so the letters could face up. The user asked why it was not one body, and was right: laid on its back, the front wall
  prints last and the letters still face up. For a 104 x 98 x 54 mm PLA pencil stand this cut 107 g to 93 g and removed an untested
  joint. The front wall becomes a roof over the open compartments, so slope the inside corners behind it at 45 degrees: 20 mm slopes cut
  a 49 mm span to 9 mm. Bambu Studio's detector still asked for 6.7 g of support there (15 g with 12 mm slopes). With each colour of the
  artwork at its own height there are three colour changes, all in the last 2 mm, so we left out the prime tower, which would have
  grown as tall as the box. Sliced only, not printed: the bridge and the colour changes without a tower are unproven.
- **Different body colours do not share a plate well.** Three such stands standing side by side, one colour each, sliced to 37 h and
  645 g, against about 8 h and 241 g as three separate prints. Printing them one after another on one plate was refused: too close.

## Joints that click or slide
- **A soft click that worked first time (PLA, printed):** a flat stalk 11 mm wide and 4.2 mm thick, split
  into two prongs by a 6 mm slit, with a 0.65 mm bump on each side. The slot is 0.6 mm wider and
  0.4 mm thicker than the stalk, with matching dents 0.15 mm larger in radius and a flared mouth. Insertion is
  about 19 mm, so it still holds if the click wears. Print the stalk flat so the prongs bend along the layers.
- **Test the fit with a small piece first.** A 26-minute slot proved the joint before a 6.6-hour print.
  Better still, make the first real part the test, in its final colour, so nothing is thrown away. Let it cool
  before judging: warm plastic fits differently.
- **A springy watch cuff that worked first time (PLA, printed, one watch tried):** an open C, 1.8 mm thick and 52 mm
  wide, with an oval outline 62 x 43 mm, 172 mm around if it were closed, and a 24 mm opening. It is printed standing
  on its side, so it bends along the layers. The calculated bending strain is about 0.4 %. Long-term grip is not known yet.
- **Give a slide-down dovetail a floor.** Two PLA trays joined by vertical dovetails open at both ends slid apart when
  lifted: the joint held them sideways only. At 0.35 mm clearance per side it was also slightly loose (printed, one pair).
  The fix is a 0.6 mm floor under each pocket and 0.25 mm clearance; it is only sliced, not printed. The floor lifts the
  mating part by its thickness, and holds only when the pair is lifted by the part with the pockets. Think twice before
  adding a click catch just above the pocket: the wall there is stiffened by the pocket sides and may not flex enough.
- **Explain how it holds.** "It slides into a slot" and "it clicks" are different products to the user. Ask.

### Check every joint before the first print
From a drawer organizer in PLA, where one printed insert turned out loose after eight copies were made. The causes were
found by calculation; the corrected part has not been printed yet.

- **Push each part against its neighbours in the assembled model** and note the free play in each direction. An overlap
  check alone passes a part that is far too loose. Here most joints had about 0.25 mm each way and the bad one 0.47 mm.
- **A part used in several places needs a check in each place.** The space beside a wall was 0.8 mm longer than the space
  between two dividers, and one insert length served both.
- **Check that grooves on opposite sides line up.** They were 0.4 mm out of step, so an insert sized only from the gap
  between them would have jammed.
- **Trace each real-world size to its source.** A size converted from inches, or read once, can be off by more than the
  spare room in the design. Measure in mm at three places each way, and measure the objects the part has to hold.

## Hinges (all-printed)
- Pin diameter 8 mm is a good default. Body (fixed) knuckle bore = pin + 0.15 mm (press fit);
  moving knuckle bore = pin + 0.45 mm (free rotation).
- **Print hinge pins ROUND and VERTICAL.** A round rod lying flat touches the bed on a tangent
  line → peels off in ASA. Options: flatten the bottom into a D-profile (breaks "round"), or
  stand it up. Standing it up keeps it round; print **head-down** (a wider head = the tower's
  base), wide brim, slowed outer wall. Caveat: a very tall pin (aspect > ~15:1) can topple —
  fallback is a round pin lying flat **on a raft**.
- **Folding things: model them folded, then sweep.** Check for overlaps at every working position, while
  opening and while the pins slide in, not only in the final pose. (From a folding stand
  that passes these checks but has not been printed, so its joint fit is unproven.)
- Give a pin's retaining head the SAME height as the rod (a box, not a fat cylinder) so it lies
  flush — a taller head props the rod into a floating cantilever the slicer rejects.

## Mounts
- T-slot / dovetail: sliding clearance ~0.4 mm (0.35 mm per side was slightly loose on one PLA pair); always print a small fit-test coupon first.
- French-cleat / T-slot mounts should positively capture (a wide head that can't pass the narrow
  mouth), not just rest two faces together.

## ASA process (the material that fights back)
- ASA WARPING is the main enemy on big flat parts (a large body lifted a corner mid-print and
  collided with the toolhead). It is NOT a nozzle-temp problem (260 °C is correct). Anti-warp
  levers, biggest first: **draft_shield enabled**, **bed 100 °C**, **fan 5–20 %** (off for the
  first ~5 layers), **wide brim** (20 mm+ on big parts), `brim_object_gap 0`.
- **Set `chamber_temperatures` for ASA, even though the P2S has no chamber heater.** Its start code reads the number:
  at 40 or more it keeps the air ducts in heating mode; below that it also sends `M142 P6 R30 S40 ...`, commented by Bambu as
  "exhaust chamber autocooling". Our template said 0, and a 502 g one-piece ASA body made with it warped off the plate and hit the
  nozzle. Bambu's own ASA preset says 65 (generic ASA 60). With 65 the command is gone from the G-code. Only sliced so far: this
  is a likely cause, not a proven one. 65 is a target, so still preheat with the bed at 100 °C and the door shut.
- **Check the brand before setting ASA temperatures.** Studio 2.9.2 has 270 °C nozzle and 100 °C bed for Bambu ASA on the P2S,
  260 and 90 for generic ASA.
- **Split a big ASA box into flat panels** so one lifted corner costs one panel. A 184 x 130 x 215 mm box became parts of
  126 g or less, support-free, with letters in the first layers. Sliced and checked for clashes, not yet printed.
- On a large two-colour panel the prime tower may collide with the part. If the part has an opening, set `wipe_tower_x`/`wipe_tower_y`
  to stand the tower inside it (sliced only).
- Bed temp and fan are FILAMENT settings → register them in the per-filament slots of
  `different_settings_to_system` (see gotchas.md #4) or they revert.
- **`overhang_fan_speed` is a hidden ASA killer** — presets ramp fan to 100 % over overhangs,
  which cracks/warps ASA. Cap at ~30 % (filament-scoped → per-filament slot, see gotchas.md #4).
- Physical aids that matter as much as settings: clean the textured PEI with IPA, a glue-stick
  layer, keep the enclosure shut for a warm chamber.
- If a part detaches mid-print it can dislodge the nozzle sock: pause, clear debris, reseat the
  sock before resuming.

## PLA in use, and long prints
- PLA softens at about 55-60 °C. Say so for anything near hot drinks, a dishwasher or a parked car.
- For PLA in an enclosed printer, open the door or lid. Bambu Studio warns when the bed is hotter than
  the filament's softening point.
- **Split long jobs into plates.** One 15-hour plate and four plates of 2-7 hours took about the same time, but a
  failure on the second costs one plate. Put tall, thin or supported parts on plates that run while someone is around.
- **Clear leftover strands before every print.** They turned up on the plate twice between prints; the nozzle can
  drag one into the first layer.
- Ask what is scarce. For one user 18 g of support was nothing and an extra hour mattered. Another
  time a 600 g spool decided which parts got which colour. Default ironing added hours; `ironing_speed 60` with
  `ironing_spacing 0.2` kept it affordable.

## Supports — decide per PART, by geometry
- Supports are fine when the user accepts them. Avoiding them is a goal only if it saves time or finish.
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
