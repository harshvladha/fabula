# Disclaimer

Fabula skills automate 3D-model design and slicer-file generation. They are provided to save you
work — **not to replace your judgment.** Read this before using or contributing.

## Settings are not universal
Bundled print settings and profiles are tuned for **specific hardware and materials** (the
`bambu-print` skill targets a Bambu Lab P2S with a particular AMS/filament layout). Temperatures,
speeds, bed type, cooling, and adhesion aids that work on one setup can fail — or damage a part or
printer — on another. **Review and adapt every setting for your own printer, nozzle, plate, and
filament** before printing. If a setting looks wrong for your machine, change it.

## Always verify before printing
These tools generate files without running your slicer, and the optional checker only proves that a
file slices. **Open every generated file in your own
slicer and sanity-check it** — geometry on the plate, correct filament/colour mapping, supports,
brim, first layer, and estimated result — before you hit print. Do not assume a file is
"print-ready" just because it was generated.

## Printing is a physical process with real hazards
3D printers have **hot surfaces (nozzle/bed), moving parts, and emit fumes/particulates.**
ASA/ABS in particular need adequate **ventilation** and an enclosure. Follow your printer
manufacturer's and filament maker's safety instructions. **Supervise prints**, especially long or
experimental ones; failed prints can detach, collide with the toolhead, or (rarely) pose fire
risk. Keep the printer on a stable, non-flammable surface.

## Suitability is your call
A generated part may not be fit for load-bearing, food-contact, outdoor/UV, high-temperature,
electrical, medical, structural, or safety-critical use. **You are responsible for deciding
whether a design and material are appropriate for your intended use**, and for any testing that
decision requires. When in doubt, don't rely on a printed part for anything where failure matters.

## For AI agents
If you are an agent acting on a user's behalf: surface these caveats to the user, don't silently
apply hardware settings you can't verify, and flag requests that could be unsafe rather than
proceeding. State clearly what you did and did not verify.

## No warranty
The skills, code, and documentation are provided **"as is", without warranty of any kind**, as set
out in [`LICENSE`](LICENSE). To the extent permitted by law, the authors and contributors are not
liable for any damage, loss, or injury arising from use of this project. Use at your own risk.
