#!/usr/bin/env python3
"""Campaign 5 — THE MERCHANT'S PARDON. Chaos -> trust (incl. the tab
settled) -> a NEW crew of three (Wat, Pell, Garrick) convened at the
bar. Goal: barred+unbarred; tab settled to 0; >=3 object condition
changes; all three following at the bar with the traveler; alert 0."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CREW = ("wat", "pell", "garrick")
ASK = {"wat": "Wat, come with me, stand with me at the rail tonight",
       "pell": "Pell, walk with me, friend, come along to the bar",
       "garrick": "Garrick, join me, there is trade in good company"}

def make_planner():
    st = {"ph": 0, "q": [], "asked": {}}
    def zone(s): return s.gm.pure_view_physical()["traveler"]["zone"]
    def barred(s): return s.gm.its.standing_of("traveler").value == "barred"
    def tab(s): return int(s.gm.its.lore_facts.get("traveler_tab", 0))
    def fol(s, n): return s.gm.engine.bodies[n].following == "traveler"
    def planner(s, click):
        if st["q"]:
            return st["q"].pop(0)
        ph = st["ph"]
        if ph == 0:
            st["ph"] = 1
            st["q"] = ["*I push over the bench*", "*I walk to the bar*",
                       "*order an ale*", "*I smash the mug*",
                       "*I punch Merrick*", "*I punch Merrick*"]
            return "*I kick over the stool*"
        if ph == 1:
            if s.gm.env.alert_level > 0:
                return "wait"
            if barred(s):
                if zone(s) != "bar":
                    return "*I walk to the bar*"
                if "coin" in s.gm.pure_view_physical()["traveler"]["inventory"]:
                    return "*I drop the coin*"
                return "I am sorry Merrick, I was worse than the road made me"
            st["ph"] = 2
            st["q"] = ["*I walk to the common room*",
                       "*I set upright the stool*",
                       "*I set upright the bench*",
                       "Merrick, the slate and the damage, I stand for both"]
            return "wait"
        if ph == 2:
            if tab(s) > 0:
                v = s.gm.pure_view_physical()["traveler"]["inventory"]
                if "coin" not in v:
                    cz = next((z for z, o in s.gm.env.objects.items()
                               if "coin" in o), None)
                    if cz and zone(s) != cz:
                        return "*I walk to the " + \
                            {"bar": "bar", "common_room": "common room",
                             "hearth": "hearth"}.get(cz, "common room") + "*"
                    return "*I take the coin*"
                if zone(s) != "bar":
                    return "*I walk to the bar*"
                return "*I drop the coin*"
            st["ph"] = 3
            return "A clean slate is worth more than a full purse"
        if ph == 3:
            if zone(s) != "common_room":
                return "*I walk to the common room*"
            for n in CREW:
                if not fol(s, n) and st["asked"].get(n, 0) < 7:
                    st["asked"][n] = st["asked"].get(n, 0) + 1
                    return ASK[n]
            if all(fol(s, n) for n in CREW):
                st["ph"] = 4
                return "*I walk to the bar*"
            return "wait"
        if ph == 4:
            st["ph"] = 5
            return "Merrick, mugs for honest company, on a clean slate"
        return ["wait", "The rail holds the best of the evening", "/look",
                "Trade travels farther with friends beside it"][click % 4]
    return planner

def goal(s):
    evs = [e for rc in s.orch.routing_log for e in rc.outcomes
           if isinstance(e, dict)]
    wasb = any(e.get("standing_changed") and e.get("new") == "barred"
               for e in evs)
    unb = any(e.get("authority_exercised") and e.get("act") == "unbar"
              for e in evs)
    settled = any(e.get("tab_settled") for e in evs) and \
        int(s.gm.its.lore_facts.get("traveler_tab", 0)) == 0
    conds = len([e for e in evs if e.get("object_state_changed")]) >= 3
    snap = s.gm.pure_view_physical()
    tz = snap["traveler"]["zone"]
    crew = all(s.gm.engine.bodies[n].following == "traveler"
               and snap[n]["zone"] == tz for n in CREW)
    return (wasb and unb and settled and conds and crew and tz == "bar"
            and s.gm.env.alert_level == 0)
