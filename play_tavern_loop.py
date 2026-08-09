#!/usr/bin/env python3
"""Minimal residual-honest tavern play loop — real GM only.

Demonstrates one complete cycle:
  formal intention → real GM resolution → discrete outcome events

No Living Engine required for this physical smoke loop.
No FakeGM. Discrete events only. Same seed reconstructible.
"""

from __future__ import annotations
import sys, os, json
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from real_gm_adapter import RealGM

def show(events):
    for e in events:
        print("   ", json.dumps(e, default=str))

def main():
    gm = RealGM(seed=42)
    gm.build_default_roster()
    print("=== Tavern opens (seed 42) ===")
    print("Roster zones:", {aid: b.zone for aid, b in gm.engine.bodies.items()})

    print("\n1. Traveler enters common_room")
    show(gm.resolve({"agent": "traveler", "intend": "move", "to_zone": "common_room"}))

    print("\n2. Traveler takes a chair (improvised)")
    show(gm.resolve({"agent": "traveler", "intend": "take", "item": "chair_1", "from": "common_room"}))

    print("\n3. Tense stranger leaves booth toward common_room")
    show(gm.resolve({"agent": "tense_stranger", "intend": "move", "to_zone": "common_room"}))

    print("\n4. Initiative for a potential scuffle")
    show(gm.start_round(["traveler", "tense_stranger", "regular_1"]))

    print("\n5. Stranger attacks traveler (dagger)")
    # may be blocked by house rule / weapons policy — either way discrete
    show(gm.resolve({"agent": "tense_stranger", "intend": "attack",
                     "target": "traveler", "weapon": "dagger"}))

    print("\n6. Barkeeper demands order")
    show(gm.resolve({"agent": "barkeeper", "intend": "authority_act", "act": "demand_order"}))

    print("\n7. Physical snapshot")
    for aid, snap in gm.pure_view_physical().items():
        print(f"   {aid}: HP {snap['hp']}/{snap['max_hp']} AC {snap['ac']} "
              f"{snap['condition']} @ {snap['zone']} inv={snap['inventory']}")

    print("\n=== Loop complete. Discrete events only. Pure freezes untouched. ===")

if __name__ == "__main__":
    main()
