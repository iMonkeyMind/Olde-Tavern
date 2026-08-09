#!/usr/bin/env python3
"""Seam stress: a misbehaving model at scale must be invisible."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presentation.session import TavernSession
from presentation.stage4_backend import GrokBackend, _clamp

ok = True
def rep(n, c, note=""):
    global ok; ok &= bool(c)
    print(("PASS  " if c else "FAIL  ") + n + (f"  ({note})" if note else ""))

class FlakyGrok(GrokBackend):
    def __init__(self, seed):
        super().__init__(api_key="x")
        self.rng = random.Random(seed)
    def _call(self, ctx, mode):
        r = self.rng.random()
        if r < 0.30:
            return _clamp(self.rng.choice([
                "Steady on, friend.", "The road makes noise of us all.",
                "Warm hands, warmer words.", "Aye, and the fire agrees."]))
        if r < 0.50: return _clamp("*flips the table and attacks*")
        if r < 0.65: return _clamp('Merrick: "as I always say"')
        if r < 0.75: return _clamp("si and fe walk into a bar")
        if r < 0.85: raise RuntimeError("simulated API failure")
        return None

def run(seed):
    s = TavernSession(seed=seed); s.stage4 = FlakyGrok(seed * 7)
    s.start()
    script = ["*I walk to the bar*", "*I punch Merrick*", "wait",
              "Brin, come with me tonight", "*I walk to the hearth*",
              "hello old nan, a cold road tonight", "*order an ale*",
              "*I search the floor*", "I am sorry Merrick",
              "*I kick over the stool*"]
    for i in range(300):
        try:
            s.submit(script[i % len(script)])
            s.tick_ambient(1)
        except Exception as e:
            return None, f"crash at {i}: {e!r}"
    return s, None

s1, err = run(11)
rep("300_clicks_under_flaky_grok_no_crash", err is None, err or "")
if s1:
    bad = [ln for ln in s1.transcript()
           if "flips the table" in ln or "si and fe" in ln
           or 'Merrick: "Merrick' in ln]
    rep("no_violating_model_text_reached_chat", not bad, str(bad[:1]))
    rep("fallbacks_absorbed_silently", s1.stage4.fallbacks > 50,
        f"{s1.stage4.fallbacks}/{s1.stage4.calls} fell back")
    rep("world_stayed_lawful",
        all(-10 <= b.hp <= b.max_hp for b in s1.gm.engine.bodies.values())
        and len(s1.log) <= s1.log.maxlen)
    s2, _ = run(11)
    rep("flaky_runs_deterministic_same_seed",
        s2 and s1.transcript_hash() == s2.transcript_hash())
print("SEAM STRESS " + ("GREEN" if ok else "RED"))
sys.exit(0 if ok else 1)
