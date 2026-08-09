#!/usr/bin/env python3
import sys
sys.path[:0] = ['.', 'tavern_slice', 'orch_pkg']
from collections import Counter
from marathon_betrayal import make_planner
from presentation.session import TavernSession

s = TavernSession(seed=42)
planner = make_planner()
s.start()
for click in range(1, 1001):
    s.submit(planner(s, click)); s.tick_ambient(1)
shifts = [d for d in s.derivations if d.get("grudge_shift")]
per = Counter((d["agent"], d["grudge_shift"]) for d in shifts)
accepts = Counter(d["agent"] for d in s.derivations
                  if d["src"] == "request" and "follow" in d["out"])
print("GRUDGE GATE FIRINGS (victim, band-demotion steps) x count:")
for (a, sh), n in sorted(per.items()):
    vio = next((e for e in s._ltm.get(a, [])
                if "violence" in e["gist"]), {})
    print(f"  {a:>6}: shift {sh} x{n}   "
          f"(their flashbulb landed valued={vio.get('val')})")
print("rejoin accepts per victim:", dict(accepts))
print("flashbulb landing per witness:",
      {a: next((e.get("val") for e in v if "violence" in e["gist"]),
               None) for a, v in s._ltm.items()
       if any("violence" in e["gist"] for e in v)})
