#!/usr/bin/env python3
"""Threat consequence loop acceptance — gap spec §6 (22-29) + durable
institutional grudge (30-36). Deterministic; Stage-4 invents nothing."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presentation.session import TavernSession
from presentation.free_text_mapper import map_utterance
from presentation.combat_stimulus import is_combat_class
from cast_and_initial_state import build_gm
from gm_world_state_engine.its import Standing
import presentation.stage4_backend as sb

R = []
def check(n, c, note=""):
    R.append((n, bool(c)))
    print(("  PASS  " if c else "  FAIL  ") + n + (f"  ({note})" if note else ""))

def cycle_events(s, start):
    return [e for rc in s.orch.routing_log[start:] for e in rc.outcomes
            if isinstance(e, dict)]

print("=== Threat consequence loop acceptance ===")

# ---- 22. mapper: seizure of a person is attack, never speech ----
ok22 = True
for t in ("*grab merrick*", "*pick merrick up*", "*I punch Pell*",
          "*I grapple Tomas*", "*seize Lila*"):
    p = map_utterance(t)
    ok22 &= (p.kind == "gm" and bool(p.intentions)
             and p.intentions[0]["intend"] == "attack" and p.packet is None)
check("mapper_seizure_is_attack_never_speech", ok22)
check("object_pickup_still_take",
      map_utterance("*pick up the stool*").intentions[0]["intend"] == "take")

# ---- 23. miss: target always rolls a reaction ----
s = TavernSession(seed=42); s.start()
s.submit("*I walk to the bar*")
n0 = len(s.orch.routing_log)
s.submit("*I punch Merrick*")
ev = cycle_events(s, n0)
check("miss_is_combat_class", any(e.get("miss") for e in ev))
check("miss_triggers_target_reaction",
      any(e.get("reaction_result") and e.get("agent") == "merrick"
          for e in ev))

# ---- 24. hit: alert + formal NPC intentions in the continuation ----
s2 = TavernSession(seed=42); s2.start()
s2.submit("*I walk to the bar*")
hit_found, ev2 = False, []
for _ in range(6):
    n0 = len(s2.orch.routing_log)
    s2.submit("*I punch Merrick*")
    ev2 = cycle_events(s2, n0)
    if any(e.get("hit") for e in ev2):
        hit_found = True; break
check("hit_achieved_within_6_swings", hit_found)
check("hit_raises_alert", any(e.get("alert_changed") and
      e.get("new") in ("alert", "locked_down") for e in ev2))
npc_intents = [rc.intention for rc in s2.orch.routing_log
               if rc.channel == "living_engine"
               and isinstance(rc.intention, dict)
               and rc.intention.get("agent") != "traveler"]
check("hit_produces_formal_npc_intentions", len(npc_intents) >= 1,
      f"{len(npc_intents)} routed NPC intentions total")
check("npc_consequences_are_formal_kinds",
      all(i.get("intend") in ("attack", "move", "speak", "authority_act",
                              "throw") for i in npc_intents))

# ---- 25. witnesses ----
wit = {e.get("agent") for e in ev2 if e.get("reaction_result")} - {"merrick"}
check("same_zone_witnesses_react", len(wit) >= 1, f"witnesses={sorted(wit)}")

# ---- 26. house rule blocks AND still stimulates ----
s3 = TavernSession(seed=42); s3.start()
n0 = len(s3.orch.routing_log)
s3.submit("*I punch Tomas*")
ev3 = cycle_events(s3, n0)
check("house_rule_blocks_common_room_attack",
      any(e.get("action_blocked") and
          e.get("rule") == "no_fighting_in_common_room" for e in ev3))
check("blocked_attack_is_still_stimulus",
      any(e.get("reaction_result") for e in ev3))

# ---- 27. determinism ----
def fight_hash(seed):
    t = TavernSession(seed=seed); t.start()
    t.submit("*I walk to the bar*")
    for _ in range(3):
        t.submit("*I punch Merrick*")
    t.tick_ambient(4)
    return t.transcript_hash()
check("threat_chain_deterministic", fight_hash(42) == fight_hash(42))
check("different_seed_diverges", fight_hash(42) != fight_hash(9))

# ---- 28. ambient gate ----
s4 = TavernSession(seed=42); s4.start()
s4.submit("*I walk to the bar*")
lines = s4.submit("*I punch Merrick*") + s4.tick_ambient(3)
cozy = [ln for ln in lines if "knows it:" in ln or "Ask " in ln
        or "Same as this" in ln]
check("no_cozy_ambient_during_fight_turn", not cozy)

# ---- 29. negative: peaceful path unchanged ----
s5 = TavernSession(seed=42); s5.start()
n0 = len(s5.orch.routing_log)
s5.submit("Hello there, friends of the hearth")
ev5 = cycle_events(s5, n0)
check("peaceful_speech_not_combat_class",
      not any(is_combat_class(e) for e in ev5))
check("no_reactions_on_hello",
      not any(e.get("reaction_result") for e in ev5))
check("stage4_clamp_still_rejects_actions",
      sb._clamp("*punches back*") is None)

# ---- 30-35. durable institutional grudge + the road back ----
s6 = TavernSession(seed=42); s6.start()
s6.submit("*I walk to the bar*")
s6.submit("*I punch Merrick*")
st1 = s6.gm.its.standing_of("traveler").value
s6.submit("*I punch Merrick*")
st2 = s6.gm.its.standing_of("traveler").value
check("first_offense_demand_order_not_bar", st1 != "barred", f"first={st1}")
check("repeat_offense_gets_barred", st2 == "barred", f"{st1}->{st2}")
check("barred_listed_will_not_serve",
      "traveler" in (s6.gm.its.fact("barkeeper_will_not_serve") or []))
n0 = len(s6.orch.routing_log)
s6.submit("*order an ale*")
check("barred_traveler_refused_service",
      any(e.get("action_blocked") and e.get("fact_key") == "service_policy"
          for e in cycle_events(s6, n0)))
for _ in range(4):
    s6.submit("wait")
s6.submit("*I drop the coin*")
unbarred = False
for _ in range(8):
    s6.submit("I am sorry Merrick, I will pay for the damage")
    if s6.gm.its.standing_of("traveler").value != "barred":
        unbarred = True; break
check("amends_can_lift_the_bar", unbarred,
      f"standing={s6.gm.its.standing_of('traveler').value}")
n0 = len(s6.orch.routing_log)
s6.submit("*order an ale*")
check("service_restored_after_relenting",
      any(e.get("item_taken") for e in cycle_events(s6, n0)))

# ---- 36. a regular who lands a blow loses standing (systemic) ----
g = build_gm(seed=42)
g.resolve({"agent": "wat", "intend": "move", "to_zone": "bar"})
g.resolve({"agent": "pell", "intend": "move", "to_zone": "bar"})
degraded = False
for _ in range(30):
    ev = g.resolve({"agent": "wat", "intend": "attack", "target": "pell"})
    if any(e.get("hit") for e in ev):
        degraded = any(e.get("standing_changed") and e.get("agent") == "wat"
                       and e.get("new") == "guest" for e in ev)
        break
check("regular_who_lands_a_blow_loses_standing", degraded,
      f"wat={g.its.standing_of('wat').value}")

# ---- 37-38. formation is KERNEL-driven, not role-table-driven ----
s8 = TavernSession(seed=42); s8.start()
from cast_and_initial_state import CAST as _CAST
ids = sorted(_CAST)
s8.adapter.apply_threat_packet("the traveler strikes a man by the hearth",
                               ids, "traveler", "hearth", ["brin"])
acc = {a2: (s8.adapter._stimulus[a2].get("access") or {}) for a2 in ids}
cls = {a2: s8.adapter.threat_class(a2) for a2 in ids}
check("threat_classes_read_from_locked_landings",
      all(acc[a2].get("name") for a2 in ids),
      f"names={sorted(set(v.get('name') for v in acc.values()))}")
check("kernel_differentiates_psyches",
      cls["tomas"] == "confront" and acc["tomas"].get("valued") is True
      and cls["old_nan"] == "withdraw"
      and acc["old_nan"].get("name") == "vulnerable",
      f"tomas={cls['tomas']}({acc['tomas'].get('name')}) "
      f"old_nan={cls['old_nan']}({acc['old_nan'].get('name')})")
s8.adapter.clear_threat()

n = sum(1 for _, ok in R if ok)
print(f"\nResult: {n} PASS, {len(R)-n} FAIL")
print("THREAT LOOP " + ("GREEN" if n == len(R) else "RED"))
sys.exit(0 if n == len(R) else 1)
