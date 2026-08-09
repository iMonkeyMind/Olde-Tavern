#!/usr/bin/env python3
"""Party/companionship acceptance — review-packet fixes A-E verified."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presentation.session import TavernSession
from presentation.free_text_mapper import map_utterance
from presentation import verbalizer as v4

R = []
def check(n, c, note=""):
    R.append((n, bool(c)))
    print(("  PASS  " if c else "  FAIL  ") + n + (f"  ({note})" if note else ""))

REQ = "Brin, your music warms a room — come with me, stand with me"

# C. tune no longer hijacks companion language; request plan forms
check("music_plus_join_is_request_not_tune",
      map_utterance(REQ).kind == "request")
check("tune_needs_perform_verb",
      map_utterance("play us a tune, Brin").kind == "tune"
      and map_utterance("your music is lovely, Brin").kind not in
      ("tune",))
# B. social emote -> request; undirected social -> CHA
check("directed_social_emote_is_request",
      map_utterance("*I beckon Brin to follow me*").kind == "request")
check("undirected_social_emote_is_CHA_task",
      map_utterance("*I toast the whole room grandly*").ability == "CHA")

# A. request -> reaction -> the target's own follow intention (seed 42)
s = TavernSession(seed=42); s.start()
s.submit(REQ)
check("request_can_yield_follow_fact",
      s.gm.engine.bodies["brin"].following == "traveler")
z0 = s.gm.engine.bodies["brin"].zone
s.submit("*I walk to the common room*")
s.submit("*I walk to the bar*")
check("follower_keeps_step_through_zones",
      s.gm.engine.bodies["brin"].zone == "bar", f"from {z0} to bar")
view = s.world_view()
check("map_projection_carries_following",
      any(p.get("following") == "traveler"
          for z in view["zones"].values() for p in z["people"]))
# D. spoken round at the bar transacts (>=2 ales for friends)
n0 = len([i for i in s.gm.pure_view_physical()["traveler"]["inventory"]
          if str(i).startswith("ale")])
s.submit("Merrick, a round for my friends, ales all round")
n1 = len([i for i in s.gm.pure_view_physical()["traveler"]["inventory"]
          if str(i).startswith("ale")])
check("spoken_round_serves_multiple", n1 - n0 >= 2, f"{n1-n0} ales")
# dismissal
s.submit("Brin, stay here a moment, friend")
check("dismissal_unfollows",
      s.gm.engine.bodies["brin"].following is None)
# betrayal severs with reason=violence
s2 = TavernSession(seed=42); s2.start()
s2.submit(REQ)
s2.submit("*I walk to the hearth*")   # follower keeps step; fights legal
sev = False
for _ in range(10):
    lines = s2.submit("*I punch Brin*")
    if any("steps away from you" in ln for ln in lines):
        sev = True; break
check("betrayal_severs_the_bond",
      sev and s2.gm.engine.bodies["brin"].following is None)
# E. verbalizer hygiene
ln = v4.verbalize_task_attempt("I offer Brin a place at my side",
                               {"success": True, "roll": 3, "score": 10,
                                "ability": "CHA"})
check("no_You_I_in_task_lines", not any("You I" in x for x in ln))
# determinism
def h(seed):
    t = TavernSession(seed=seed); t.start()
    t.submit(REQ); t.submit("*I walk to the common room*")
    t.tick_ambient(2)
    return t.transcript_hash()
check("party_path_deterministic", h(42) == h(42))

n = sum(1 for _, ok in R if ok)
print(f"\nResult: {n} PASS, {len(R)-n} FAIL")
print("PARTY " + ("GREEN" if n == len(R) else "RED"))
sys.exit(0 if n == len(R) else 1)
