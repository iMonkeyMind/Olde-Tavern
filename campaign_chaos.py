#!/usr/bin/env python3
"""Campaign 3 — THE AGENT OF CHAOS. The traveler enters purely to
disrupt: violence, theft, vandalism, provocation, then amends — and the
world must hold every subject and object consistent throughout.
Goal (>= 50 clicks, all discrete facts): traveler got barred and
un-barred; >= 3 object conditions changed; >= 5 formal NPC intentions
routed; alert rose and decayed back to calm; zero coherence violations."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from campaign_runner import run_campaign

SCRIPT = [
    "*I kick over the stool*", "*I push over the table*", "/look",
    "*I take the dart*", "*I walk to the hearth*", "*I throw the dart at Brin*",
    "*I do a backflip on the bench*", "*I walk to the common room*",
    "*I walk to the bar*", "*I punch Merrick*", "*I punch Merrick*",
    "*order an ale*", "*I smash the bottle*", "wait", "wait", "wait", "wait",
    "*I drop the coin*", "I am sorry Merrick, I will pay for the damage",
    "I am sorry, truly, it was the road in me",
    "I am sorry Merrick, let me make amends",
    "*order an ale*", "*I set upright the stool*", "/map",
    "*I walk to the common room*", "*I set upright the table*",
    "Tell me nobody holds a grudge over a lively evening", "wait",
    "*I juggle three mugs*", "*I steal the ledger from Garrick*",
    "*I sit by the fire*", "wait", "Old Nan, forgive the noise tonight",
    "wait", "/look",
]

def planner(s, click):
    if click <= len(SCRIPT):
        t = SCRIPT[click - 1]
        if "sorry" in t and s.gm.its.standing_of("traveler").value != "barred":
            return "wait"
        return t
    # persistence: while barred, keep making it right — go to the bar,
    # keep the coin down, and ask again until the house relents
    if s.gm.its.standing_of("traveler").value == "barred":
        view = s.gm.pure_view_physical()
        if view["traveler"]["zone"] not in ("bar", "common_room"):
            return "*I walk to the common room*"
        if view["traveler"]["zone"] != "bar":
            return "*I walk to the bar*"
        if "coin" in view["traveler"]["inventory"]:
            return "*I drop the coin*"
        if s.gm.env.alert_level > 0:
            return "wait"
        return "I am sorry Merrick, I will pay for the damage"
    return ["wait", "The road makes a man loud, friends", "/look",
            "tell me the fire forgives faster than the house"][click % 4]

def goal(s):
    evs = [e for rc in s.orch.routing_log for e in rc.outcomes
           if isinstance(e, dict)]
    was_barred = any(e.get("standing_changed") and e.get("new") == "barred"
                     for e in evs)
    unbarred = any(e.get("authority_exercised") and e.get("act") == "unbar"
                   for e in evs)
    conds = len([e for e in evs if e.get("object_state_changed")])
    npc_i = [rc.intention for rc in s.orch.routing_log
             if rc.channel == "living_engine"
             and isinstance(rc.intention, dict)
             and rc.intention.get("agent") != "traveler"]
    rose = any(e.get("alert_changed") and e.get("new") in ("alert",)
               for e in evs)
    calm_now = s.gm.env.alert_level == 0
    return (was_barred and unbarred and conds >= 3 and len(npc_i) >= 5
            and rose and calm_now)

if __name__ == "__main__":
    r = run_campaign("THE AGENT OF CHAOS", planner, goal,
                     seed=42, min_clicks=50, max_clicks=85)
    ok = r["coherent"] and r.get("met")
    if r["coherent"]:
        s = r["session"]
        evs = [e for rc in s.orch.routing_log for e in rc.outcomes
               if isinstance(e, dict)]
        print("  barred/unbarred:",
              any(e.get("new") == "barred" for e in evs
                  if e.get("standing_changed")),
              any(e.get("act") == "unbar" for e in evs
                  if e.get("authority_exercised")))
        print("  object condition changes:",
              len([e for e in evs if e.get("object_state_changed")]))
        print("  formal NPC intentions:",
              len([rc for rc in s.orch.routing_log
                   if rc.channel == "living_engine"
                   and isinstance(rc.intention, dict)
                   and rc.intention.get("agent") != "traveler"]))
        print("  final alert:", s.gm.env.alert_level,
              " standing:", s.gm.its.standing_of("traveler").value)
    sys.exit(0 if ok else 1)
