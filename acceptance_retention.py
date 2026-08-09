#!/usr/bin/env python3
"""Retention registers: kernel-landing-gated memory, adapter tier."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presentation.session import TavernSession

R = []
def check(n, c, note=""):
    R.append((n, bool(c)))
    print(("  PASS  " if c else "  FAIL  ") + n + (f"  ({note})" if note else ""))

s = TavernSession(seed=42); s.start()
V2 = {"valued": True, "bandwidth": 2, "name": "creative"}
U1 = {"valued": False, "bandwidth": 1, "name": "role"}

# working register bounded FIFO
for i in range(6):
    s._remember("brin", f"filler line number {i} spoken plain", "traveler",
                "expenditure", U1)
check("working_register_bounded", len(s._wm["brin"]) == s.WM_CAP,
      f"{len(s._wm['brin'])}/{s.WM_CAP}")
# valued+bw2 consolidates; unvalued does not
s._remember("brin", "my wagon axle cracked on the north road", "traveler",
            "expenditure", V2)
check("valued_landing_consolidates",
      any("axle" in e["gist"] for e in s._ltm.get("brin", [])))
check("unvalued_landing_stays_working_only",
      not any("filler line number 5" in e["gist"]
              for e in s._ltm.get("brin", [])))
# recurrence consolidates even unvalued
s._remember("pell", "the ford was washed out at dusk", "traveler",
            "expenditure", U1)
s._remember("pell", "the ford was washed out at dusk", "traveler",
            "expenditure", U1)
check("recurrence_consolidates",
      any("ford" in e["gist"] for e in s._ltm.get("pell", [])))
# flashbulb: arousal consolidates
s.gm.env.alert_level = 1
s._remember("wat", "a stranger shouted by the door", "the room",
            "expenditure", U1)
s.gm.env.alert_level = 0
check("arousal_consolidates",
      any("stranger" in e["gist"] for e in s._ltm.get("wat", [])))
# cross-TIM differentiation: same words, different landings, different fates
s2 = TavernSession(seed=42); s2.start()
s2._remember("brin", "the old song from the western valleys", "traveler",
             "expenditure", V2)
s2._remember("tomas", "the old song from the western valleys", "traveler",
             "expenditure", U1)
check("same_words_different_retention",
      any("western" in e["gist"] for e in s2._ltm.get("brin", []))
      and not any("western" in e["gist"]
                  for e in s2._ltm.get("tomas", [])))
# long-term cap + lowest-salience eviction
s3 = TavernSession(seed=42); s3.start()
for i in range(14):
    s3._remember("lila", f"remembered thing number {i} of note",
                 "traveler", "expenditure", V2)
s3._remember("lila", "the night the roof caught fire", "traveler",
             "expenditure", None, force_salience=9)
check("longterm_bounded_with_eviction",
      len(s3._ltm["lila"]) <= s3.LTM_CAP
      and any("roof" in e["gist"] for e in s3._ltm["lila"]))
# retrieval surfaces in real speech (template mode, S1-honest)
s4 = TavernSession(seed=42); s4.start()
s4.submit("*I walk to the bar*")
s4._remember("merrick", "my wagon axle cracked on the north road",
             "traveler", "expenditure", V2)
lines = s4.submit("merrick, that cracked axle still weighs on me")
check("recall_surfaces_in_reply",
      any(("wagon" in ln or "north" in ln or "axle" in ln)
          and ln.startswith("* Merrick") for ln in lines),
      (lines[-1] if lines else "")[:60])
# determinism
def h(seed):
    t = TavernSession(seed=seed); t.start()
    t.submit("*I walk to the bar*")
    t._remember("merrick", "my wagon axle cracked on the north road",
                "traveler", "expenditure", V2)
    t.submit("merrick, that cracked axle still weighs on me")
    return repr(t._ltm) + t.transcript_hash()
check("retention_deterministic", h(42) == h(42))

# consent gate: betrayal costs future consent, typologically weighted
s5 = TavernSession(seed=42); s5.start()
s5.submit("*I walk to the hearth*")
s5.submit("Brin, come with me, stand with me tonight")
assert s5.gm.engine.bodies["brin"].following == "traveler"
for _ in range(8):
    lines = s5.submit("*I punch Brin*")
    if any("steps away" in ln for ln in lines):
        break
check("betrayal_severs_and_registers",
      s5.gm.engine.bodies["brin"].following is None
      and s5.adapter._offenses.get("traveler", 0) > 0
      and any("violence" in e["gist"]
              for e in s5._ltm.get("brin", [])))
ref = 0
for k in range(6):
    s5.submit(f"Brin, walk with me again, round {k}")
    if s5.gm.engine.bodies["brin"].following == "traveler":
        break
    ref += 1
refused_while_grudged = ref
check("grudge_demotes_consent", refused_while_grudged >= 1,
      f"{refused_while_grudged} refusals while unamended")
check("gate_is_traceable",
      any(d.get("grudge_shift") for d in s5.derivations))
check("typological_weighting_stored",
      any("val" in e for e in s5._ltm.get("brin", [])))

n = sum(1 for _, okk in R if okk)
print(f"\nResult: {n} PASS, {len(R)-n} FAIL")
print("RETENTION " + ("GREEN" if n == len(R) else "RED"))
sys.exit(0 if n == len(R) else 1)
