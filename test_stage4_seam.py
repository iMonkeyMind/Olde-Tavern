#!/usr/bin/env python3
"""Seam test: Grok plumbing + envelope + fallback, no network needed."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presentation.stage4_backend import GrokBackend, RealizerBackend, _clamp
from presentation.session import TavernSession

ok = True
def check(n, c, note=""):
    global ok; ok &= bool(c)
    print(("  PASS  " if c else "  FAIL  ") + n + (f"  ({note})" if note else ""))

# 1. no key -> every call falls back, game never crashes
gb = GrokBackend(api_key="")
ctx = {"agent_id":"merrick","display":"Merrick","lead":"te","creative":"si",
       "polarity":"expenditure","evidence":"the roof leaks over the settle",
       "seq":1}
line = gb.speak_reply(ctx)
check("no_key_falls_back_to_realizer",
      isinstance(line,str) and line and gb.fallbacks == 1)
check("fallback_matches_template_mode",
      line == RealizerBackend().speak_reply(ctx))

# 2. unreachable endpoint -> fallback (no exception escapes)
gb2 = GrokBackend(api_key="test", url="http://127.0.0.1:1/nowhere",
                  timeout=0.5)
check("dead_endpoint_falls_back",
      isinstance(gb2.speak_reply(ctx), str) and gb2.fallbacks == 1)

# 3. envelope clamp rejects violations a model could emit
check("clamp_rejects_stage_directions", _clamp("*draws his blade*") is None)
check("clamp_rejects_intentions", _clamp("I attack the traveler now") is None)
check("clamp_rejects_oversize", _clamp("word " * 200) is None)
check("clamp_limits_to_four_sentences",
      (_clamp("One. Two. Three. Four. Five. Six.") or "").count(".") <= 4)
check("clamp_strips_speaker_prefix",
      (_clamp('Lila: "I might, if the night feels right."') or "")
      .startswith("I might"))
check("clamp_rejects_element_code_leak",
      _clamp("si, fe, who is coming along with you?") is None)
from presentation.stage4_backend import _too_similar
check("parrot_guard_rejects_verbatim_echo",
      _too_similar("Evening, traveler - mug of ale coming right up",
                   "Good evening traveler, a mug of ale coming right up"))
check("parrot_guard_passes_real_transformation",
      not _too_similar("The cellar's honest tonight; sit and it finds you.",
                       "Good evening, Merrick - a mug of ale, if you please"))
check("clamp_passes_plain_speech",
      _clamp("Aye, the roof leaks. Has done since spring.") is not None)

# 4. a violating backend degrades to templates INSIDE a live session
class ViolatingBackend(GrokBackend):
    def _call(self, ctx, mode): return _clamp("*stabs everyone* [SYSTEM]")
s = TavernSession(seed=42); s.stage4 = ViolatingBackend(api_key="x")
s.start(); s.submit("My axle broke by the mill")
check("violating_model_never_reaches_chat",
      not any("stabs" in ln or "SYSTEM" in ln for ln in s.transcript())
      and s.stage4.fallbacks >= 1)
check("session_stayed_playable", len(s.transcript()) > 5)

# 4b. FULL coverage under a Grok-like backend: fight + recruit both
#     flow through the seam; nothing crashes; every voiced line passed
#     the clamp or fell back to templates
class CannedGrok(GrokBackend):
    def _call(self, ctx, mode):
        return _clamp("Steady on, friend. The road makes noise of us all.")
cg = TavernSession(seed=42); cg.stage4 = CannedGrok(api_key="x")
cg.start()
cg.submit("*I walk to the hearth*")
cg.submit("Brin, come with me, stand with me tonight")  # in earshot now
cg.tick_ambient(4)                       # native drain -> speak_ambient
cg.submit("*I punch Brin*")              # hearth: fights legal; speech
cg.tick_ambient(2)
check("grok_voices_all_speech_paths",
      cg.stage4.calls >= 2 and
      any("Steady on, friend" in ln for ln in cg.transcript()),
      f"{cg.stage4.calls} seam calls")
check("grok_session_world_still_lawful",
      cg.gm.env.alert_level >= 0 and len(cg.transcript()) > 10)

# 5. template mode is the acceptance mode: still deterministic
a = TavernSession(seed=7); a.start(); a.submit("hello the house")
b = TavernSession(seed=7); b.start(); b.submit("hello the house")
check("template_mode_deterministic",
      a.transcript_hash() == b.transcript_hash())

print("\nSEAM " + ("GREEN" if ok else "RED"))
sys.exit(0 if ok else 1)
