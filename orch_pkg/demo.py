"""Demo: the tavern vertical slice closed loop with the orchestrator routing.

Run:  python demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tavern_orchestrator import TavernOrchestrator, TRAVELER_AGENT_ID
from tests.fakes import FakeGMWorldState, FakeLivingEngine, ListPlayerSink


def main():
    le = FakeLivingEngine()
    gm = FakeGMWorldState(seed=2026)
    player = ListPlayerSink()
    orch = TavernOrchestrator(living_engine=le, gm=gm, player=player)

    print("== Phase 2: Traveler swings at the bartender ==")
    events = orch.route_player_intention(
        {"agent": TRAVELER_AGENT_ID, "intend": "attack", "target": "bartender"}
    )
    for e in events:
        print("  ->", e)

    print("\n== Phase 3: Living Engine forms NPC intentions; orchestrator routes ==")
    intentions = le.form_intentions()  # formed by the Living Engine, not us
    for i in intentions:
        print("  in:", i)
    for e in orch.route_npc_intentions(intentions):
        print("  ->", e)

    print("\n== Phase 4: round sequencing + bard's reaction ==")
    for e in orch.start_round(["traveler", "bartender", "bard"]):
        print("  ->", e)
    for e in orch.npc_reaction("bard", stimulus="tavern brawl"):
        print("  ->", e)

    print("\n== Reconstructibility log ==")
    for c in orch.routing_log:
        print(f"  [{c.seq}] {c.channel}: {c.intention} -> {len(c.outcomes)} event(s)")

    print("\nTraveler observed", len(player.received), "event(s);",
          "Living Engine received traces for",
          sorted({a for a, _ in le.received}))


if __name__ == "__main__":
    main()
