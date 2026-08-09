# GM World State Engine — Tavern Vertical Slice (v0.1)

Separate from the Living Engine. Residual-honest. Pure freezes absolute.

Implements the handoff document phase-for-phase:

| Handoff phase | File |
|---|---|
| Phase 1 — Body & Environment State | `body.py`, `environment.py` |
| Phase 2 — Resolution Functions (OD&D/Basic substrate) | `mechanics.py` |
| Phase 3 — Intention Receiver | `engine.py` (`GMWorldStateEngine.resolve`) |
| Phase 4 — Outcome Emitter | `engine.py` (`_emit`, `event_log`) |
| Phase 5 — Minimal Tavern Loop | `tavern.py`, `demo_loop.py` |
| §7 Acceptance | `tests/test_acceptance.py` (22 tests) |

Plus the **ITS enrichment** (second handoff), phase-for-phase:

| ITS phase | Where |
|---|---|
| Phase 1 — ITS state fields | `its.py` (`ITSState`, `tavern_its`) |
| Phase 2 — Constraint gates | `engine.py` (`_its_gate_attack/_move/_take`, checked before physical resolution) |
| Phase 3 — ITS updates | `engine.py` (`_its_set_standing/_owner/_alert`, `authority_act` resolver) |
| Phase 4 — Acceptance tests | `tests/test_its_acceptance.py` (16 tests) |

Plus the **lore-as-fact registry** (third handoff), phase-for-phase:

| Lore phase | Where |
|---|---|
| Phase 1 — Registry | `its.py` (`ITSState.lore_facts` + seed facts in `tavern_its`) |
| Phase 2 — Query & constraint | `engine.py` (fact checks inside the ITS gates) |
| Phase 3 — Update events | `engine.py` (`_lore_set/_lore_clear/_lore_append`) |
| Phase 4 — Acceptance tests | `tests/test_lore_acceptance.py` (12 tests) |

## Lore-as-fact registry (discrete facts only)

Key-addressable records with scalar/list values — never prose, never
personality. Seed facts (Lore §6): `private_booth_reserved_for →
tense_stranger`, `weapons_policy → no_drawn_weapons_in_common_room`,
`service_policy → barkeeper_refuses_barred`, `last_call_active → false`.

**Constraint (§3.1)** — facts are consulted alongside house rules, ownership,
and standing: the weapons policy blocks a drawn (lethal) weapon in the common
room even with the house rule stripped (`{action_blocked, reason: lore_fact,
fact_key: weapons_policy}`); the service policy blocks a barred agent taking a
drink at the bar; `last_call_active: true` blocks drinks for everyone. The
license branch: the reservation fact admits the reserved agent to the private
booth with no key and no authority, while the ownership gate still applies to
everyone else.

**Update (§3.2)** — successful outcomes write the registry, each change a
discrete event: a landed blow sets/updates `last_fight_turn` to the engine's
discrete turn index (`lore_fact_set` / `lore_fact_updated` with old→new); a
`bar` authority act appends the target to `barkeeper_will_not_serve` and
clears their booth reservation (`lore_fact_cleared`); the death of the
reserved agent also clears the reservation. Same seed ⇒ identical event log
AND identical final fact state, asserted in the suite.

## ITS layer (discrete institutional state)

- **House rules** — active set; tavern starts with `no_fighting_in_common_room`
  and `private_booth_requires_key` (`no_weapons_drawn` and `last_call` are
  defined but inactive). An attack in the common room is blocked with
  `{action_blocked, reason: house_rule, rule: ...}` even when it would land
  physically.
- **Ownership** — `key → barkeeper`, `private_booth → barkeeper`,
  `coins/sword → tense_stranger`. Taking another agent's property is blocked
  while the owner can act; if the owner is incapacitated/dead the physical
  take proceeds and the map records the seizure via `{ownership_changed, ...}`.
- **Authority roles** — `barkeeper = room_authority`. Acts: `bar`,
  `refuse_service`, `demand_order`, `lock_door`. Still triggered only by an
  incoming intention (`{agent, intend: "authority_act", act, target?/door?}`);
  the GM checks the power and applies the systemic effect. No power →
  `{action_blocked, reason: authority}`.
- **Standing** — `unknown | guest | known_regular | barred | staff` per agent.
  A barred agent cannot enter from `door_exterior` (`reason: standing`).
- **Alert** — `calm | tense | alert | locked_down`. A landed blow raises it to
  `alert` (a death to `locked_down`); `demand_order` returns it to `calm`;
  locking the front door locks the room down. Every change is emitted as
  `{alert_changed, old, new}`.

All ITS events: `{action_blocked, reason: house_rule|ownership|standing|authority}`,
`{standing_changed, agent, old, new}`, `{ownership_changed, object, old_owner,
new_owner}`, `{alert_changed, old, new}`, `{authority_exercised, by, act, target}`.
Discrete, logged, replay-identical under the same seed. One note for
continuity: the original take-transfer test now uses an unowned `bottle`,
because the `key` it previously used is barkeeper property under ITS and is
correctly blocked — that blocked case is asserted in the ITS suite instead.

## The only contract (§4)

Input — formal intentions (plain dicts), from the Living Engine (NPCs) or the
Player (Traveler):

```python
{"agent": "traveler", "intend": "attack", "target": "tense_stranger", "weapon": "mug"}
{"agent": "barkeeper", "intend": "move", "to_zone": "common_room"}
{"agent": "traveler", "intend": "take", "item": "key", "from": "bar"}
{"agent": "regular_1", "intend": "speak", "content": "..."}
```

Output — discrete outcome events only (plain dicts, logged in `event_log`):
`{hit, attacker, target, damage, new_hp, new_condition}`, `{miss, ...}`,
`{moved, ...}`, `{item_taken, ...}`, `{door_opened | door_blocked, ...}`,
`{incapacitated | dead, agent}`, `{speak_allowed | speak_blocked, ...}`.
Nothing else flows back. No continuous narrative is ever written anywhere.

## Mechanics (§3, original substrate only)

- d20 attack vs descending AC (need `20 − AC − bonus`); all real weapons d6,
  improvised weapons (fist d2, mug d3, chair d4) are nonlethal — they
  incapacitate at 0 HP instead of killing (dead at 0 HP otherwise, per original).
- Ability scores 3–18 with the Basic-lineage −3..+3 adjustment table.
- Simple tasks: roll-under-ability d20; forcing doors: original open-doors d6.
- Saving throws: minimal category set (poison, fire, shove, trap, spell).
- Initiative: individual d6, high first. Reaction: original 2d6 table
  (result handed back as a discrete event — the Living Engine still decides
  what the NPC actually intends).
- Dice are seedable and logged, so every event stream is reconstructible.

## Run

```bash
python -m unittest gm_world_state_engine.tests.test_acceptance -v
python -m gm_world_state_engine.demo_loop
```

## Boundary guarantees (§7, each covered by a test class)

1. Never generates intentions — no API exists for it; an idle engine emits nothing.
2. Never writes into Living Engine state — no imports of living_engine/CAPE/Shells/Atlas; outcomes are plain scalar dicts; speech content passes through ungated-rewritten.
3. Isolatable — a stand-in pure-core check passes in an interpreter where this package is banned from import.
4. All physical success/failure resolved against current world state only.
5. Same seed + same intentions ⇒ byte-identical event stream.
6. Traveler body holds physical fields only; GM machinery alone never mutates it.
