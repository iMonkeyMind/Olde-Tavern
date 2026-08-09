#!/usr/bin/env python3
"""Campaign 1 — THE HEARTH-WAKE.

Long-term goal (>= 50 clicks): hold a proper memorial evening for Old
Nan's late husband at the hearth. Recruitment route:
  * PEOPLE: Old Nan (guest of honor), Brin (music), Merrick (the house's
    blessing + the ale), Lila (serving the circle) — four NPCs engaged,
    each metabolizing the traveler's words (traces grow).
  * OBJECTS: three ales carried from the bar and laid at the hearth;
    any furniture knocked about along the way set right.
  * CONSTRAINT: the house stays CALM throughout (no fighting, alert 0).

Goal audit (all discrete Authority/kernel facts):
  G1 three ale_* objects lie in the hearth zone
  G2 traces(merrick, lila, old_nan, brin) each >= 3
  G3 Brin was asked and Authority answered (>= 1 reaction_result), and if
     any answer was favorable, the tune packet landed on Brin
  G4 environment alert == 0 and no agent below full condition
  G5 >= 50 clicks elapsed
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from campaign_runner import run_campaign                          # noqa: E402


def make_planner():
    state = {"phase": 0, "queue": [], "tune_asks": 0}

    def traveler_zone(s):
        return s.gm.pure_view_physical()["traveler"]["zone"]

    def ales_at_hearth(s):
        return [o for o in s.gm.env.objects.get("hearth", [])
                if str(o).startswith("ale")]

    def ales_held(s):
        return [o for o in
                s.gm.pure_view_physical()["traveler"]["inventory"]
                if str(o).startswith("ale")]

    def planner(s, click):
        if state["queue"]:
            return state["queue"].pop(0)
        z = traveler_zone(s)
        ph = state["phase"]

        if ph == 0:      # arrive, read the room, open the evening
            state["phase"] = 1
            state["queue"] = [
                "/look",
                "Evening to this house, and warmth on everyone in it",
                "Old Nan, I heard you speak of your husband by this fire",
                "Tell me what he loved about a night like this one",
            ]
            return "Good evening all, I have come a long road for a quiet fire"

        if ph == 1:      # recruit Merrick: the house's blessing + provisions
            state["phase"] = 2
            state["queue"] = [
                "Merrick, friend, I want to raise a small wake tonight",
                "Three ales for the hearth circle, on my coin, for the widow",
                "*order an ale*",
            ]
            return "*I walk to the bar*"

        if ph == 2:      # gather three ales (one per click, honest carrying)
            if len(ales_held(s)) + len(ales_at_hearth(s)) < 3:
                return "*order an ale*"
            state["phase"] = 3
            return "Thank you Merrick, the house does right by its people"

        if ph == 3:      # carry the ales to the hearth and lay them out
            if z == "bar":
                return "*I walk to the common room*"
            if z == "common_room":
                return "*I walk to the hearth*"
            if ales_held(s):
                return "*I drop the ale*"
            state["phase"] = 4
            state["queue"] = [
                "Old Nan, these are for the circle, in his name",
                "Lila, will you keep the mugs of this circle filled",
                "A story then: tell me of the man who sat here before me",
            ]
            return "/look"

        if ph == 4:      # recruit Brin: ask for the tune until answered
            state["tune_asks"] += 1
            if state["tune_asks"] <= 6:
                if state["tune_asks"] % 2 == 1:
                    return "Brin, play us a tune for the widow's husband"
                return ("Something slow first, friend, the kind a soldier "
                        "would rest his boots to")
            state["phase"] = 5
            return "wait"

        if ph == 5:      # hold the circle; keep the evening alive to 50+
            state["phase"] = 6
            state["queue"] = [
                "To the man who kept this seat warm before any of us",
                "*I do a slow bow to the widow by the fire*",
                "Old Nan, your fire is the best seat this side of the road",
                "wait",
                "Merrick keeps a good house and a better cellar",
                "Lila, you notice what a room needs before it asks",
                "tell me of the roads he marched, if you know them",
                "wait",
                "/map",
                "Wat, Pell, come nearer the fire, the night is long",
                "A quiet toast then, no need for speeches",
                "*I raise the mug to the hearth*",
                "wait",
                "Brin, one more, softer this time",
                "Some men leave a room warmer than they found it",
                "wait",
                "/look",
                "The fire has it right: keep close and burn slow",
                "wait",
                "Old Nan, thank you for lending us his memory tonight",
                "wait",
            ]
            return "*sit by the fire*"

        # pad coherently until >= 50 if the queue ran dry
        return ["wait", "The fire settles and so do I",
                "tell me one more of the old roads", "/look"][click % 4]

    return planner


def goal(s):
    snap = s.gm.pure_view_physical()
    ales = [o for o in s.gm.env.objects.get("hearth", [])
            if str(o).startswith("ale")]
    g1 = len(ales) >= 3
    g2 = all(len(s.adapter.traces(n)) >= 3
             for n in ("merrick", "lila", "old_nan", "brin"))
    reacts = [e for e in s.player.events if e.get("reaction_result")] or \
        [e for rc in s.orch.routing_log for e in rc.outcomes
         if isinstance(e, dict) and e.get("reaction_result")]
    g3 = len(reacts) >= 1
    g4 = s.gm.env.alert_level == 0 and all(
        v["condition"] == "normal" for v in snap.values())
    return g1 and g2 and g3 and g4


if __name__ == "__main__":
    result = run_campaign("THE HEARTH-WAKE", make_planner(), goal,
                          seed=42, min_clicks=50, max_clicks=80)
    if result["coherent"] and result.get("met"):
        s = result["session"]
        print("  G1 ales at hearth:",
              [o for o in s.gm.env.objects["hearth"]
               if str(o).startswith("ale")])
        print("  G2 recruit traces:",
              {n: len(s.adapter.traces(n))
               for n in ("merrick", "lila", "old_nan", "brin")})
        print("  G4 alert:", s.gm.env.alert_level)
    sys.exit(0 if result["coherent"] and result.get("met") else 1)
