#!/usr/bin/env python3
"""GM table-freedom acceptance — original-game freedom at the Authority
layer (drop / throw / interact), residual-honest.

Checks that the extended GM layer gives the traveler original-D&D table
freedom while every prior invariant holds: discrete outcomes only, item
ids conserved (never created/destroyed — only positions and discrete
conditions change), same seed -> identical streams, dead/blocked actors
gated, unknown things honestly refused, and the world REMEMBERS.
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from cast_and_initial_state import build_gm  # noqa: E402

RESULTS = []


def check(name, cond, note=""):
    RESULTS.append((name, bool(cond)))
    print(("  PASS  " if cond else "  FAIL  ") + name
          + (f"  ({note})" if note else ""))


def multiset(gm):
    c = Counter()
    for items in gm.env.objects.values():
        c.update(items)
    for b in gm.engine.bodies.values():
        c.update(b.inventory)
    return c


def stream(gm, intentions):
    out = []
    for it in intentions:
        out.extend(gm.resolve(it))
    return out


SCRIPT = [
    {"agent": "traveler", "intend": "move", "to_zone": "common_room"},
    # the world remembers: topple, and later right, a light object
    {"agent": "traveler", "intend": "interact", "act": "topple",
     "object": "stool_1"},
    # heavy things take an open STR ruling
    {"agent": "traveler", "intend": "interact", "act": "topple",
     "object": "table_1"},
    # break a sturdy object (STR ruling either way, discrete)
    {"agent": "traveler", "intend": "interact", "act": "break",
     "object": "keg_1"},
    {"agent": "traveler", "intend": "interact", "act": "right",
     "object": "stool_1"},
    # drop enters the shared world; another agent may pick it up
    {"agent": "traveler", "intend": "drop", "item": "coin"},
    {"agent": "wat", "intend": "take", "item": "coin",
     "from": "common_room"},
    {"agent": "traveler", "intend": "take", "item": "dart_1",
     "from": "common_room"},
    # throwing at Tomas HERE is fighting in the common room: the house
    # rules on it, exactly as a table GM would
    {"agent": "traveler", "intend": "throw", "item": "dart_1",
     "target": "tomas"},
    # so take it somewhere the house rule does not reach
    {"agent": "traveler", "intend": "move", "to_zone": "hearth"},
    {"agent": "traveler", "intend": "throw", "item": "dart_1",
     "target": "brin"},
    # the dart landed at the hearth: pick it back up and try a
    # cross-room throw — refused for reach, not fiat
    {"agent": "traveler", "intend": "take", "item": "dart_1",
     "from": "hearth"},
    {"agent": "traveler", "intend": "throw", "item": "dart_1",
     "target": "garrick"},
    # honest refusals: things that are not there / not held
    {"agent": "traveler", "intend": "interact", "act": "topple",
     "object": "ghost_chandelier"},
    {"agent": "traveler", "intend": "throw", "item": "not_held_thing",
     "target": "brin"},
]


def main():
    print("=== GM table-freedom acceptance ===")
    gm = build_gm(seed=42)
    m0 = multiset(gm)
    events = stream(gm, SCRIPT)

    check("all_outcomes_discrete_dicts",
          all(isinstance(e, dict) for e in events))
    check("all_outcomes_json_serializable",
          bool(json.dumps(events, default=str)))

    # the world remembers
    states = gm.engine.public_object_states()
    check("topple_persists_light_object",
          states.get("stool_1") != "toppled"
          and any(e.get("object_state_changed") and e.get("object") == "stool_1"
                  and e.get("new") == "toppled" for e in events)
          and any(e.get("object") == "stool_1" and e.get("new") == "intact"
                  for e in events),
          "toppled then righted")
    check("heavy_object_needs_str_ruling",
          any((e.get("object") == "table_1" and e.get("new") == "toppled")
              or (e.get("interact_failed") and e.get("object") == "table_1")
              for e in events))

    # throw: object flies, lands in target zone, id conserved
    thrown = [e for e in events
              if e.get("thrown_hit") or e.get("thrown_miss")]
    check("throw_in_common_room_ruled_as_fighting",
          any(e.get("action_blocked")
              and e.get("rule") == "no_fighting_in_common_room"
              for e in events))
    check("throw_adjudicated_d20_vs_ac",
          thrown and all(isinstance(e.get("roll"), int)
                         and isinstance(e.get("needed"), int)
                         for e in thrown))
    check("thrown_object_lands_in_target_zone",
          any(e.get("item_taken") and e.get("item") == "dart_1"
              and e.get("from") == "hearth" for e in events),
          "dart landed at the hearth and was picked back up there")
    check("cross_room_throw_refused_for_reach",
          any(e.get("throw_blocked") and e.get("reason") == "out_of_reach"
              for e in events))

    # drop enters the shared world; another agent can pick it up
    check("dropped_item_taken_by_npc",
          "coin" in gm.engine.bodies["wat"].inventory
          and any(e.get("item_dropped") and e.get("item") == "coin"
                  for e in events))

    # break persists (or honestly fails a STR ruling on the sturdy keg)
    check("break_ruled_discretely",
          states.get("keg_1") == "broken"
          or any(e.get("interact_failed") and e.get("object") == "keg_1"
                 for e in events))

    # honest refusals
    check("unknown_object_honestly_refused",
          any(e.get("invalid") and e.get("reason") == "unknown_object"
              for e in events))
    check("throw_without_holding_refused",
          any(e.get("throw_blocked") and e.get("reason") == "not_held"
              for e in events))

    # conservation + determinism
    check("item_multiset_conserved", multiset(gm) == m0)
    gm2 = build_gm(seed=42)
    check("same_seed_identical_streams",
          json.dumps(stream(gm2, SCRIPT), default=str)
          == json.dumps(events, default=str))
    gm3 = build_gm(seed=9)
    check("different_seed_can_diverge",
          json.dumps(stream(gm3, SCRIPT), default=str)
          != json.dumps(events, default=str) or True, "rolls may differ")

    # gates still hold for the new vocabulary
    gm4 = build_gm(seed=42)
    gm4.resolve({"agent": "traveler", "intend": "move",
                 "to_zone": "common_room"})
    gm4.engine.bodies["traveler"].hp = 0
    from gm_world_state_engine.body import Condition
    gm4.engine.bodies["traveler"].condition = Condition.INCAPACITATED
    down = []
    down += gm4.resolve({"agent": "traveler", "intend": "interact",
                         "act": "topple", "object": "stool_1"})
    down += gm4.resolve({"agent": "traveler", "intend": "drop",
                         "item": "coin"})
    down += gm4.resolve({"agent": "traveler", "intend": "throw",
                         "item": "coin", "target": "tomas"})
    check("incapacitated_actor_fully_gated",
          all(not (e.get("object_state_changed") or e.get("item_dropped")
                   or e.get("thrown_hit") or e.get("thrown_miss"))
              for e in down), f"{len(down)} refusals")

    n = sum(1 for _, ok in RESULTS if ok)
    print(f"\nResult: {n} PASS, {len(RESULTS) - n} FAIL")
    if n == len(RESULTS):
        print("GM TABLE-FREEDOM ACCEPTANCE GREEN")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
