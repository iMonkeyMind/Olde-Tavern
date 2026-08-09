"""Stage-4 backend seam — pluggable speech surface (build docx §8).

One contract, two implementations:

  RealizerBackend  — the default: deterministic compositional realizer.
  GrokBackend      — xAI Grok via the OpenAI-compatible chat endpoint.

The contract is the docx §8 envelope, enforced HERE regardless of backend:
  * input: pure signature payload, the traveler's evidence spans,
    Authority-public facts, the style hint — NOTHING else;
  * output: 1–4 sentences of prose, length-clamped, speech only;
  * a backend NEVER returns an intention and NEVER mutates state — it
    receives copies and returns a string;
  * ANY failure (no key, timeout, HTTP error, empty/oversized/violating
    output) falls back to the deterministic realizer, so the game always
    plays and never crashes on the network.

Determinism note: template mode is byte-identical per seed. Grok mode is
NOT (a remote model is not a pure function); acceptance suites therefore
run template mode only. Both facts are by design.

Configuration:
  --stage4 templates|grok on play.py / play_web.py
  XAI_API_KEY   (required for grok mode)
  XAI_MODEL     (default "grok-3"), XAI_URL (default api.x.ai endpoint)
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Dict, Optional

from presentation import realizer

STYLE_HINT = ("AOL chatroom, charming tavern, evening, low light. "
              "Warm, not grim.")

MAX_CHARS = 280


def _too_similar(text: str, evidence: str) -> bool:
    """Parrot guard: reject output that merely repeats its evidence."""
    import re as _r
    def toks(t):
        return [w for w in _r.sub(r"[^a-z0-9 ]", "", t.lower()).split()
                if len(w) > 2]
    a, b = toks(text), toks(evidence)
    if not a or not b:
        return False
    overlap = len(set(a) & set(b)) / max(1, len(set(a)))
    run = 0
    bs = " ".join(b)
    for n in range(min(len(a), 8), 3, -1):
        for i in range(len(a) - n + 1):
            if " ".join(a[i:i + n]) in bs:
                run = n
                break
        if run:
            break
    return overlap >= 0.7 or run >= 5


def _clamp(text: Optional[str]) -> Optional[str]:
    """Envelope enforcement: prose only, 1–4 short sentences, no stage
    directions, no intentions, no state claims beyond speech."""
    if not isinstance(text, str):
        return None
    t = text.strip().strip('"').strip()
    # a model must not narrate its own speaker tag ('Lila: "...')
    t = re.sub(r'^[A-Z][\w\' ]{0,14}:\s*"?', "", t).strip().strip('"')
    t = re.sub(r"\s+", " ", t)
    if not t or len(t) > MAX_CHARS:
        return None
    # internal element codes must never leak into the room
    if re.search(r"\b(si|se|ni|ne|ti|te|fi|fe)\b", t.lower()):
        return None
    # a backend must not smuggle actions or metadata
    if re.search(r"[*_\[\]{}<>]|\bI (attack|take|move|grab)\b", t):
        return None
    sentences = re.split(r"(?<=[.!?…])\s+", t)
    return " ".join(sentences[:4])


class RealizerBackend:
    """Deterministic default. Same seed -> byte-identical."""

    name = "templates"

    def speak_reply(self, ctx: Dict) -> str:
        reg = ctx.get("register")
        if reg in ("threat_warn", "threat_peace"):
            return realizer.realize_threat(
                ctx["agent_id"], ctx["lead"], ctx["creative"],
                "warn" if reg == "threat_warn" else "peace",
                aggressor_name=ctx.get("aggressor_name", ""),
                seq=ctx.get("seq", 0))
        return realizer.realize_reply(
            ctx["agent_id"], ctx["lead"], ctx["creative"], ctx["polarity"],
            ctx["evidence"], marks=ctx.get("marks", ()),
            demand=ctx.get("demand", "mild"), surface=ctx.get("surface"),
            seq=ctx.get("seq", 0))

    def speak_ambient(self, ctx: Dict) -> str:
        return realizer.realize_ambient(
            ctx["agent_id"], ctx["lead"], ctx["creative"], ctx["polarity"],
            zone_objects=ctx.get("zone_objects", ()),
            nearby=ctx.get("nearby", ()),
            recent_evidence=ctx.get("recent_evidence", ""),
            seq=ctx.get("seq", 0), surface=ctx.get("surface"))


class GrokBackend:
    """Constrained Grok as Stage-4 expression. Falls back to the realizer
    on any failure or envelope violation — the fallback IS the contract."""

    name = "grok"

    def __init__(self, api_key: Optional[str] = None,
                 model: Optional[str] = None, url: Optional[str] = None,
                 timeout: float = 15.0):
        self.api_key = api_key or os.environ.get("XAI_API_KEY", "")
        self.model = model or os.environ.get("XAI_MODEL", "grok-4-1-fast-non-reasoning")
        self.url = url or os.environ.get(
            "XAI_URL", "https://api.x.ai/v1/chat/completions")
        self.timeout = timeout
        self.fallback = RealizerBackend()
        self.calls = 0
        self.fallbacks = 0

    # -- the ONLY things the model is told: signature + evidence + room --
    def _prompt(self, ctx: Dict, mode: str) -> str:
        sig = {
            "speaker": ctx.get("display", ctx["agent_id"]),
            "rotation_voice": {"leading_element": ctx["lead"],
                               "creative_element": ctx["creative"]},
            "vital_polarity": ctx["polarity"],
            "residual_shell_marks": list(ctx.get("marks", ())),
            "demand": ctx.get("demand", "mild"),
            "surface": ctx.get("surface"),
            "room_public_facts": {
                "zone_objects": list(ctx.get("zone_objects", ())),
                "nearby": list(ctx.get("nearby", ())),
            },
        }
        ev = ctx.get("evidence") or ctx.get("recent_evidence") or ""
        reg = ctx.get("register")
        reg_line = ""
        if reg == "threat_warn":
            reg_line = ("Register: a stern WARNING against violence in "
                        "the room; short, hard, no warmth. ")
        elif reg == "threat_peace":
            reg_line = ("Register: de-escalation; calm the room, "
                        "open hands. ")
        return (
            f"Style: {STYLE_HINT}\n"
            f"Pure signature (authoritative; do not exceed it):\n"
            f"{json.dumps(sig, indent=1)}\n"
            f"The evidence (your ONLY content source — you must TRANSFORM "
            f"it, never repeat it: respond to it in your own voice, quote "
            f"at most three of its words, add no facts): \"{ev}\"\n"
            f"{reg_line}"
            f"Task: ONE in-character spoken line ({mode}), 1-3 sentences, "
            f"under 200 characters. Speech only: no actions, no asterisks, "
            f"no narration, no decisions about what anyone does. If "
            f"residual_shell_marks is non-empty, let the sentence fracture "
            f"slightly. Accumulation polarity asks/draws in; expenditure "
            f"states/gives out. NEVER prefix your line with a speaker "
            f"name and NEVER output internal codes (si, se, ni, ne, ti, "
            f"te, fi, fe) — speak only as a person speaks. Never claim inner experience, feelings-as-fact, memory, or awareness for any NPC; voice observable comportment and the given evidence only.")

    def _call(self, ctx: Dict, mode: str) -> Optional[str]:
        if not self.api_key:
            return None
        body = json.dumps({
            "model": self.model,
            "temperature": 0.7,
            "max_tokens": 90,
            "messages": [
                {"role": "system",
                 "content": ("You are a Stage-4 verbalizer: a constrained "
                             "speech surface for a formal NPC kernel. You "
                             "produce prose only. You never produce "
                             "intentions, actions, or state changes.")},
                {"role": "user", "content": self._prompt(ctx, mode)},
            ],
        }).encode()
        req = urllib.request.Request(
            self.url, data=body, method="POST",
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                payload = json.loads(r.read().decode())
            return _clamp(
                payload["choices"][0]["message"]["content"])
        except Exception:
            return None

    def speak_reply(self, ctx: Dict) -> str:
        self.calls += 1
        try:
            out = self._call(ctx, "a reply to what the traveler just said")
        except Exception:
            out = None          # NOTHING escapes the seam
        ev = str(ctx.get("evidence") or "")
        if out is not None and _too_similar(out, ev):
            out = None          # parroting is not speaking
        if out is None:
            self.fallbacks += 1
            return self.fallback.speak_reply(ctx)
        return out

    def speak_ambient(self, ctx: Dict) -> str:
        self.calls += 1
        try:
            out = self._call(ctx, "ambient tavern small-talk")
        except Exception:
            out = None          # NOTHING escapes the seam
        ev = str(ctx.get("recent_evidence") or "")
        if out is not None and _too_similar(out, ev):
            out = None          # parroting is not speaking
        if out is None:
            self.fallbacks += 1
            return self.fallback.speak_ambient(ctx)
        return out


def make_backend(kind: str = "templates") -> object:
    return GrokBackend() if kind == "grok" else RealizerBackend()
