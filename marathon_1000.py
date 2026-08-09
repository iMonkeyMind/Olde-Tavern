#!/usr/bin/env python3
import sys
sys.path[:0] = ['.', 'tavern_slice', 'orch_pkg']
from collections import Counter
from presentation.session import TavernSession
from campaign_runner import Audit

PLAN = []
def block(*x): PLAN.extend(x)
# a long evening: cooperation, chaos, amends, search, gifts, drink,
# rest, listening, a crew — cycled with variation
block("Good evening to this whole house, the road was long",
      "*I walk to the hearth*", "Old Nan, the fire suits you",
      "*I search the floorboards*", "*I search again, slower*",
      "*I search the boards by the settle*", "wait")
block("*I walk to the common room*", "*I walk to the bar*",
      "Merrick, how fares the cellar tonight?", "*order an ale*",
      "*I drink the ale*", "*I give Merrick the coin*", "wait")
block("Brin, come with me, stand with me tonight",
      "*I walk to the common room*", "Lila, join me, walk with me",
      "wait", "/look")
block("*I kick over the stool*", "*I push over the table*",
      "*I walk to the bar*", "*I punch Merrick*", "*I punch Merrick*",
      "wait", "wait", "wait", "wait",
      "*I walk to the common room*", "wait",
      "I am sorry Merrick, truly, it was the road in me",
      "I am sorry, I will make it right",
      "I am sorry Merrick, forgive a tired fool")
block("*I set the stool upright*", "*I set the table upright*",
      "*I walk to the bar*", "Merrick, you keep a patient house",
      "wait", "/look")
block("*I walk to the common room*", "listen at the curtain",
      "*I walk to the hearth*", "*I rest by the fire*",
      "Brin, one of the old tunes, play us a tune", "wait",
      "tell me of the roads north", "wait")
block("All of you, stay here, go your own way",
      "Wat, come with me, walk with me a while",
      "Pell, join us, come along", "*I walk to the common room*",
      "*I walk to the bar*", "*order an ale*", "*I drop the coin*",
      "wait", "/look", "wait")
BASE = list(PLAN)

def planner(s, click):
    snap = s.gm.pure_view_physical()
    tz = snap["traveler"]["zone"]
    # mercy 1: help up anyone downed beside you (exercises assist)
    for n, v in sorted(snap.items()):
        if n != "traveler" and v["zone"] == tz \
                and v["condition"] in ("incapacitated", "unconscious"):
            return f"*I help {n.replace('_', ' ')} up*"
    i = (click - 1) % len(BASE)
    t = BASE[i]
    st = s.gm.its.standing_of("traveler").value
    if "sorry" in t and st != "barred":
        return "wait"
    if t.startswith("*order") and st == "barred":
        return "wait"
    # mercy 2: never grind the innkeeper down by attrition
    if "punch Merrick" in t:
        mb = s.gm.engine.bodies["merrick"]
        if mb.condition.value != "normal" or mb.hp <= 3:
            return "*I kick over the stool*"
    return t

s = TavernSession(seed=42)
audit = Audit(s)
out = open("/mnt/user-data/outputs/marathon_1000_log.txt", "w")
def P(x): out.write(x + "\n")
P("=" * 72)
P("MARATHON 1000 — seed 42 — O/S/L per click + E-derivation, ★=emergent")
P("=" * 72)
for line in s.start():
    P("      " + line)
audit.check(0, [])
click, total, e_fail, seen_rc, seen_der = 0, 0, 0, 0, 0
emergent = []
while click < 1000:
    click += 1
    text = planner(s, click)
    audit.feed_utterance(text)
    lines = s.submit(text) + s.tick_ambient(1)
    total += len(lines)
    audit.check(click, lines)
    # E-check: every new NPC intention traces into the engine
    new_npc = [rc.intention for rc in s.orch.routing_log[seen_rc:]
               if rc.channel == "living_engine"
               and isinstance(rc.intention, dict)
               and rc.intention.get("agent") not in (None, "traveler")]
    seen_rc = len(s.orch.routing_log)
    untagged = [i for i in new_npc if "_src" not in i]
    if untagged:
        e_fail += 1
        audit.violations.append((click, "E1",
                                 f"untraceable NPC intention {untagged[0]}"))
    P(f"\n[click {click:>3}] > {text}   [{len(lines)} lines audited]")
    for ln in lines:
        P("      " + ln)
    for d in s.derivations[seen_der:]:
        star = "★ " if (d["src"] == "native"
                        and any(o not in ("speak", None)
                                for o in d["out"])) else "  "
        if star == "★ ":
            emergent.append((click, d))
        if d["src"] == "native":
            P(f"      {star}derived: {d['agent']} route={d['route']}"
              f"/{d['polarity']} reply_to={d['in_reply_to']} "
              f"-> {d['out']}")
        else:
            P(f"      {star}derived: {d['agent']} src={d['src']} "
              f"band={d.get('band')} landing={d.get('landing')}"
              f"(valued={d.get('valued')}) -> {d['out']}")
    seen_der = len(s.derivations)
    if audit.violations:
        P("\n*** VIOLATIONS ***")
        for c, code, msg in audit.violations:
            P(f"click {c} [{code}] {msg}")
        break
P("\n" + "=" * 72)
srcs = Counter(d["src"] for d in s.derivations)
routes = Counter(d.get("route") for d in s.derivations
                 if d["src"] == "native")
P(f"clicks: {click}  lines: {total}  audited: {audit.lines_audited}  "
  f"violations: {len(audit.violations)}")
P(f"derivations recorded: {len(s.derivations)}  by source: {dict(srcs)}")
P(f"native route verbs: {dict(routes)}")
P(f"★ emergent self-directed acts: {len(emergent)}")
for c, d in emergent[:12]:
    P(f"  click {c}: {d['agent']} {d['route']}/{d['polarity']} "
      f"-> {d['out']}")
snap = s.gm.pure_view_physical()
P(f"final: standing={s.gm.its.standing_of('traveler').value} "
  f"alert={s.gm.env.alert_level} "
  f"tab={s.gm.its.lore_facts.get('traveler_tab')}")
out.close()
print(f"clicks={click} violations={len(audit.violations)} "
      f"derivations={len(s.derivations)} emergent={len(emergent)} "
      f"audited={audit.lines_audited}/{total}")
