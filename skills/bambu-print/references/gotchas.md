# Bambu Studio project-3MF gotchas (reverse-engineered from a real P2S file)

These are the traps that make a hand-written 3MF *look* fine but fail in Bambu Studio.
Each one cost real debugging time. `scripts/bambu3mf.py` already handles all of them;
this file explains WHY so you can adapt/debug rather than cargo-cult.

## 1. Empty plate — the meshes never load
Sub-object meshes live in `3D/Objects/object_N.model` and are loaded **only** if referenced
in `3D/_rels/3dmodel.model.rels`. Miss that rels file and every object loads with 0 faces,
gets dumped "Outside" the plate at z = 1.79e+308, and the plate looks empty. #1 empty-plate cause.

## 2. Parts sunk / off-plate — placement is by CENTER
Bambu centers each object's mesh on its bounding-box center, and the build `<item>` transform
places that **center**. So the translate is `(plate_x, plate_y, height/2)`, not the min-corner.
`bambu3mf.py` auto-centers geometry and sets z = height/2.

## 3. Colours ignored — must be per-PART extruder
Generic 3MF colour (`displaycolor`, `<basematerials>`, per-triangle `pid/p1`) is **ignored** by
Bambu. The only thing that works is a per-part `<metadata key="extruder" value="N">` in
`Metadata/model_settings.config`. So multi-colour = separate mesh objects, each a "part" of a
container object, each with its extruder. (Text/lettering → white slot; body → black slot, etc.)

## 4. Settings silently discarded — `different_settings_to_system`
On load Bambu applies the *named preset*, then keeps ONLY the keys listed in
`different_settings_to_system`; every other value in `project_settings.config` is re-derived from
the preset. Layout: slot 0 = process; slots 1..N = per-filament; last = printer.
- Process overrides (support, walls, brim, infill, seam, draft_shield…) → register in slot 0.
- **Filament** overrides (bed temp, fan speeds) → register in the matching filament slot, NOT slot 0.
Forget this and your override is thrown away even though it's written in the file. This bit us
twice (supports, then bed-temp/fan). `bambu3mf.py` registers both kinds automatically.
**Corollary — the sneaky part:** any key you DON'T register inherits from the *user's* preset,
which may differ from the template you built the file from. So a value that looks correct in
`project_settings.config` can still change on load. Register every key that matters.

## 5. Objects silently dropped — magic UUID conventions
Bambu identifies objects by UUID suffixes, sequential IDs, and a fixed build UUID:
- container object: `%08d` (file no.) + `-61cb-4c03-9d28-80fed5dfa1dc`
- sub-object mesh:  `%04x%04x` (fileno, part idx) + `-81cb-4c03-9d28-80fed5dfa1dc`
- component ref:    `%08d` + `-b206-40ff-9872-83e8017abed1`
- build item:       `%08d` (object id) + `-b1ec-4553-aec9-835e5b724bb4`
- build element:    fixed `2c7c17d8-22b5-4d84-8835-1976022ea369`
Random UUIDs → silent drop. Also needs a `<assemble>` block in model_settings for objects to
attach to the plate.

## Verification reality
You cannot run Bambu Studio from a sandbox, so you CANNOT confirm a 3MF slices correctly by
inspection alone. Do NOT claim settings "are applied" — only that they are "written to the file,"
and ask the user to confirm. When something's wrong, the fastest path is to have the user
**Save Project As** a reference `.3mf` from Bambu and diff your output against it, rather than
iterating blind. That single reference file is how all five gotchas above were found.
