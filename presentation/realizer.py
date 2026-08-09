"""Stage-4 compositional realizer — generative NPC speech WITHOUT an LLM.

Principle: a sentence is an UNPACKING of work already done, never new
intention. Its parts come from exactly three lawful sources:

  1. The pure signature (locked): the rotation's ego pair fixes the
     VOICE (lexicon pools per element, derived from the locked faces);
     polarity fixes the MODE (accumulation draws in / expenditure gives
     out); Shell marks fracture the syntax; demand shortens it; optional
     surface (kappa/style_pole) tilts coloring and is never load-bearing.
  2. The traveler's own words: the evidence spans that rode in the
     Coordinate Packet. The human's utterance is already saturated; the
     realizer performs grammatical transforms of it (person-flip, clip,
     echo) and ADDS NO CONTENT the human did not supply.
  3. Authority-public facts: zone, nearby names, objects present — the
     shared physical room.

Selection among grammatical variants is a stable hash of (agent, seq,
content): deterministic, so same seed -> byte-identical transcripts.

The realizer returns TEXT ONLY. It never returns an intention and never
mutates pure or GM state. Atoms below are authored (as all closed
lexicons are); sentences are compositions and are not stored anywhere.
"""

from __future__ import annotations

import hashlib
import re
from typing import Dict, List, Optional, Sequence

# ------------------------------------------------------------ selection ---


def _pick(pool: Sequence[str], *key) -> str:
    h = hashlib.sha256("\x1f".join(str(k) for k in key).encode()).digest()
    return pool[int.from_bytes(h[:4], "big") % len(pool)]


def _chance(p_num: int, p_den: int, *key) -> bool:
    h = hashlib.sha256(("c" + "\x1f".join(str(k) for k in key)).encode())
    return int.from_bytes(h.digest()[:2], "big") % p_den < p_num


# ------------------------------------------------- element voice lexicon --
# Derived from the locked faces: each information element contributes a
# small closed pool of clause-atoms in its register. Composition, not
# quotation: no full sentence below is ever emitted as-is.

ELEMENT_CLAUSE = {
    "si": ["that sits warm", "a body remembers such things",
           "the fire would agree", "it settles, given a chair",
           "warmth holds longer than talk", "easy does it"],
    "se": ["here and now, then", "firm ground, that",
           "a thing you can put your hand to", "no arguing with what stands",
           "press it and see", "it holds or it doesn't"],
    "ni": ["it'll come round again", "give it time and it shows",
           "that was always heading somewhere", "the shape of it was set early",
           "wait long enough and you see the whole road",
           "some things arrive before they happen"],
    "ne": ["there's more in that than shows", "that could turn a few ways",
           "pull that thread and see", "an odd door, but a door",
           "who knows what it opens", "it wants trying"],
    "te": ["there's work in that", "worth a fair price, that",
           "someone has to keep the count", "it either pays or it doesn't",
           "done is better than said", "the ledger doesn't lie"],
    "ti": ["there's a shape to it", "it holds together, mostly",
           "follow it through and it squares", "one thing at a time, in order",
           "the why of it matters", "sound, if you look close"],
    "fe": ["the room hears it", "say it louder and the rafters join",
           "that lifts the evening", "everyone feels that one",
           "a mood like that travels", "the house takes note"],
    "fi": ["that's a true thread", "some bonds keep",
           "a thing like that stays with a person", "close to the heart, that",
           "not everything is for the whole room", "it matters, quietly"],
}

# openers by mode: accumulation draws in, expenditure gives out
OPEN_ACC = ["Hm.", "Now.", "Tell me —", "Hold on —", "Wait, now.", "Mm."]
OPEN_EXP = ["Aye.", "Well.", "There it is.", "Mark me —", "Say what you like —",
            "Right, then."]
CLOSE_ACC = ["Go on.", "Say more of that.", "And then?", "I'm listening.",
             "How so?"]
CLOSE_EXP = ["Make of it what you will.", "That's the whole of it.",
             "So it goes.", "Take it or leave it.", "No more to say."]

HEDGE_POS = ["like as not", "I'd wager", "sure enough"]
HEDGE_NEG = ["mind you", "or worse", "if we're lucky"]


THREAT_WARN = {
    "si": ["not by this hearth", "you'll not bloody my floor",
           "settle down or settle up"],
    "se": ["one more and you're on the boards", "try that again and see",
           "hands down, now"],
    "ni": ["this ends one way if it goes on", "think where this road ends"],
    "ne": ["nobody needs where this is going", "there's a better way out of this"],
    "te": ["take it outside or pay for the damage", "that costs more than coin"],
    "ti": ["there's a rule in this house and you're on the wrong side of it",
           "that doesn't square, and you know it"],
    "fe": ["the whole room says no", "look around you — nobody wants this"],
    "fi": ["not against one of ours", "that was wrong and you feel it"],
}
THREAT_PEACE = {
    "si": ["sit, warm yourself, let it pass", "the fire's better company than a fight"],
    "se": ["easy, hands open, all of us", "stand down, friend"],
    "ni": ["let tonight end better than it started", "walk it back while you can"],
    "ne": ["there's another way through this", "a drink says we forget it"],
    "te": ["no work gets done over blood", "call it even and done"],
    "ti": ["no harm counted yet, keep it that way", "let it balance out at nothing"],
    "fe": ["peace in this room, all of us together", "we're better company than this"],
    "fi": ["no grudge worth carrying out of here", "let it go, for everyone's sake"],
}


def realize_threat(agent_id: str, lead: str, creative: str, kind: str,
                   aggressor_name: str = "", seq: int = 0) -> str:
    """Stern speech under threat: element-true clause pools, warn or
    peace mode. Deterministic; no cozy registers."""
    key = (agent_id, seq, kind, aggressor_name)
    pool = THREAT_WARN if kind == "warn" else THREAT_PEACE
    element = lead if _chance(2, 3, *key, "el") else creative
    clause = _pick(pool[element], *key, "cl")
    line = clause[:1].upper() + clause[1:] + "."
    if aggressor_name and kind == "warn" and _chance(1, 2, *key, "nm"):
        line = f"{aggressor_name} — {clause}."
    return _headclean(line)


# --------------------------------------------------- evidence transforms --

_FLIP = [(r"\bmy\b", "your"), (r"\bmine\b", "yours"), (r"\bme\b", "you"),
         (r"\bmyself\b", "yourself"), (r"\bI am\b", "you are"),
         (r"\bI'm\b", "you're"), (r"\bI was\b", "you were"),
         (r"\bI have\b", "you have"), (r"\bI\b", "you"),
         (r"\bwe\b", "you"), (r"\bour\b", "your"), (r"\bus\b", "you"),
         (r"\bam\b", "are")]


def flip_person(text: str) -> str:
    out = text
    for pat, rep in _FLIP:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    return out


def _headclean(s):
    import re as _r
    s = _r.sub(r"^[^A-Za-z\u00C0-\u024F]+", "", str(s))
    return (s[:1].upper() + s[1:]) if s else "Aye."


def clip_phrase(text: str, *key) -> str:
    """A short, quotable fragment of the human's own words."""
    t = re.sub(r"[\"\u2018\u2019\u201c\u201d']", "", text)
    t = re.sub(r"^(as to |there it is\.?\s*|mark me\s*[—-]?\s*|"
               r"say what you like\s*[—-]?\s*|right, then\.?\s*|"
               r"well\.?\s+|aye\.?\s+)+", "", t.strip(),
               flags=re.IGNORECASE).strip().rstrip(".!?")
    t = re.sub(r"^(hello|hey|hi|good \w+|evening|greetings)?[\s,]*"
               r"(old nan|merrick|lila|brin|garrick|wat|pell|tomas)"
               r"\b[\s,:]*", "", t, flags=re.IGNORECASE).strip()
    t = re.sub(r"^(tell|ask|say|give|show)\s+(me|us)?\s*", "", t,
               flags=re.IGNORECASE)
    parts = [p.strip() for p in re.split(r"[,;—-]", t) if p.strip()]
    multi = [p for p in parts if len(p.split()) >= 2]
    parts = multi or ([t] if len(t.split()) >= 2 else parts)
    frag = _pick(parts, *key, "frag") if parts else t
    words = frag.split()
    if len(words) > 7:
        frag = " ".join(words[-7:]) if _chance(1, 2, *key, "tail") \
            else " ".join(words[:7])
    frag = flip_person(frag)
    return frag[:1].lower() + frag[1:] if frag[:1].isupper() \
        and not frag.split()[0] in ("I",) else frag


# ------------------------------------------------------------- realizer ---


def realize_reply(agent_id: str, lead: str, creative: str, polarity: str,
                  evidence: str, marks: Sequence[str] = (),
                  demand: str = "mild", surface: Optional[Dict] = None,
                  seq: int = 0) -> str:
    """One in-character line responding to the traveler's OWN words.
    Content = grammatical transform of `evidence`; frame = pure signature."""
    key = (agent_id, seq, evidence, polarity)
    acc = polarity == "accumulation"
    frag = clip_phrase(evidence, *key)
    element = lead if _chance(2, 3, *key, "el") else creative
    clause = _pick(ELEMENT_CLAUSE[element], *key, "cl", element)

    # echo form: question (drawing in) vs turn (giving out)
    if acc:
        core = _pick([
            f"\u2018{frag},\u2019 is it?",
            f"{frag[:1].upper() + frag[1:]}?",
            f"So — \u2018{frag}.\u2019",
        ], *key, "core")
        tail = _pick(CLOSE_ACC, *key, "tail2") \
            if _chance(1, 2, *key, "t?") else ""
    else:
        core = _pick([
            f"\u2018{frag}\u2019 — {clause}.",
            f"{frag[:1].upper() + frag[1:]}. {clause[:1].upper() + clause[1:]}.",
            f"As to {frag}: {clause}.",
        ], *key, "core")
        clause = ""      # already spent
        tail = _pick(CLOSE_EXP, *key, "tail2") \
            if _chance(1, 3, *key, "t?") else ""

    opener = _pick(OPEN_ACC if acc else OPEN_EXP, *key, "op") \
        if demand != "severe" and _chance(2, 3, *key, "o?") else ""
    if acc and clause and _chance(1, 2, *key, "c?"):
        tail = clause[:1].upper() + clause[1:] + "."

    # optional non-load-bearing surface coloring
    if surface and isinstance(surface, dict):
        kappa = surface.get("kappa", 0)
        pole = surface.get("style_pole")
        if isinstance(kappa, (int, float)) and kappa >= 0.6 and pole:
            hedge = _pick(HEDGE_POS if pole == "positivist" else HEDGE_NEG,
                          *key, "hg")
            core = core.rstrip(".?") + f", {hedge}."

    parts = [p for p in (opener, core, tail) if p]
    line = " ".join(parts)

    # residual Shell signs fracture the syntax — visibly, never hidden
    if marks:
        cut = line.rfind(" ", 0, max(len(line) - 8, 1))
        if cut > 0:
            line = line[:cut] + " — " + line[cut + 1:]
        if "residual_fragmentation" in marks:
            line = line.rstrip(".") + "…"
    if demand == "severe":
        line = line.split(".")[0].strip().rstrip(",") + "."
    return _headclean(line)


def realize_ambient(agent_id: str, lead: str, creative: str, polarity: str,
                    zone_objects: Sequence[str] = (),
                    nearby: Sequence[str] = (),
                    recent_evidence: str = "", seq: int = 0,
                    surface: Optional[Dict] = None) -> str:
    """A room line generated from the agent's own state + the shared room.
    No canned sentences: composition of element clauses over Authority-
    public nouns, or a re-echo of what was last actually said to them."""
    key = (agent_id, seq, "amb", tuple(zone_objects), tuple(nearby))
    if recent_evidence and _chance(1, 2, *key, "re"):
        return realize_reply(agent_id, lead, creative, polarity,
                             recent_evidence, seq=seq, surface=surface)
    element = lead if _chance(2, 3, *key, "el") else creative
    clause = _pick(ELEMENT_CLAUSE[element], *key, "cl")
    nouns = [str(o) for o in zone_objects
             if not str(o).startswith(("spare", "key"))]
    noun = _pick(nouns, *key, "n").split("_")[0] if nouns else ""
    who = _pick(list(nearby), *key, "w") if nearby else ""
    forms = []
    if noun:
        forms += [f"This {noun} — {clause}.",
                  f"{clause[:1].upper() + clause[1:]}. Same as this {noun}."]
    if who:
        forms += [f"{who} knows it: {clause}.",
                  f"Ask {who} — {clause}."]
    forms += [f"{clause[:1].upper() + clause[1:]}.",
              f"{_pick(OPEN_EXP if polarity == 'expenditure' else OPEN_ACC, *key, 'o')} "
              f"{clause[:1].upper() + clause[1:]}."]
    return _headclean(_pick(forms, *key, "form"))
