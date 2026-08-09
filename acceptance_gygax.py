#!/usr/bin/env python3
"""Gygax-layer acceptance: the 1e table verbs, all discrete."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presentation.session import TavernSession

R = []
def check(n, c, note=""):
    R.append((n, bool(c)))
    print(("  PASS  " if c else "  FAIL  ") + n + (f"  ({note})" if note else ""))

def inv(s):
    return s.gm.pure_view_physical()["traveler"]["inventory"]

s = TavernSession(seed=42); s.start()
# search reveals the hidden (retry until the WIS dice allow)
s.submit("*I walk to the hearth*")
found = False
for _ in range(10):
    if any("lost ring" in ln for ln in s.submit("*I search the floor*")):
        found = True; break
check("search_reveals_hidden_item", found)
lines = s.submit("*I take the lost ring*")
check("revealed_item_is_takeable", "lost_ring" in inv(s))
check("examine_reports_discrete_facts",
      any("in " in ln and "keeping" in ln
          for ln in s.submit("look at the lost ring")))
# give transfers
s.submit("*I give Old Nan the ring*")
check("give_transfers_item",
      "lost_ring" not in inv(s)
      and "lost_ring" in s.gm.engine.bodies["old_nan"].inventory)
# rest heals, throttled
s.gm.engine.bodies["traveler"].hp = 5
l1 = s.submit("*I rest by the fire*")
check("rest_heals_one", s.gm.engine.bodies["traveler"].hp == 6,
      f"hp={s.gm.engine.bodies['traveler'].hp}")
check("rest_throttled",
      any("too soon" in ln.lower() or "stopped" in ln or "can't" in ln
          for ln in s.submit("*I rest again immediately*"))
      or s.gm.engine.bodies["traveler"].hp == 6)
# listen at the curtain (perception allowed bare)
heard = any("Straining, you catch" in ln or "Only the fire" in ln
            for ln in s.submit("listen at the curtain"))
check("listen_is_adjudicated_and_honest", heard)
# tab: chalk and settle
s.submit("*I walk to the common room*"); s.submit("*I walk to the bar*")
t1 = s.submit("*order an ale*")
check("tab_chalked_on_service",
      any("chalks a stroke" in ln for ln in t1))
t2 = s.submit("*I drop the coin*")
check("coin_settles_tab",
      any("wipes the slate clean" in ln for ln in t2))
# close the booth curtain-door
s2 = TavernSession(seed=42); s2.start()
l = s2.submit("*I close the front door*")
check("door_can_be_closed",
      any("door to" in ln for ln in l)
      or not s2.gm.env.doors["front_door"].open)
# weapon honesty: cannot swing what you don't hold
s3 = TavernSession(seed=42); s3.start()
s3.submit("*I walk to the bar*")
lines = s3.submit("*I strike Merrick with a greatsword*")
check("cannot_swing_what_you_do_not_hold",
      not any("greatsword" in ln for ln in lines))
# determinism
def h(seed):
    t = TavernSession(seed=seed); t.start()
    t.submit("*I walk to the hearth*"); t.submit("*I search the floor*")
    t.submit("*I rest by the fire*"); t.tick_ambient(2)
    return t.transcript_hash()
check("gygax_layer_deterministic", h(42) == h(42))

n = sum(1 for _, ok in R if ok)
print(f"\nResult: {n} PASS, {len(R)-n} FAIL")
print("GYGAX " + ("GREEN" if n == len(R) else "RED"))
sys.exit(0 if n == len(R) else 1)
