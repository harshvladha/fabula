# Bambu Studio project-3MF gotchas (reverse-engineered from a real P2S file)

These are the traps that make a hand-written 3MF *look* fine but fail in Bambu Studio.
Each one cost real debugging time. `scripts/bambu3mf.py` already handles 1 to 5;
this file explains WHY so you can adapt/debug rather than cargo-cult. The sections after them are
traps in the settings and in how a file is checked, which the writer cannot catch for you.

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
- Keys you do NOT register go back to the installed preset in the app, although the CLI keeps the
  file's value: `travel_speed` sliced at 600 in the CLI and 1000 in the app. Register every key that matters.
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

**Contradicting evidence (Dec 2026, Studio 2.9.2):** a different writer used random UUIDs and no
`<assemble>` block, and its 4-plate file opened, sliced and printed normally. So these conventions are
not strictly required, at least in that version. The drops were seen while building
the writer against 2.7.1, and we have not isolated the cause. Keep the conventions, but if an object vanishes, check the rels file (#1) first.

## 6. Filament numbers in the file are not AMS slots
The file's filament 1, 2, 3 are only its own list, but people read them as slots 1, 2, 3. A file whose
filament 1 was beige looked wrong to an owner whose slot 1 was empty. Ask which slot holds what, then
order the filaments so that number = slot, keeping a placeholder for an unused slot. Never say you
"synced" the AMS unless you read it. The match is still confirmed by the user in the send window.

## 7. Changing the number of filaments means resizing other lists
For N filaments `flush_volumes_matrix` needs N x N values and `flush_volumes_vector` 2 x N. A table
left at the old size broke slicing for us. Also set `enable_prime_tower` yourself on multi-colour
plates: one of our files silently had it off.

### Two layer heights on one plate with a prime tower
Objects that share a plate with a prime tower need the same layers, or slicing stops with "The prime tower is
only supported if all objects have the same variable layer height". To keep fine layers on a low multi-colour
part without slowing a tall part beside it, add `Metadata/layer_heights_profile.txt` with one line per object
(numbered from 1, in file order) of `z;height` pairs. Both must match up to the top of the low part:

    object_id=1|0;0.2;0.2;0.2;0.2;0.16;8.84;0.16;8.84;0.2;62;0.2
    object_id=2|0;0.2;0.2;0.2;0.2;0.16;8.7203;0.16

Putting everything on one plate is not free: a one-colour part beside a multi-colour one adds a colour change on
nearly every shared layer. Ours went from 28 to 59 changes, 5h31 to 6h21 and 122 g to 134 g.
Source: PLA stand with a decorated front panel, P2S, sliced from the command line in Studio 2.9.2; not printed.

## 8. Names containing ampersands or quotes must stay valid XML

Project titles, object names and part names can contain text such as `R&D bracket` or
`M3 "front"`. Interpolating these directly into XML makes the model or metadata invalid,
or turns a literal entity such as `&amp;` into different text. `bambu3mf.py` escapes these
fields when writing; pass the original plain text. The lightweight image-to-3D writer
also quotes its name and per-object metadata. The offline `scripts/test_3mf.py` self-test
checks archive/XML round-trips with synthetic geometry. No slicer or printer was used
for these checks; they do not establish that the file slices or prints.

## Verification reality
Without Bambu Studio on the machine you CANNOT confirm that a 3MF slices correctly by
inspection alone. In that case do NOT claim settings "are applied" — only that they are "written to the file,"
and ask the user to confirm. When something's wrong, the fastest path is to have the user
**Save Project As** a reference `.3mf` from Bambu and diff your output against it, rather than
iterating blind. That single reference file is how gotchas 1 to 5 were found.

### If Bambu Studio is installed on the machine, slice from the command line
On macOS the app binary has a working CLI, so files can be sliced before anyone opens them:

    /Applications/BambuStudio.app/Contents/MacOS/BambuStudio --slice 0 --outputdir OUT --export-3mf o.gcode.3mf part.3mf

`Metadata/slice_info.config` in the output gives print time, grams per filament and warnings;
the G-code shows whether supports, bridges or ironing were generated. This proves the file
loads and slices. It does not prove physical fit, or that the GUI keeps every override.

`scripts/check_3mf.py` does this for you, and first swaps every unregistered setting for the installed
preset, as the app does. Run it on every file before delivering. Pass absolute paths if you call the CLI yourself.

### "Slices without supports" may only mean supports are off
We told a user that a tree with leaning branches needed no supports, because the slice had none. They
were switched off in the file. With detection on, Bambu Studio wanted about 18 g under the branch tips.
`check_3mf.py --detect-supports` slices again with supports forced on and reports what it would add. The same goes
for ironing: look for the feature in the G-code before you say it is on.

### A multi-plate file opens on its first plate
Someone who wants plate 4 can print plate 1 again by mistake. Give each print session its own file, and
have older windows of the same project closed, because they keep the old settings.

### Watertight is not enough: check for folded caps
Blender's `EAR_CLIP` triangulation can fold over itself on long scalloped outlines. The mesh
still passes an edge-count watertight test and still slices. Check that every triangle on a
flat end faces the same way, or fill caps with `mathutils.geometry.delaunay_2d_cdt`.

## macOS 27: Studio keeps asking to install the network plug-in

With Bambu Studio 2.7.1 the plug-in installed but could not load on macOS 27, so Studio asked for it again each time.
Reinstalling did not help. Updating to Studio 2.9.2 did: its plug-in (2.9.2.50) loaded and prints could be sent again. Seen on one Mac.

## Watching a print through Studio's Device page

An agent can follow a print from pictures of the Studio window, but Studio stops the camera by itself when nobody uses the window.
The progress numbers keep moving, so check that the picture is live before saying a layer looks good. A locked Mac gives
no picture at all. "100 % finished" does not show the part is good: ask the person at the printer.

## A slot keeps the template's material even after you rename it

Changing `filament_type`, colour and temperatures does not turn an ASA slot into PLA. Density, flow
ratio, maximum speed and cooling stay as they were in the template. The sign: the same part slices
to a different weight or time in another slot (106 g against 132 g in our case). When every slot
holds one material, set `bambu3mf.UNIFORM_SLOT = 1` to copy slot 1's settings to all of them,
bed temperature and fan overrides included.
