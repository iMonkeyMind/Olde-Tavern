#!/usr/bin/env python3
import sys
sys.path[:0] = ['.', 'tavern_slice', 'orch_pkg']
from marathon_unique import unique_input
from presentation.session import TavernSession

s = TavernSession(seed=42)
hits = []
orig = s._recall
def spy(aid, evidence):
    h = orig(aid, evidence)
    if h and h["gist"] != evidence:
        hits.append({"aid": aid, "now": s.gm.engine.turn,
                     "cur": str(evidence)[:58], "gist": h["gist"][:58],
                     "age": s.gm.engine.turn - h["t"], "sal": h["sal"],
                     "rec": h["rec"]})
    return h
s._recall = spy
s.start()
for click in range(1, 1001):
    text = unique_input(click // 2) if click % 2 == 1 else "wait"
    s.submit(text)
    s.tick_ambient(1)

print(f"RECALL EVENTS: {len(hits)} (memory shaped a live reply)")
old = sorted(hits, key=lambda h: -h["age"])[:6]
for h in old:
    print(f"  turn {h['now']:>4} {h['aid']:>8}: heard {h['cur']!r}")
    print(f"         remembered ({h['age']} turns old, sal {h['sal']}, "
          f"x{h['rec']}): {h['gist']!r}")
print("\nWHAT EACH NPC KEPT (long-term registers):")
for aid in sorted(s._ltm):
    lt = s._ltm[aid]
    if not lt:
        continue
    tops = sorted(lt, key=lambda e: (-e["sal"], -e["rec"]))[:3]
    print(f"  {aid} ({len(lt)} entries): " + " | ".join(
        f"[s{e['sal']} x{e['rec']}] {e['gist'][:44]}" for e in tops))
mx = max(hits, key=lambda h: h["age"]) if hits else None
if mx:
    print(f"\nOLDEST RECALL: {mx['aid']} reached back {mx['age']} turns")
