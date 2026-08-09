# v0.2.1 — Stress-test fixes (GM layer only; frozen kernel untouched)

All changes are confined to `gm_world_state_engine/` and its world data.
The frozen set (pure Stage-1 .erl/.hrl, both Python reference kernels,
orchestrator.py, interfaces.py) is byte-identical to v0.2 — verified by
sha256 against the original archive after every suite run.

## Fixed

1. **`task` intention crashed on all input** — `_intend_task` read
   `res["target"]`; `ability_check` returns `"score"`. Roll-under target
   IS the score; the event now emits it. (engine.py)
2. **Attribute reflection in `Body.ability`** — replaced raw
   `getattr(self, name.lower(), 10)` with a strict whitelist of the six
   ability scores; non-strings and unknown names read as 10. (body.py)
3. **Resolve-boundary hardening** — non-dict intentions and non-string
   identifier fields (agent, intend, target, weapon, item, from, door,
   act, to_zone, category, ability) now produce discrete
   `{"invalid"/"blocked"...}` events instead of raising. New `_ident()`
   helper; `saving_throw` guards its category; `speak` coerces
   non-discrete content so the event log stays serializable.
   (engine.py, mechanics.py)
4. **Duplicate owned item id** — the bar-counter `"key"` object collided
   with the barkeeper's held `"key"`, making `owner_of("key")` ambiguous.
   Renamed to `"spare_key"` with barkeeper ownership preserved.
   Convention: **owned** items must have unique ids; unowned fungibles
   (mugs) may share one. (environment.py, its.py, demo_loop.py)
5. **Missing `tavern.py` / broken lore suite** — reconstructed
   `build_tavern_slice(seed)` (handoff Phase 5) from the contracts in
   `test_lore_acceptance.py`: stranger holds the sword the ITS ownership
   map attributes to them and no key; traveler holds a dagger and hp 12
   (survives the seed-4 opening hit the suite replays). Exported from
   `__init__`. Lore suite now runs 12/12. (tavern.py, __init__.py)
6. **Take-gate ordering** — institutional refusal now precedes the
   stock-existence check in the zone branch, per Lore §3.1: a barred
   agent is refused a drink whether or not one is in stock. (engine.py)

## Verified after fixes

- All bundled suites green: real-GM 15, orchestrator 13, e2e 36,
  adversarial gate 43, kernel+router refs 27, lore 12, demo/play loops.
- New `stress_suite.py` green: 10k malformed-intention fuzz (zero
  uncaught exceptions), 10k-intention twin-run determinism (byte-
  identical streams + state), 20k-intention invariant chaos (hp bounds,
  zones, discreteness, item-multiset conservation), 100k soak
  (~70k resolves/s, 20 MB peak), 10k mixed player/NPC orchestrator routes.

## Known remaining (by design / out of scope)

- `event_log` is unbounded — intentional reconstructibility record, but
  long-lived sessions should snapshot+truncate externally.
- Erlang sources unverified on a real BEAM in this environment (Python
  reference kernels only).
- Lore suite still requires `PYTHONPATH` to include the package root, or
  installation as a package.

## v0.3.0 — Presentation / Liveliness layer (playable)

- Added `presentation/` (free_text_mapper, ambient, verbalizer, session,
  ui_cli), `cast_and_initial_state.py` (named cast on locked rotations),
  `play.py` (entry point), `acceptance_playable.py` (19 checks, green).
- Traveler remains pure external Authority input (no TIM kernel).
- Chat log is bounded (deque maxlen) — presentation layer does not
  inherit the GM event-log growth noted by the stress suite.
- No file under `living_engine/` was modified (verified byte-identical
  inside acceptance_playable.py on every run).

## v0.4.0 — Total free-text adjudication

- free_text_mapper v2: TOTAL over utterances. Emote markers (*...*)
  stripped; known verbs -> locked GM intents; ANY other physical attempt
  ("I do a backflip", "I push over the stool", "I try to juggle three
  mugs") is isolated into a formal GM `task` intention (already in the
  locked vocabulary) with ability inferred (STR/DEX/CON/INT/WIS/CHA) and
  adjudicated by the GM alone: d20 roll-under, discrete outcome, roll
  shown in the Stage-4 line for residual honesty.
- acceptance_playable extended to 24 checks (wild-attempt adjudication,
  ability inference, discrete rolls, emote markers). All green.
- No new pure operators, no new GM mechanics, no kernel modification.

## v0.5.0 — Gygax-table freedom (GM layer extension, by permission)

Modified layer: gm_world_state_engine ONLY. Pure Stage-1, Router,
Orchestrator, adapters: byte-identical, all frozen suites re-run green.

- Environment gains discrete per-object conditions (intact/toppled/
  broken). Item ids are NEVER created or destroyed — only positions and
  discrete conditions change (stress-suite multiset invariant preserved).
- New GM intents, original-game rulings: `drop` (handoff vocabulary),
  `throw` (d20 + DEX vs descending AC, improvised d3, object lands in
  target zone, fragile things break, adjacency reach gate, and throwing
  at someone in the common room is FIGHTING — the house rule rules on
  it), `interact` topple/right/break (light objects simply happen, heavy
  objects take an open STR check, everything persists).
- Scenery seeded (stools, tables, bench, keg). /look shows what lies
  toppled or broken; dropped items enter the shared world and NPCs can
  pick them up.
- New acceptance_gm_freedom.py: 16 checks green. acceptance_playable
  extended to 27 checks green.

## v0.6.0 — 2D overhead map (CLI + web chatroom)

- presentation/tavern_map.py: world_view(gm) — a discrete, READ-ONLY
  projection of Authority-public state (zones, doors, bodies, objects,
  conditions) — plus a fixed-architecture ASCII floor plan. /map in the
  CLI; plan auto-drawn at session start.
- presentation/ui_web/: single-file offline AOL-style chatroom beside a
  live TSR-module-blue SVG floor plan (NPC tokens glide between rooms;
  toppled/broken objects marked; door states shown). Stdlib-only server
  (play_web.py), single-threaded so session access is serialized.
- The map is a projection, never a second source of truth: it reads
  pure_view_physical / env / public_object_states and mutates nothing
  (asserted in acceptance). acceptance_playable now 33 checks.

## v0.7.0 — Compositional realizer: generative NPC speech without an LLM

- presentation/realizer.py: sentences are UNPACKINGS of work already
  done. Frame from the pure signature (ego-pair voice lexicons derived
  from the locked faces; polarity = draw-in vs give-out; Shell marks
  fracture syntax; demand shortens; surface kappa/style_pole tilts
  coloring, never load-bearing). Content from the traveler's OWN
  evidence spans (person-flip / clip / echo transforms — nothing added
  the human did not supply). Nouns from Authority-public room state.
  Deterministic hashed selection: same seed -> byte-identical.
- Canned ambient speech table DELETED. All NPC speech is now realized
  from state; ambient pure packets no longer voice stage directions.
- Funnel totalized over substantive speech: unmatched utterances get an
  honest low-confidence ne/share reading citing the whole utterance.
- Avatar guarantee made explicit: traveler_never_acts_unprompted (10
  silent ticks: zero player-route cycles, avatar untouched).
- LLM seam unchanged and open behind the same Stage-4 contract.
  acceptance_playable now 37 checks green.

## v0.8.0 — Grok seam, presentation stress, cooperation campaigns

- presentation/stage4_backend.py: pluggable Stage-4 backend behind the
  docx §8 contract. GrokBackend (xAI chat endpoint, XAI_API_KEY /
  XAI_MODEL / XAI_URL, --stage4 grok) with envelope clamp (prose only,
  <=4 sentences, no stage directions/intentions) and AUTOMATIC fallback
  to the deterministic realizer on any failure or violation. Template
  mode remains the acceptance mode (byte-identical per seed).
- presentation_stress.py: 1200-utterance hostile fuzz (0 exceptions),
  400-click soak (3MB peak, bounded log), 150-click determinism x2.
- campaign_runner.py + two 50-click cooperation campaigns with per-click
  intersubjective/interobjective audits (O1-O6, S1-S4). Two coherence
  faults found and fixed in the presentation layer:
    S2a: content-driven packet targeting ignored physical position — a
         knot out of earshot could hear, metabolize, and answer. Fixed:
         traveler packets are filtered through an Authority-public
         earshot set (same/adjacent zone) using the LOCKED select_targets
         before explicit injection. Unheard = unmetabolized.
    S2b: ambient speech out of the traveler's earshot was transcribed
         verbatim into the chat log. Fixed: the discrete speak event
         still occurs, but distant speech renders as murmur without
         quotable content.
- THE HEARTH-WAKE (seed 42): 50/50 clicks coherent, goal met (3 ales at
  the hearth; merrick/lila/old_nan/brin traces 15-25; alert 0).
- THE MERCHANT'S TABLE (seed 1974): 50/50 clicks coherent, goal met
  (bottle+mugs+coin staked on the table; garrick/merrick/wat/pell
  traces 10-25; task successes across 4 abilities; nothing left broken).

## v0.9.0 — Threat consequence loop closed (per Grok gap spec)

New Authority event shapes / surfaces (residual-honesty report, spec §10.38):
- GM gains decay_alert(calm_after=3): alert steps down one band after 3
  fight-free turns, emitting standard alert_changed events. No other GM
  change; resolve() still never forms wants.
- No new pure signs, no pure Stage-1 modification (byte-verified).

Changes by layer:
- presentation/combat_stimulus.py: is_combat_class + agents_concerned
  (target first; same-zone witnesses always; adjacent-zone witnesses on
  a HIT only). Pure functions, shared by session and tests.
- threat_adapter.py: ThreatAwareAdapter(LivingKnotsAdapter) — stimulus
  memory + form_threat_intentions(view): deterministic policy tables
  (reaction band x cast role) emitting FORMAL GM intentions only
  (attack/move/speak/authority_act). Peacekeeper breaks up, soldier
  answers steel, flighty flees a step, locals warn, friendly bands
  de-escalate, uncertain witnesses freeze. Stage-4 invents nothing.
- session._threat_consequence_cycle: after any combat-class outcome —
  round opens on first hit in a calm room; GM reaction rolls for target
  + witnesses (handed back to knots); threat intentions formed and
  routed; one riposte depth cap. Shared by CLI and web via the session.
- Threat speech: realize_threat warn/peace registers (element-true,
  stern, deterministic); content filled only AFTER speak intentions
  exist.
- Ambient gate: no cozy small-talk while alert > 0 OR in the same turn
  as violence (a whiffed swing silences a room); alert decays by rule
  and ambience returns.
- Mapper: person-directed grab/seize/grapple/pick-up/pin/choke/drag →
  attack, never speech; object pickup unchanged.
- acceptance_threat_loop.py: spec §6 tests 22–29 as 17 checks, GREEN.

## v0.10.0 — Durable grudge: the house remembers

- GM: _its_note_aggression — a landed blow downgrades the aggressor's
  standing one band (known_regular -> guest -> unknown; staff exempt;
  BARRED only via the formal bar act). Emits standard standing_changed.
- Threat policy: the peacekeeper escalates from demand_order to the
  formal `bar` act when the aggressor's standing has hit rock bottom;
  the existing ITS gates then refuse a barred agent service and acts.
- Three new acceptance checks green (standing downgrade, bar escalation,
  service refusal teeth). No pure Stage-1 change.

## v0.10.0 — Durable institutional grudge connected (Authority layer)

New Authority surfaces (residual-honesty report):
- its.py: AUTHORITY_ACTS gains "unbar" (standing -> GUEST; removed from
  barkeeper_will_not_serve). engine.py: unbar handler; bar-service gate
  now prefix-matches drink items so ale_* is served drink; a LANDED blow
  systemically degrades the attacker's standing one band
  (staff->regular->guest->unknown; BARRED only ever by authority act).

Intention side (adapter policy, deterministic):
- ThreatAwareAdapter: durable per-aggressor offense memory. PEACEKEEPER
  DUTY overrides temperament: the office demands order on a first
  violent turn and formally BARS a repeat offender (never re-bars);
  the reaction band only colors speech. form_amends_intention: amends
  lift a barring only if actually barred, room calm, and the reaction
  favorable — or uncertain sweetened by coin actually laid down.
- Session: amends plan (sorry/apologize/pay-for-damage/make-amends ->
  reaction roll for the room authority within earshot -> possible unbar);
  blocked actions no longer inject their cozy social packet.
- Verbalizer: bar ("The word is law in this house") and unbar ("The
  house relents") lines.
- acceptance_threat_loop.py extended to 24 checks: demand -> bar ->
  service refused -> amends -> unbar -> served again; regulars who land
  blows lose standing; all deterministic per seed.

Note: two files (threat_adapter.py, acceptance_threat_loop.py) were
regenerated wholesale after silent partial patch application was
detected; final contents verified by the green suites above.

## v0.11.0 — Kernel-driven threat formation (role tables retired)

Answering the architectural challenge: "why can't the Living Engine's
packets produce the intentions?" Two halves. (1) The pure kernel's
vocabulary is metabolic, not physical — some translator must exist, and
teaching the kernel "attack" would rewrite Stage-1. (2) But v0.10's
translator read dice + a role table and consulted the kernel not at all
— a patch forcing realism. Retired.

Now: a blow enters every concerned knot as a Coordinate Packet through
the LOCKED gate (Se evidence citing the discrete public events). The
locked engine's own landing judgment — element, position, access name
(base/creative/role/vulnerable/suggestive/activating/ignoring/
demonstrative), valued, bandwidth — plus residual marks on the rendered
reply determine the response CLASS: strong-valued -> confront; vulnerable
(PoLR) -> withdraw; super-id -> appeal; role -> warn; strong-unvalued ->
hold; marks -> shaken/freeze. The GM 2d6 band gates only INTENSITY.
Personal role tables deleted; the only office-driven behavior left is
the room authority's institutional acts (ITS is an institution, not a
psyche). Emergent result, verified in acceptance: Tomas (lsi, Se on
creative/valued) confronts; Old Nan (eii, Se on vulnerable) withdraws;
Merrick/Lila (Se demonstrative) hold — from the stacks alone.

acceptance_threat_loop.py: 26 checks green (adds landings-provenance and
psyche-differentiation). All patches this version applied with anchors
asserted; both regenerated files stable.
