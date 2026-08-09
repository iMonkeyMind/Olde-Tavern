#!/usr/bin/env python3
import sys
sys.path[:0] = ['.', 'tavern_slice', 'orch_pkg']
from collections import Counter
from presentation.session import TavernSession
from campaign_runner import Audit

VERBS = ["tap", "polish", "nudge", "circle", "study", "salute", "measure",
         "sketch", "balance", "brush", "count", "straighten"]
NOUNS = ["keg", "table", "stool", "chair", "bottle", "mug", "bench",
         "hearth", "floor", "curtain", "slate", "rafter"]
TOPICS = ["the north road", "the harvest", "the ferry toll", "old wars",
          "the weather turning", "a lost dog", "river trade", "the moon",
          "boot leather", "a wedding in spring", "the mill fire",
          "salt prices"]
NAMES = ["Merrick", "Lila", "Brin", "Old Nan", "Garrick", "Wat", "Pell",
         "Tomas"]

def unique_input(k):
    f = k % 7
    if f == 0:
        return f"{NAMES[k % 8]}, tell me of {TOPICS[k % 12]}, " \
               f"stranger to stranger, night {k}"
    if f == 1:
        return f"*I {VERBS[k % 12]} the {NOUNS[(k // 2) % 12]} " \
               f"with care, pass {k}*"
    if f == 2:
        return f"I wonder aloud about {TOPICS[(k // 3) % 12]} " \
               f"and the year {1200 + k}"
    if f == 3:
        return f"*I pace {2 + k % 5} slow steps and listen, round {k}*"
    if f == 4:
        return f"{NAMES[(k // 5) % 8]}, {TOPICS[k % 12]} — " \
               f"what would you wager, count {k}?"
    if f == 5:
        z = ["hearth", "common room", "bar"][k % 3]
        return f"*I walk to the {z}*"
    return f"a toast: to {TOPICS[(k // 7) % 12]}, the {k}th of its name"

s = TavernSession(seed=42)
audit = Audit(s)
out = open("/mnt/user-data/outputs/marathon_unique_log.txt", "w")
def P(x): out.write(x + "\n")
P("MARATHON 1000-UNIQUE — new input every 2 clicks, waits between")
for line in s.start():
    P("      " + line)
audit.check(0, [])
click, total, seen_rc, uniq = 0, 0, 0, set()
idle_lines = 0
while click < 1000:
    click += 1
    if click % 2 == 1:
        text = unique_input(click // 2)
        assert text not in uniq or text.startswith("*I walk"), text
        uniq.add(text)
    else:
        text = "wait"
    audit.feed_utterance(text)
    lines = s.submit(text) + s.tick_ambient(1)
    if text == "wait":
        idle_lines += sum(1 for ln in lines
                          if ln.startswith("* ") and ":" in ln)
    total += len(lines)
    audit.check(click, lines)
    new_npc = [rc.intention for rc in s.orch.routing_log[seen_rc:]
               if rc.channel == "living_engine"
               and isinstance(rc.intention, dict)
               and rc.intention.get("agent") not in (None, "traveler")]
    seen_rc = len(s.orch.routing_log)
    if any("_src" not in i for i in new_npc):
        audit.violations.append((click, "E1", "untraceable intention"))
    P(f"[click {click:>4}] > {text}")
    for ln in lines:
        P("      " + ln)
    if audit.violations:
        P("*** VIOLATIONS ***")
        for c, code, msg in audit.violations:
            P(f"click {c} [{code}] {msg}")
        break
srcs = Counter(d["src"] for d in s.derivations)
P(f"\nclicks:{click} lines:{total} audited:{audit.lines_audited} "
  f"violations:{len(audit.violations)} unique_inputs:{len(uniq)} "
  f"npc_lines_during_idle:{idle_lines} derivations:{len(s.derivations)} "
  f"sources:{dict(srcs)}")
ltm = {a: len(v) for a, v in s._ltm.items() if v}
P(f"retention (long-term entries per NPC): {ltm}")
out.close()
print(f"clicks={click} violations={len(audit.violations)} "
      f"unique={len(uniq)} idle_npc_lines={idle_lines} "
      f"audited={audit.lines_audited}/{total} ltm={sum(ltm.values())}")
