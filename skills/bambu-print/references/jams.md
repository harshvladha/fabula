# Clearing a jam: "extrusion motor is overloaded" (Bambu P2S, PLA)

From one jam, cleared by a first-time owner. Filament flowed again in a load test, and the next print passed flow
calibration and completed its first layer, the stage where the jam had stopped it. That print was still running when this was
written. What started the jam is not proven (a stuck spool came just before; heat creeping up the nozzle is a guess). Read Bambu's own pages first, they have photos:
[overload](https://wiki.bambulab.com/en/p2s/extruder-motor-overload),
[extruder cleaning](https://wiki.bambulab.com/en/p2s/maintenance/extruder-cleaning-guide),
[nozzle unclogging](https://wiki.bambulab.com/en/p2s/maintenance/cold-pull-maintenance-hotend).

## Find which part is blocked
There can be more than one plug. Here there were two, and clearing the first did not fix it.

| What you see | Likely place |
|---|---|
| New filament will not enter the extruder | swollen piece in the gears or the channel below |
| Load reaches "Purge", the motor clicks, nothing comes out | the nozzle |
| Needle goes in from below, a drop oozes, still no flow | plug in the **cool upper part** of the nozzle |

- Purging must push plastic out even with no print running. "Load finished" with no error is not proof: look for it.
- Freeing the stuck spool was not enough. The filament loaded again without an error, then the overload came back before
  the first layer. Test the flow before you restart a print.
- Clicking with no flow: press Stop. Repeated Retry or Load grinds the filament.

## The mistake to avoid
**Do not cut a stub flush with the top of the nozzle and expect it to melt.** The heater only melts what is in the
silver end. The finned part is kept cool, so the stub stayed as a cork, and cutting it flat left nothing to grip.
Leave the stub long and pull it.

## What worked
1. Extruder: power off and unplug, take off the front cover, the PTFE tube and the small cover at the bottom left of
   the extruder, then take the swollen piece out.
2. Nozzle that would not come off cold: clips closed, 120 °C for 2 minutes, power off, unplug, gloves, open the
   clips, pull. With the clips open the heater does not touch the nozzle properly.
3. Plug in the cool part: take the nozzle out, soften the plug in hot water (we suggested just off the boil, 5-7
   minutes, in a closed bag), then pull it from the top straight away. Heating to 220 °C in the printer had not
   freed it. This is our workaround, not Bambu's method. Let the nozzle dry fully before it goes back.
4. Depth check: push a straight piece of filament in from the top. If it reaches the long silver part, the rest can melt.
5. At 220 °C, a cleaning needle from below, up to its thicker handle and no further. Then load once.
6. Load a **different colour** from the stuck one. Old colour, then a mix, then clean new colour shows that new
   filament is coming through.

Put the silicone sock back **before** heating or loading, or plastic can stick to the bare heater and sensor.

## Helping someone at the printer
- Send marked-up copies of their own photos, one action per picture. Long written steps did not work.
- Ask which tools they have before planning. No tweezers, hair dryer or strong cutter changed every step.
- Hot steps: gloves, face away from the tip, hold only the black finned part. Never touch the heater screws or the
  temperature sensor, and never drill or scrape inside the nozzle.
- After one or two failed tries, a new hotend is the sensible answer.
