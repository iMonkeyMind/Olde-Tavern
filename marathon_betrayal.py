#!/usr/bin/env python3
import sys
sys.path[:0] = ['.', 'tavern_slice', 'orch_pkg']
from collections import Counter
from marathon_unique import unique_input
from presentation.session import TavernSession
from campaign_runner import Audit

CYCLE = ["GREET", "RECRUIT", "WALK", "BETRAY", "AGAIN", "WAIT", "WAIT",
         "WAIT", "WAIT", "AMEND", "AMEND", "AMEND", "RIGHT", "REJOIN",
         "FILL", "FILL", "FILL", "FILL", "FILL", "FILL"]
VICTIMS = ["brin", "wat", "pell"]

def make_planner():
    st = {"i": 0}
    def planner(s, click):
        snap = s.gm.pure_view_physical()
        vic = VICTIMS[(click // len(CYCLE)) % 3]
        vb = s.gm.engine.bodies[vic]
        step = CYCLE[st["i"] % len(CYCLE)]
        st["i"] += 1
        std = s.gm.its.standing_of("traveler").value
        if step == "GREET":
            return f"{vic.replace('_',' ').title()}, a fine night, friend"
        if step == "RECRUIT":
            return f"{vic.replace('_',' ').title()}, come with me, " \
                   f"stand with me, round {click}"
        if step == "WALK":
            return "*I walk to the hearth*" if snap["traveler"]["zone"] \
                != "hearth" else "*I walk to the common room*"
        if step in ("BETRAY", "AGAIN"):
            if vb.condition.value == "normal" and vb.hp > 3 \
                    and vb.zone == snap["traveler"]["zone"]:
                return f"*I punch {vic.replace('_',' ')}*"
            return "*I kick over the stool*"
        if step == "AMEND":
            if std == "barred":
                return f"I am sorry, truly, forgive me"
            return "wait"
        if step == "RIGHT":
            return "*I set the stool upright*"
        if step == "REJOIN":
            return f"{vic.replace('_',' ').title()}, walk with me " \
                   f"again, if you can, round {click}"
        if step == "FILL":
            return unique_input(click) if click % 2 else "wait"
        return "wait"
    return planner

s = TavernSession(seed=42)
audit = Audit(s)
hits = []
orig = s._recall
def spy(aid, ev):
    h = orig(aid, ev)
    if h and h["gist"] != ev:
        hits.append((s.gm.engine.turn, aid, h["gist"][:50],
                     s.gm.engine.turn - h["t"]))
    return h
s._recall = spy
planner = make_planner()
out = open("/mnt/user-data/outputs/betrayal_1000_log.txt", "w")
def P(x): out.write(x + "\n")
P("MARATHON 1000-BETRAYAL — trust broken and rebuilt, instrumented")
for line in s.start():
    P("      " + line)
audit.check(0, [])
click, seen_rc, total = 0, 0, 0
timeline = []
severs, rejoins, bars, unbars = 0, 0, 0, 0
while click < 1000:
    click += 1
    text = planner(s, click)
    audit.feed_utterance(text)
    lines = s.submit(text) + s.tick_ambient(1)
    total += len(lines)
    audit.check(click, lines)
    new_npc = [rc.intention for rc in s.orch.routing_log[seen_rc:]
               if rc.channel == "living_engine"
               and isinstance(rc.intention, dict)
               and rc.intention.get("agent") not in (None, "traveler")]
    seen_rc = len(s.orch.routing_log)
    if any("_src" not in i for i in new_npc):
        audit.violations.append((click, "E1", "untraceable"))
    for ln in lines:
        if "steps away from you" in ln:
            severs += 1; timeline.append((click, "SEVER", ln[2:50]))
        if "falls in beside" in ln:
            rejoins += 1
        if "counts you as barred" in ln:
            bars += 1; timeline.append((click, "BARRED", ""))
        if "relents" in ln:
            unbars += 1; timeline.append((click, "FORGIVEN", ""))
    P(f"[click {click:>4}] > {text}")
    for ln in lines:
        P("      " + ln)
    if audit.violations:
        P("*** VIOLATIONS ***")
        for c, code, msg in audit.violations:
            P(f"click {c} [{code}] {msg}")
        break
off = dict(s.adapter._offenses)
viol_mem = {a: [e["gist"][:44] for e in v if "violence" in e["gist"]]
            for a, v in s._ltm.items()
            if any("violence" in e["gist"] for e in v)}
P(f"\nclicks:{click} violations:{len(audit.violations)} "
  f"audited:{audit.lines_audited}/{total}")
P(f"TRUST LEDGER: severs:{severs} rejoins:{rejoins} "
  f"barred:{bars} forgiven:{unbars}")
P(f"offense memory (adapter): {off}")
P(f"violence flashbulbs held: " + str({a: len(v)
                                       for a, v in viol_mem.items()}))
P(f"recall events: {len(hits)}; violence recalls: "
  f"{sum(1 for _, _, g, _ in hits if 'violence' in g)}")
P("timeline (first 14):")
for t in timeline[:14]:
    P(f"  click {t[0]:>4} {t[1]} {t[2]}")
out.close()
print(f"clicks={click} viol={len(audit.violations)} severs={severs} "
      f"rejoins={rejoins} bars={bars} unbars={unbars} "
      f"offenses={off} recalls={len(hits)} "
      f"vio_recalls={sum(1 for _,_,g,_ in hits if 'violence' in g)}")
