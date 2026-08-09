"""GM World State Engine — Phase 5: minimal tavern loop.

One complete cycle wired end-to-end:

  Living Engine intention (stubbed) --> GM resolution --> outcome event
  Player intention                  --> GM resolution --> outcome event

The Living Engine here is a STUB queue standing in for the real one; the
real Living Engine remains fully separate. Outcome events printed below are
exactly what would be fed back as pure traces / Authority input.

Run:  python -m gm_world_state_engine.demo_loop
"""

from __future__ import annotations

from .tavern import build_tavern_slice


def main() -> None:
    gm = build_tavern_slice(seed=7)

    # -- stub feeds: formal intentions only, no personality inside this engine
    player_intentions = [
        {"agent": "traveler", "intend": "open_door", "door": "front_door"},
        {"agent": "traveler", "intend": "move", "to_zone": "common_room"},
        {"agent": "traveler", "intend": "move", "to_zone": "bar"},
        {"agent": "traveler", "intend": "take", "item": "mug", "from": "bar"},
        {"agent": "traveler", "intend": "speak", "content": "An ale, please."},
    ]
    living_engine_intentions = [
        {"agent": "barkeeper", "intend": "speak", "content": "Coming right up."},
        {"agent": "tense_stranger", "intend": "move", "to_zone": "common_room"},
        {"agent": "tense_stranger", "intend": "move", "to_zone": "bar"},
        {"agent": "tense_stranger", "intend": "attack", "target": "traveler",
         "weapon": "sword"},
    ]

    print("=== Player turn: Traveler enters ===")
    for it in player_intentions:
        for ev in gm.resolve(it):
            print("  outcome:", ev)

    print("\n=== Living Engine turn: NPCs act ===")
    for it in living_engine_intentions:
        for ev in gm.resolve(it):
            print("  outcome:", ev)

    print("\n=== Violence started: initiative (GM-owned) ===")
    for ev in gm.start_round(["traveler", "tense_stranger", "barkeeper"]):
        print("  outcome:", ev)

    print("\n=== Reaction roll for a bystander (result goes BACK to Living Engine) ===")
    for ev in gm.npc_reaction("regular_1"):
        print("  outcome:", ev)

    print("\n=== Traveler fights back with an improvised mug ===")
    for ev in gm.resolve({"agent": "traveler", "intend": "attack",
                          "target": "tense_stranger", "weapon": "mug"}):
        print("  outcome:", ev)

    print("\n=== ITS: house rule blocks a swing in the common room ===")
    gm.bodies["regular_1"].zone = "common_room"
    gm.bodies["regular_2"].zone = "common_room"
    for ev in gm.resolve({"agent": "regular_2", "intend": "attack",
                          "target": "regular_1", "weapon": "fist"}):
        print("  outcome:", ev)

    print("\n=== ITS: ownership blocks taking the barkeeper's key ===")
    for ev in gm.resolve({"agent": "traveler", "intend": "take",
                          "item": "spare_key", "from": "bar"}):
        print("  outcome:", ev)

    print("\n=== ITS: barkeeper exercises authority (intention from Living Engine) ===")
    for it in [
        {"agent": "barkeeper", "intend": "authority_act", "act": "bar",
         "target": "tense_stranger"},
        {"agent": "barkeeper", "intend": "authority_act", "act": "demand_order"},
    ]:
        for ev in gm.resolve(it):
            print("  outcome:", ev)

    print("\n=== ITS: barred stranger tries to re-enter ===")
    gm.bodies["tense_stranger"].zone = "door_exterior"
    for ev in gm.resolve({"agent": "tense_stranger", "intend": "move",
                          "to_zone": "common_room"}):
        print("  outcome:", ev)

    print("\n=== Lore: reservation licensed the stranger's booth (fresh engine) ===")
    gm2 = build_tavern_slice(seed=11)
    gm2.bodies["tense_stranger"].zone = "common_room"
    for ev in gm2.resolve({"agent": "tense_stranger", "intend": "move",
                           "to_zone": "private_booth"}):
        print("  outcome:", ev)

    print("\n=== Lore: weapons policy blocks a drawn sword in the common room ===")
    gm2.its.house_rules.discard("no_fighting_in_common_room")  # only the fact remains
    gm2.bodies["tense_stranger"].zone = "common_room"
    gm2.bodies["regular_1"].zone = "common_room"
    for ev in gm2.resolve({"agent": "tense_stranger", "intend": "attack",
                           "target": "regular_1", "weapon": "sword"}):
        print("  outcome:", ev)

    print("\n=== Lore: a landed blow writes last_fight_turn ===")
    gm2.bodies["tense_stranger"].zone = "bar"
    gm2.bodies["regular_1"].zone = "bar"
    for _ in range(20):
        evs = gm2.resolve({"agent": "tense_stranger", "intend": "attack",
                           "target": "regular_1", "weapon": "fist"})
        if any(e.get("hit") for e in evs):
            for ev in evs:
                print("  outcome:", ev)
            break

    print("\n=== Lore: barring updates will-not-serve list and clears reservation ===")
    for ev in gm2.resolve({"agent": "barkeeper", "intend": "authority_act",
                           "act": "bar", "target": "tense_stranger"}):
        print("  outcome:", ev)

    print("\n=== Lore: last call — no more drinks ===")
    gm2.its.lore_facts["last_call_active"] = True
    gm2.bodies["traveler"].zone = "bar"
    for ev in gm2.resolve({"agent": "traveler", "intend": "take",
                           "item": "mug", "from": "bar"}):
        print("  outcome:", ev)

    print(f"\nTotal discrete events emitted: {len(gm.event_log)} (+{len(gm2.event_log)} in lore demo)")
    print("Environment now:", {"noise": gm.env.noise,
                               "alert_level": gm.env.alert_level})
    print("Institution now:", {
        "alert": gm.its.alert.value,
        "standing": {a: s.value for a, s in gm.its.standing.items()},
        "ownership": dict(gm.its.ownership),
    })
    print("Lore-facts (lore demo engine):", dict(gm2.its.lore_facts))


if __name__ == "__main__":
    main()
