#!/usr/bin/env python3
"""Campaign 2 — THE MERCHANT'S TABLE (different route, recruits, seed).

Long-term goal (>= 50 clicks): broker Garrick's trade evening at the
common-room table by the booth curtain. Recruitment route (disjoint from
Campaign 1's hearth circle):
  * PEOPLE: Garrick (the principal, engaged through the curtain from the
    common room), Merrick (supplier), Wat and Pell (the local witnesses
    a fair deal needs) — four NPCs, none of them Campaign 1 recruits
    except the innkeeper every tavern deal passes through.
  * OBJECTS: the bottle and two mugs carried from the bar to the common
    room table; the traveler's coin staked (dropped) beside them.
  * CRAFT: the deal is closed on adjudicated tasks — count the terms
    (INT), pitch them (CHA) — at least two successes across abilities.
  * CONSTRAINT: alert stays 0; anything toppled en route set right.

Goal audit (discrete facts only):
  G1 bottle, mug_1, mug_2 all lie in common_room
  G2 coin lies in common_room (the stake is on the table)
  G3 traces(garrick, merrick, wat, pell) each >= 3
  G4 >= 2 successful task_results spanning >= 2 abilities
  G5 alert == 0; no object left toppled or broken
  G6 >= 50 clicks
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from campaign_runner import run_campaign                          # noqa: E402


def make_planner():
    st = {"phase": 0, "queue": []}

    def zone(s):
        return s.gm.pure_view_physical()["traveler"]["zone"]

    def held(s, prefix):
        return [o for o in
                s.gm.pure_view_physical()["traveler"]["inventory"]
                if str(o).startswith(prefix)]

    def in_common(s, item):
        return item in s.gm.env.objects.get("common_room", [])

    def task_successes(s):
        evs = [e for rc in s.orch.routing_log for e in rc.outcomes
               if isinstance(e, dict) and e.get("task_result")
               and e.get("success")]
        return {e.get("ability") for e in evs}, len(evs)

    def planner(s, click):
        if st["queue"]:
            return st["queue"].pop(0)
        ph = st["phase"]

        if ph == 0:      # open: engage Garrick through the curtain
            st["phase"] = 1
            st["queue"] = [
                "Garrick, I hear a merchant with a half empty purse "
                "still knows where full ones travel",
                "I have a deal that needs a table, witnesses, and drink",
                "Wat, Pell, a fair deal needs honest locals watching it",
            ]
            return "Good evening, I come with trade on my mind and coin in hand"

        if ph == 1:      # supplier: Merrick, then fetch vessels
            st["phase"] = 2
            st["queue"] = [
                "Merrick, the bottle and two mugs for the table, "
                "there is work in it for the house",
                "*take the bottle*",
                "*take the mug*",
                "*take the mug*",
            ]
            return "*I walk to the bar*"

        if ph == 2:      # carry to the common-room table, lay the stake
            if zone(s) == "bar":
                return "*I walk to the common room*"
            if held(s, "bottle"):
                return "*drop the bottle*"
            if held(s, "mug"):
                return "*drop the mug*"
            if held(s, "coin"):
                return "*I drop the coin*"
            st["phase"] = 3
            return "/look"

        if ph == 3:      # the craft: count the terms, pitch the terms
            abilities, n = task_successes(s)
            if n < 2 or len(abilities) < 2:
                st["queue"] = [
                    "*I recite the terms of the deal from memory, *"
                    "every count and carriage",
                    "*I make the pitch to the whole table with open hands*",
                ]
                return "*I count out the terms on my fingers*"
            st["phase"] = 4
            return "Garrick, the table is set, the stake is down, "\
                   "the terms are counted"

        if ph == 4:      # hold the table; witnesses and house engaged
            st["phase"] = 5
            st["queue"] = [
                "Wat, you saw the count, say so if it was fair",
                "Pell, your word carries in this house",
                "wait",
                "Merrick, the house takes its cut when the deal closes",
                "Garrick, the coin stays on the table until you nod",
                "wait",
                "/map",
                "A deal made before witnesses is worth two made in the dark",
                "tell me what road the goods will take",
                "wait",
                "The price is the price, and the table heard it",
                "wait",
                "*I shake on it in front of the whole room*",
                "Wat, Pell, drink to it, the mugs are on the table",
                "wait",
                "/look",
                "Garrick, a pleasure, as all honest trade is",
                "wait",
                "The ledger will say tonight went well",
                "wait",
            ]
            return "*sit at the table*"

        return ["wait", "The deal rests easy on the table", "/look",
                "tell me of the next market day"][click % 4]

    return planner


def goal(s):
    g1 = all(i in s.gm.env.objects.get("common_room", [])
             for i in ("bottle", "mug_1", "mug_2"))
    g2 = "coin" in s.gm.env.objects.get("common_room", [])
    g3 = all(len(s.adapter.traces(n)) >= 3
             for n in ("garrick", "merrick", "wat", "pell"))
    evs = [e for rc in s.orch.routing_log for e in rc.outcomes
           if isinstance(e, dict) and e.get("task_result") and e.get("success")]
    g4 = len(evs) >= 2 and len({e.get("ability") for e in evs}) >= 2
    g5 = s.gm.env.alert_level == 0 and not s.gm.engine.public_object_states()
    return g1 and g2 and g3 and g4 and g5


if __name__ == "__main__":
    result = run_campaign("THE MERCHANT'S TABLE", make_planner(), goal,
                          seed=1974, min_clicks=50, max_clicks=85)
    if result["coherent"]:
        s = result["session"]
        common = s.gm.env.objects.get("common_room", [])
        print("  G1/G2 table:", [i for i in common
                                 if i in ("bottle", "mug_1", "mug_2", "coin")])
        print("  G3 recruit traces:",
              {n: len(s.adapter.traces(n))
               for n in ("garrick", "merrick", "wat", "pell")})
        evs = [e for rc in s.orch.routing_log for e in rc.outcomes
               if isinstance(e, dict) and e.get("task_result")
               and e.get("success")]
        print("  G4 task successes:",
              [(e.get("ability"), e.get("roll")) for e in evs])
        print("  G5 alert:", s.gm.env.alert_level,
              " conditions:", s.gm.engine.public_object_states())
    sys.exit(0 if result["coherent"] and result.get("met") else 1)
