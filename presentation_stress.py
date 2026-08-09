#!/usr/bin/env python3
"""Presentation-layer stress: the full playable stack under abuse.
A. utterance fuzz: 1200 hostile/random inputs, zero exceptions
B. long-session soak: 400 clicks, bounded memory, bounded log
C. determinism under load: 150 mixed clicks x2, identical transcripts
"""
import os, random, string, sys, time, tracemalloc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presentation.session import TavernSession

ok = True
def report(n, c, note=""):
    global ok; ok &= bool(c)
    print(("PASS  " if c else "FAIL  ") + n + (f"  ({note})" if note else ""))

WORDS = ("I you the a my push take throw sit go bar fire ale mug Tomas Brin "
         "Merrick stool table smash flip juggle sing story war coin drop "
         "*break dance whisper shout door key booth curtain dagger friend *"
         "attack look map help about quit wait").split()

def fuzz_text(rng):
    k = rng.random()
    if k < 0.25:
        return "".join(rng.choice(string.printable) for _ in range(rng.randint(0, 60)))
    if k < 0.5:
        return " ".join(rng.choice(WORDS) for _ in range(rng.randint(1, 12)))
    if k < 0.6:
        return rng.choice(["", " ", "\t", "/"+ "".join(rng.choice(string.ascii_lowercase) for _ in range(6)), '"' * 7, "*" * 20, "🗡️" * 5, "\\x00\\n\\r"])
    if k < 0.8:
        return "*I " + " ".join(rng.choice(WORDS) for _ in range(rng.randint(2, 8))) + "*"
    return rng.choice(["I " + " ".join(rng.choice(WORDS) for _ in range(6)),
                       "tell me " + " ".join(rng.choice(WORDS) for _ in range(5)),
                       "say " + " ".join(rng.choice(WORDS) for _ in range(5))])

# A. fuzz
rng = random.Random(1337)
s = TavernSession(seed=42); s.start()
t0, errs = time.time(), 0
for i in range(1200):
    try:
        txt = fuzz_text(rng)
        if txt.strip().lower() in ("/quit", "quit", "exit", "/exit"):
            continue
        s.submit(txt)
        if i % 3 == 0:
            s.tick_ambient(1)
    except Exception as e:
        errs += 1
        print("   EXC:", repr(txt)[:60], "->", type(e).__name__, e)
        if errs > 3: break
report("fuzz_1200_no_exceptions", errs == 0, f"{time.time()-t0:.1f}s")
report("fuzz_log_bounded", len(s.log) <= s.log.maxlen)
report("fuzz_world_intact",
       all(-10 <= b.hp <= b.max_hp for b in s.gm.engine.bodies.values()))

# B. soak
tracemalloc.start()
s2 = TavernSession(seed=5); s2.start()
t0 = time.time()
for i in range(400):
    s2.submit(["hello there room", "*I walk to the bar*", "*order an ale*",
               "*I walk to the common room*", "*I push over the stool*",
               "*I set upright the stool*", "tell me of the road", "/look",
               "/map", "*I do a backflip*"][i % 10])
    s2.tick_ambient(1)
peak = tracemalloc.get_traced_memory()[1] / 1e6
report("soak_400_clicks", True, f"{time.time()-t0:.1f}s, peak {peak:.0f}MB")
report("soak_memory_bounded", peak < 200, f"{peak:.0f}MB")
report("soak_log_bounded", len(s2.log) <= s2.log.maxlen)
report("soak_traces_grow", sum(len(s2.adapter.traces(n))
                               for n in s2.adapter.knot_names) > 50)

# C. determinism under load
def run150(seed):
    t = TavernSession(seed=seed); t.start()
    for i in range(150):
        t.submit(["My axle broke by the mill", "*I sit by the fire*",
                  "*I juggle three mugs*", "*order an ale*",
                  "*I walk to the bar*", "*I walk to the common room*"][i % 6])
        t.tick_ambient(2)
    return t.transcript_hash()
h1, h2 = run150(11), run150(11)
report("determinism_150_clicks_x2", h1 == h2, h1[:16])
report("different_seed_diverges", run150(12) != h1)

print("\nPRESENTATION STRESS " + ("GREEN" if ok else "RED"))
sys.exit(0 if ok else 1)
