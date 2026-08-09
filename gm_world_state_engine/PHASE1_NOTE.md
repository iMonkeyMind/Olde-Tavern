# GM World State Engine — Phase 1 Physical Substrate (v0.1)

Residual-honest implementation of the missing Phase 1 files from the
GM World State Engine Handoff for Fable v0.1.

## What was missing
body.py, environment.py, mechanics.py — the physical substrate that
engine.py already imported. ITS + lore were present; physical resolution
was not.

## What this provides
- body.py — Body, Condition, HP/AC/abilities, zone, inventory, apply_damage
- environment.py — zones, doors, objects (zone→item lists), passage_open
- mechanics.py — thin OD&D: attack (d20 vs descending AC), damage, open-doors,
  ability check, saves, initiative (d6), reaction (2d6)
- Wired so the existing engine.py + its.py + lore path runs without FakeGM

## Residual honesty
- Separate from Living Engine. Pure freezes untouched.
- Discrete outcome events only.
- No continuous narrative or personality magnitudes.
- Same seed → identical resolution streams (Dice is seeded).
- Original D&D / Basic lineage only — no 5e skill list.

## Smoke results
- out_of_reach miss when different zones
- move across open hatch
- attack roll vs descending AC
- take item from zone
- initiative order

*Transparency is the code. Ascending only. Layers preserved without collapse.*
