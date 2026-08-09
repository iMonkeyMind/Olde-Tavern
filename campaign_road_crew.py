#!/usr/bin/env python3
"""Campaign 4 — THE ROAD CREW (chaos -> trust -> a party of three).
Goal (all discrete): traveler got BARRED and UNBARRED; >=3 object
condition changes; Old Nan + Brin + Lila all following==traveler and
co-located with the traveler at the hearth; 3 ales laid at the hearth;
alert 0; >=50 clicks; zero coherence violations."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from campaign_runner import run_campaign

CREW = ("old_nan", "brin", "lila")
ASK = {"old_nan": "Old Nan, come with me to the fire, walk with me a while",
       "brin": "Brin, come along with me, friend, stand with me tonight",
       "lila": "Lila, join me by the hearth, walk with me"}

def make_planner():
    st = {"ph": 0, "q": [], "asked": {}}
    def zone(s): return s.gm.pure_view_physical()["traveler"]["zone"]
    def barred(s): return s.gm.its.standing_of("traveler").value == "barred"
    def following(s, n): return s.gm.engine.bodies[n].following == "traveler"
    def ales_held(s):
        return [i for i in s.gm.pure_view_physical()["traveler"]["inventory"]
                if str(i).startswith("ale")]
    def ales_hearth(s):
        return [o for o in s.gm.env.objects.get("hearth", [])
                if str(o).startswith("ale")]
    def planner(s, click):
        if st["q"]:
            return st["q"].pop(0)
        ph = st["ph"]
        if ph == 0:      # ACT I — chaos
            st["ph"] = 1
            st["q"] = ["*I push over the table*", "*I take the dart*",
                       "*I walk to the bar*", "*I punch Merrick*",
                       "*I punch Merrick*", "*order an ale*"]
            return "*I kick over the stool*"
        if ph == 1:      # ACT II — quiet, restitution, amends
            if s.gm.env.alert_level > 0:
                return "wait"
            if zone(s) == "bar" and barred(s):
                if "coin" in s.gm.pure_view_physical()["traveler"]["inventory"]:
                    return "*I drop the coin*"
                return "I am sorry Merrick, I will pay for the damage"
            if barred(s):
                return "*I walk to the bar*"
            st["ph"] = 2
            st["q"] = ["*I walk to the common room*",
                       "*I set upright the stool*",
                       "*I set upright the table*",
                       "*I walk to the hearth*",
                       "*I search the floorboards*"]
            return "Merrick, you keep a fair house, fairer than I deserved"
        if ph == 2:      # trust texture: the found gift
            inv = s.gm.pure_view_physical()["traveler"]["inventory"]
            if "lost_ring" in inv:
                st["ph"] = 3
                return "*I give Old Nan the ring*"
            if "lost_ring" in s.gm.env.objects.get("hearth", []):
                return "*I take the lost ring*"
            if st.get("srch", 0) < 6:
                st["srch"] = st.get("srch", 0) + 1
                return "*I search the floorboards*"
            st["ph"] = 3
            return "wait"
        if ph == 3:      # ACT III — raise the crew (retry the dice)
            for n in CREW:
                if not following(s, n) and st["asked"].get(n, 0) < 6:
                    st["asked"][n] = st["asked"].get(n, 0) + 1
                    return ASK[n]
            if all(following(s, n) for n in CREW):
                st["ph"] = 4
                st["q"] = ["*I walk to the common room*",
                           "*I walk to the bar*", "*order an ale*",
                           "*order an ale*", "*order an ale*",
                           "*I walk to the common room*",
                           "*I walk to the hearth*"]
                return "Friends, the fire is ours tonight"
            return "wait"
        if ph == 4:      # lay the round, hold the circle
            if ales_held(s):
                return "*I drop the ale*"
            st["ph"] = 5
            return "To the road behind and the fire ahead"
        return ["wait", "The fire has the right of it", "/look",
                "A crew is a warmth you carry between rooms"][click % 4]
    return planner

def goal(s):
    evs = [e for rc in s.orch.routing_log for e in rc.outcomes
           if isinstance(e, dict)]
    was_barred = any(e.get("standing_changed") and e.get("new") == "barred"
                     for e in evs)
    unbarred = any(e.get("authority_exercised") and e.get("act") == "unbar"
                   for e in evs)
    conds = len([e for e in evs if e.get("object_state_changed")]) >= 3
    snap = s.gm.pure_view_physical()
    tz = snap["traveler"]["zone"]
    crew = all(s.gm.engine.bodies[n].following == "traveler"
               and snap[n]["zone"] == tz for n in CREW)
    ales = len([o for o in s.gm.env.objects.get("hearth", [])
                if str(o).startswith("ale")]) >= 3
    return (was_barred and unbarred and conds and crew and tz == "hearth"
            and ales and s.gm.env.alert_level == 0)

if __name__ == "__main__":
    r = run_campaign("THE ROAD CREW", make_planner(), goal,
                     seed=42, min_clicks=50, max_clicks=95)
    if r["coherent"]:
        s = r["session"]
        snap = s.gm.pure_view_physical()
        print("  crew:", {n: (s.gm.engine.bodies[n].following,
                              snap[n]["zone"]) for n in CREW})
        print("  ales at hearth:",
              [o for o in s.gm.env.objects.get("hearth", [])
               if str(o).startswith("ale")])
        print("  standing:", s.gm.its.standing_of("traveler").value,
              " alert:", s.gm.env.alert_level)
    sys.exit(0 if r["coherent"] and r.get("met") else 1)
