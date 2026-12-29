# Image → 3D: full technical archive

Complete, session-proven implementation details. Companion to SKILL.md.
Environment assumptions: Python with numpy, PIL, matplotlib, contourpy, fontTools
(no scipy/cv2 needed — everything below is pure numpy). potrace via
`git clone https://github.com/tatarize/potrace` (pure python, no pip needed).

## 1. Segmentation recipes

### 1.1 Probe before choosing
Sample pixel stats at known subject/background points; print R,G,B, luminance,
R−B, and (R−B)/lum. Choose the channel with the widest margin.

### 1.2 Colour separation (warm subject, neutral background)
```python
a = np.asarray(img).astype(np.float32); g = a.mean(2)
rb = a[:,:,0] - a[:,:,2]
mask = rb > 16          # tune via histogram; grey wall ≈ 0-8, bronze ≈ 20-30
```

### 1.3 Black top-hat (uneven light, soft shadows, any background)
```python
def maxf(x,r):   # grayscale dilation, square SE
    y=x.copy()
    for _ in range(r):
        y=np.maximum(y,np.roll(y,1,0)); y=np.maximum(y,np.roll(y,-1,0))
        y=np.maximum(y,np.roll(y,1,1)); y=np.maximum(y,np.roll(y,-1,1))
    return y
def minf(x,r): ...  # same with np.minimum
tophat = minf(maxf(g, r), r) - g     # r ≈ max stroke half-width + margin (30-60 px)
mask = tophat > t                    # t ≈ 10-16; raise on textured regions
```
Specular sheen makes strokes hollow → fill enclosed holes (1.5). Textured regions
(rust, plaster) need a higher local t: `np.where(region, tophat>26, tophat>12)`.

### 1.4 Background estimation caveats
Soft drop shadows vanish in the top-hat (they're broad), but hard shadows hugging an
edge survive and FATTEN strokes toward the shadow side. If precision matters and
contrast allows, prefer sub-pixel iso-contours: smooth the field
(3× box blur r=6) and take `contourpy` lines at the threshold level — edges land
between pixels, eliminating stair noise at the source.

### 1.5 Cleanup primitives (scripts/fastcomp.py)
- Components: `comps_fast(mask, minpx)` — flood fill with r=3 jump dilation
  (≈7 px/iter). For big images run on `mask[::2,::2]` or `[::4,::4]` and `np.kron` back.
- Fill enclosed holes: flood the inverse from the border; anything unreached is a hole;
  fill only holes below an area cap (keep real counters!).
- Despeckle: drop components under a px threshold.
- Bridge gaps: nearest boundary-point pair between two components; stamp a capsule
  (line of discs) only if gap < ~9 mm equivalent. Extend 2-3 mm into each side.
- Directional reconstruction (lit-face missing): shift-OR the mask toward the light a
  few px — crude; prefer fixing the source image.
- Component classification: by bbox position/size/elongation. "Touches the good stuff"
  rules chain noise in — verify visually with a colour-labelled component map.

### 1.6 The silhouette shortcut (USE THIS)
When any of the above fights back — especially same-colour relief — have the user
generate with an AI image tool: *"only the [subject], flat 2D silhouette, single solid
dark colour on plain white, no shadows, no depth, complete shapes"*. Then
`mask = lum < 128` and you're done. This single step replaced ~40 tool calls of
segmentation engineering in the reference project.

## 2. Vectorization (potrace)

```python
import potrace   # pip install potracer  (or clone tatarize/potrace + POTRACE_DIR, see scripts/trace_potrace.py)
path = potrace.Bitmap(~mask).trace(   # NOTE: inverted — it traces 0-pixels
    turdsize=20, alphamax=1.0, opttolerance=0.25,
    turnpolicy=potrace.POTRACE_TURNPOLICY_MINORITY)
```
Walk `curve.start_point` + segments (`seg.is_corner` → c, end_point; else cubic
c1,c2,end_point — points may be `_Point` objects: take `.x/.y`). Sample cubics at
~0.5 px steps. Convert to mm: `S = target_width_mm / bbox_px_width`;
`y_mm = (y_bottom_px - y_px) * S` (flip). RDP-simplify at 0.03 mm.
Orientation convention afterwards: outers CCW (positive area), holes CW.
Hierarchy by containment when ambiguous (mesher.build_hierarchy).

## 3. Manifold solid construction (scripts/solid.py)

- `text_solid(outer, letter_holes, stud_circles, z1=6, zh=3.5)` — flat part with blind
  bores. Boundary: bottom cap (outer + letter holes + stud circles), top cap (outer +
  letter holes), outer/hole walls 0→z1, stud walls 0→zh, stud ceiling discs at zh.
- `plate_solid(rect, screws, digit_groups, dot_groups, ...)` — terraced plate:
  bottom cap (rect + Ø4.5 shafts), top cap (rect + Ø9 bores + relief outers as holes),
  shoulder annuli at z=2.5, relief walls+top caps, relief counters walls + plate-surface
  caps at plate level.
- **Jitter once**: `jit()` adds ±2 µm; call exactly once per contour and reuse the
  array everywhere. (RandomState seeded for reproducibility.)
- Triangulation: ear-clipping with hole bridging (mesher.earclip / merge_holes).
  merge_holes must use UNIQUE bridge anchors (`used` set) or two holes anchored to one
  vertex give a 4-triangle edge. earclip has an anti-stall forced-clip fallback.
- Walls winding: for contour C (CCW outer or CW hole), quads
  (p,z0)(q,z0)(q,z1) + (p,z0)(q,z1)(p,z1) give outward normals for both cases.
- Validation: `strict_manifold(tris)` — count undirected edges (coords rounded to
  4 dp); every edge must appear exactly twice. This matches Bambu Studio's checker.
  The weaker directed-pair check misses coincident-face defects.

## 4. Splitting & layout

- Ink-per-column scan on a rasterized check mask finds thin cut points:
  `col = mask.sum(0) * PX`; pick argmin in the candidate window.
- Cut in VECTOR space: Sutherland–Hodgman half-plane clip of the outer ring
  (vecbuild.clip_half); assign holes to sides by centroid. Works cleanly when the cut
  crosses ONE stroke (2 intersections); verify by ink scan first.
- Zero kerf: both pieces share the cut plane exactly; butt-glue.
- Hide joints over backing elements (plate) whenever possible.
- Floating islands → backing-plate relief, extruded flush with the mounted face height
  (plate_th + text_th).

## 5. Mounting features

- Text backs: Ø2.1 × 3.5 mm blind bores for 1.75 mm filament pins. Spot-finding:
  binary-erode mask by (r_hole + 1 mm)/PX, choose survivors nearest anchor points,
  enforce min separation (build_final.stud_spots).
- Plates: counterbored M4 (shaft Ø4.5 z0–2.5, bore Ø9 z2.5–top); keep ≥4 mm edge margins.
- Floating/halo: printed standoff barrels (text Ø8×18 bore Ø2.1; plate Ø10×18 bore
  Ø4.6 with M4×35 screws). LED rails = flat bars with Ø8.4 holes riding the standoffs.

## 6. Raster fallback meshing

When vector ops are impractical (organic noise, unions of many parts), rasterize at
PX=0.12 mm (mesher.rasterize, nonzero winding — matplotlib Agg), surgically edit the
mask, then mesher.mesh_mask → vectorize (contourpy) → hierarchy → extrude. Edges carry
slight raster noise; acceptable for hidden faces, not for hero curves.

## 7. Bambu Studio 3MF with working settings

A 3MF is a zip: `[Content_Types].xml`, `_rels/.rels`, `3D/3dmodel.model` (vertices +
triangles + build item transform — centre on the 256 plate, z=0),
`Metadata/model_settings.config`. Bambu Studio **ignores partial
project_settings.config** — embed settings as per-object metadata instead:

```xml
<object id="1">
  <metadata key="ironing_type" value="top"/>
  <metadata key="ironing_flow" value="10%"/>
  <metadata key="wall_loops" value="4"/>
  <metadata key="top_shell_layers" value="5"/>
  <metadata key="sparse_infill_density" value="15%"/>
  <metadata key="sparse_infill_pattern" value="gyroid"/>
  <metadata key="brim_type" value="no_brim"/>
  <metadata key="elefant_foot_compensation" value="0.15"/>
  <part id="1" subtype="normal_part"/>
</object>
```
Plus a `<plate>` block with a `<model_instance>`. Dedupe vertices via
`np.unique(np.round(V,4), axis=0)`; drop degenerate triangles.

`scripts/build_3mf.py` implements this lightweight export. Pass object names and metadata
as plain text; the writer quotes XML attributes so `R&D` or `"front"` survive unchanged.
The shared `skills/bambu-print/scripts/test_3mf.py` self-test checks temporary archives
and XML round-trips only. Slicer acceptance and physical printing remain unverified.

## 8. Blender (MCP) visualization notes

- `bpy.ops.wm.stl_import(filepath=...)` (4.x/5.x). Set scene unit_scale 0.001 (mm).
- Camera: `clip_end` default 100 kills mm-scale scenes — set ~5000. Aim with
  `(target - cam.location).to_track_quat('-Z','Y').to_euler()`.
- Render to user-readable path via `scene.render.filepath` + `bpy.ops.render.render(write_still=True)`
  (the MCP screenshot/thumbnail tools may write to temp dirs you can't read).
- EEVEE: emission materials do NOT illuminate other surfaces — fake LED halos with
  warm rectangular AREA lights facing the wall; energies are huge at mm scale (10⁵–10⁶).
- Background `blender --background` via CLI tools needs BLENDER_PATH configured in the
  connector environment; the live-addon route (drag-drop the official mcp zip into
  Blender 5.1+, twice) is more reliable.

## 9. Environment bootstrap (sandboxed, allowlisted network)

- PyPI/npm/CDNs may be blocked while github.com works: get pure-python deps via
  `git clone --depth 1` (potrace) and fonts via sparse checkout of google/fonts.
- Devanagari/Indic text from fonts: fontTools GSUB ligature resolution
  (longest-component-first greedy works for akhand ligatures like श्र); HarfBuzz
  is the proper tool when available.
- Background bash jobs do not survive between calls; chunk heavy work into <40 s
  stages with intermediate .npy/.pkl saves.
- Images returned to vision get downscaled by FILE SIZE — save analysis images as
  modest JPEGs (quality ≈ 50) to keep them legible; draw coordinate grids INTO the
  image for calibrated reading.
