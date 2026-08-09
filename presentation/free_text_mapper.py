"""Stage-4 free-text mapper — Charming Tavern (build docx §6), v2 TOTAL.

Anything imaginable is ISOLATED into a formal attempt and ADJUDICATED by
the GM. The mapping is total over utterances:

  * locked specific verbs      -> their GM intention (move/attack/take/
                                  open_door/force_door/speak/authority path)
  * ANY other physical attempt -> a GM `task` (d20 roll-under ability
                                  check, OD&D lineage) with the ability
                                  inferred from the verb; the GM alone
                                  decides success or failure
  * pure speech                -> GM `speak` (+ optional valid Coordinate
                                  Packet through the locked Router)

Emote markers (*I do a backflip*) are stripped. The mapper invents no new
pure operators and no new GM mechanics: `task` is already in the locked
intention vocabulary. It never resolves anything itself and never touches
pure or GM state — it only RETURNS a plan executed through locked surfaces.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from cast_and_initial_state import CAST, TRAVELER

ZONES = ("common_room", "bar", "hearth", "private_booth", "door_exterior")

ZONE_WORDS = {
    "bar": "bar", "counter": "bar", "barstool": "bar",
    "fire": "hearth", "hearth": "hearth", "fireplace": "hearth",
    "booth": "private_booth",
    "outside": "door_exterior", "out": "door_exterior",
    "exterior": "door_exterior", "night": "door_exterior",
    "room": "common_room", "inside": "common_room", "in": "common_room",
    "tables": "common_room", "table": "common_room",
    "dartboard": "common_room", "settle": "common_room",
}

DOOR_WORDS = {"door": "front_door", "front": "front_door",
              "curtain": "booth_curtain", "hatch": "bar_hatch",
              "arch": "hearth_arch"}

# ---- ability inference for generic attempts (GM adjudicates the rest) ----
ABILITY_VERBS = {
    "DEX": ["backflip", "flip", "jump", "leap", "vault", "tumble", "dodge",
            "dance", "juggle", "balance", "cartwheel", "somersault", "sneak",
            "creep", "throw", "toss", "catch", "climb", "duck", "spin",
            "twirl", "hop", "skip", "handstand", "dart", "weave"],
    "STR": ["shove", "lift", "hoist", "drag", "pull",
            "break", "smash", "overturn", "topple", "wrestle", "arm-wrestle",
            "bend", "carry", "heave", "kick", "slam", "crush", "flex"],
    "CON": ["chug", "down", "drain", "endure", "stomach", "outlast",
            "hold my breath", "drink it all"],
    "CHA": ["charm", "impress", "persuade", "flirt", "woo", "boast", "brag",
            "perform", "sing", "recite", "joke", "jest", "toast", "flatter",
            "intimidate", "stare down", "haggle", "bargain"],
    "INT": ["recall", "remember", "figure", "reckon", "appraise", "count",
            "calculate", "riddle", "study", "read", "examine", "inspect"],
    "WIS": ["notice", "listen", "spot", "watch", "sense", "eavesdrop",
            "overhear", "size up", "read the room", "scan"],
}
# force-y contexts flip "flip/kick" toward STR when an object follows
OBJECT_NOUNS = ["stool", "chair", "table", "bench", "mug", "keg", "barrel",
                "settle", "board", "peg", "log", "dart"]

# Keyword -> information element evidence for optional funnel packets.
ELEMENT_WORDS = {
    "friend": "fi", "trust": "fi", "like": "fi", "thank": "fi", "sorry": "fi",
    "cheer": "fe", "toast": "fe", "sing": "fe", "laugh": "fe", "mood": "fe",
    "plan": "ni", "later": "ni", "tomorrow": "ni", "story": "ni",
    "idea": "ne", "wonder": "ne", "curious": "ne", "news": "ne",
    "push": "se", "hold": "se", "grab": "se", "strong": "se",
    "warm": "si", "comfort": "si", "rest": "si", "food": "si", "ale": "si",
    "work": "te", "trade": "te", "coin": "te", "price": "te", "deal": "te",
    "why": "ti", "how": "ti", "rule": "ti", "law": "ti",
}
ELEMENT_PROBE = {
    "fi": "what coupling exists between these",
    "fe": "what shared affect moves the room",
    "ni": "what trajectory this implies",
    "ne": "what this could presently become",
    "se": "what can this presently impose or resist",
    "si": "what steady comfort this settles into",
    "te": "what work this presently organizes",
    "ti": "what structure makes this consistent",
}
ROUTE_FOR = {
    "fi": ("commune", "we"), "fe": ("commune", "we"),
    "se": ("mobilize", "we"), "si": ("embody", "it"),
    "te": ("organize", "it"), "ti": ("understand", "its"),
    "ni": ("contemplate", "i"), "ne": ("share", "i"),
}
CLUB_FOR = {"fi": "nf", "fe": "sf", "ni": "nf", "ne": "nf",
            "se": "st", "si": "sf", "te": "st", "ti": "nt"}


@dataclass
class Plan:
    """One resolved mapping. kind in:
    describe | help | about | quit | wait |
    gm (GM intentions) | task (generic adjudicated attempt) |
    tune (Brin reaction path) | social
    """
    kind: str
    text: str = ""
    attempt: str = ""
    ability: str = "DEX"
    intentions: List[Dict] = field(default_factory=list)
    packet: Optional[Dict] = None
    packet_opts: Dict = field(default_factory=dict)
    note: str = ""
    pre_speech: str = ""


def _npc_in(text: str) -> Optional[str]:
    low = text.lower()
    for aid, c in CAST.items():
        if re.search(rf"\b{re.escape(aid)}\b", low) \
                or re.search(rf"\b{re.escape(c['display'].lower())}\b", low):
            return aid
    return None


def _zone_in(text: str) -> Optional[str]:
    low = text.lower()
    for z in ZONES:
        if z in low:
            return z
    for w, z in ZONE_WORDS.items():
        if re.search(rf"\b{re.escape(w)}\b", low):
            return z
    return None


def _strip(text: str) -> str:
    """Normalize: emote markers, leading 'I', hedges."""
    t = text.strip()
    t = re.sub(r"^\*+|\*+$", "", t).strip()          # *I do a backflip*
    t = re.sub(r"^(i\s+(try|attempt|want|am\s+going|'?ll|will)\s+(to\s+)?)",
               "", t, flags=re.IGNORECASE)
    t = re.sub(r"^(i\s+)", "", t, flags=re.IGNORECASE)
    return t.strip()


def _infer_ability(attempt: str) -> Optional[str]:
    low = attempt.lower()
    has_object = any(re.search(rf"\b{n}s?\b", low) for n in OBJECT_NOUNS)
    hits = []
    for ability, verbs in ABILITY_VERBS.items():
        for vb in verbs:
            m = re.search(rf"\b{re.escape(vb)}\b", low)
            if m:
                hits.append((m.start(), ability, vb))
    if not hits:
        return None
    hits.sort()
    _, ability, vb = hits[0]
    # "flip the table" / "kick the stool" are force, not tumbling
    if vb in ("flip", "kick", "spin") and has_object:
        return "STR"
    return ability


def build_packet(text: str, elements: List[str],
                 confidence: str = "medium") -> Optional[Dict]:
    """A minimal VALID Coordinate Packet from utterance keywords. Existing
    pure vocabulary only; the locked gate stays the sole judge of it."""
    if not elements:
        return None
    lead = elements[0]
    route, persp = ROUTE_FOR[lead]
    prims = [{"element": e,
              "evidence": text[:120] or "traveler speaks in the tavern",
              "probe_match": ELEMENT_PROBE[e]} for e in elements[:2]]
    return {
        "input_summary": f"traveler: {text[:80]}",
        "active_primitives": prims,
        "origin": {"perspective": persp, "club": CLUB_FOR[lead]},
        "polarity": "expenditure",
        "route": route,
        "conductivity": {"status": "clean", "residual_signs": []},
        "packaged_form": f"{route} what the traveler brings to the room",
        "social_request_flag": True,
        "confidence": confidence,
    }


def _speech_plan(raw: str, content: str) -> Plan:
    low = content.lower()
    elements = []
    for w, e in ELEMENT_WORDS.items():
        if re.search(rf"\b{re.escape(w)}\b", low) and e not in elements:
            elements.append(e)
    plan = Plan("gm", text=raw, intentions=[
        {"agent": TRAVELER, "intend": "speak", "content": content[:200]}])
    confidence = "medium"
    if not elements and len(content.split()) < 4 and (
            _npc_in(low) or re.search(
                r"\b(hello|hey|hi|evening|morning|oi|ho there|"
                r"greetings)\b", low)):
        # a hail is a hail: a short greeting or a spoken name still
        # reaches its target as offered contact, never dead air
        elements, confidence = ["fe"], "low"
    if not elements and len(content.split()) >= 4:
        # No keyword matched, but a substantive line spoken to the room is
        # at minimum offered content: a shallow-but-honest ne/share reading
        # whose evidence span is the human's whole utterance, marked LOW
        # confidence — the funnel's honesty about its read, never about
        # the utterance, which arrives saturated.
        elements, confidence = ["ne"], "low"
    pkt = build_packet(content, elements, confidence)
    if pkt is not None:
        plan.packet = pkt
        named = _npc_in(low)
        if named:
            # a line that names someone is addressed to them; earshot is
            # still the session's Authority-public gate
            plan.packet_opts = {"targeting": "explicit",
                                "targets": [named], "demand": "mild"}
        else:
            plan.packet_opts = {"targeting": "content_driven",
                                "demand": "mild"}
    return plan


def read_speech(content: str) -> Optional[Dict]:
    """The SAME funnel, applied to any speaker's words — the reader does
    not care whose mouth the saturated words left. Used so NPC speech
    lands on nearby knots exactly as the traveler's does."""
    # read the WORDS, not the punctuation or the framing: strip quote
    # glyphs and stock openers so chained speech never snowballs quotes
    content = re.sub(r"[\u2018\u2019\u201c\u201d\"]", "", content)
    content = re.sub(r"^(well|aye|hm+|now|mark me|right, then|so|"
                     r"there it is|say what you like)[\s,.!\u2014-]+", "",
                     content, flags=re.IGNORECASE).strip()
    if len(content.split()) < 3:
        return None                     # too little left to metabolize
    low = content.lower()
    elements: List[str] = []
    for w, e in ELEMENT_WORDS.items():
        if re.search(rf"\b{re.escape(w)}\b", low) and e not in elements:
            elements.append(e)
    confidence = "medium"
    if not elements and len(content.split()) < 4 and (
            _npc_in(low) or re.search(
                r"\b(hello|hey|hi|evening|morning|oi|ho there|"
                r"greetings)\b", low)):
        # a hail is a hail: a short greeting or a spoken name still
        # reaches its target as offered contact, never dead air
        elements, confidence = ["fe"], "low"
    if not elements and len(content.split()) >= 4:
        elements, confidence = ["ne"], "low"
    if not elements:
        return None
    return build_packet(content, elements, confidence)


def _map_any(text: str) -> Plan:
    """TOTAL deterministic mapping: utterance -> Plan. Never raises; every
    physical attempt reaches the GM for adjudication."""
    raw = text.strip()
    low_raw = raw.lower().strip()

    # ---- meta / slash commands -------------------------------------------
    if low_raw in ("/quit", "/exit", "quit", "exit"):
        return Plan("quit")
    if low_raw in ("/help", "help"):
        return Plan("help")
    if low_raw in ("/about", "about"):
        return Plan("about")
    if low_raw in ("", "/wait", "wait", "..."):
        return Plan("wait")

    act = _strip(raw)
    low = act.lower()

    if low_raw in ("/map", "map", "where am i", "where is everyone"):
        return Plan("map")
    if low in ("look", "look around", "/look", "glance around",
               "take in the room"):
        return Plan("describe")

    # ---- explicit quoted speech / say ------------------------------------
    m = re.search(r'"([^"]+)"', raw)
    if m:
        return _speech_plan(raw, m.group(1).strip())
    m = re.match(r"(say|shout|whisper|call out|announce|mutter)\b"
                 r"\s*(to\s+\w+)?[,:]?\s*(.*)", low)
    if m and m.group(3):
        return _speech_plan(raw, act[m.start(3):].strip())
    if re.match(r"(tell|ask)\b", low):
        return _speech_plan(raw, act)      # the whole line IS the speech

    # ---- QA sweep verbs (problem-log fixes) --------------------------
    if re.search(r"(?<![\w-])(drink|quaff|sip|swig|gulp)\b", low) \
            and not re.search(r"\bout-?drink\b", low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "consume",
             "item": "ale" if ("ale" in low or "mug" in low
                              or low.strip().endswith("drink"))
             else low.split()[-1]}])
    if (re.search(r"\b(pay|settle)\b.*\b(tab|slate|up|damage)\b", low)
            or re.search(r"\bwipe\b.*\bslate\b", low)) \
            and not re.search(r"\b(sorry|apolog|amends|forgive|"
                              r"pardon)\b", low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "drop", "item": "coin"}])
    m = re.search(r"\bhelp\b\s+(\w[\w ]*?)\s*(up|to (his|her|their) "
                  r"feet)\b", low)
    if m and _npc_in(low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "assist",
             "target": _npc_in(low)}])
    if re.search(r"\b(mend|repair|fix)\b", low):
        obj = (re.search(r"\b(stool|table|chair|bench|keg|mug|bottle)"
                         r"\b", low) or [None]) and \
            (re.search(r"\b(stool|table|chair|bench|keg|mug|bottle)\b",
                       low).group(1) if re.search(
                r"\b(stool|table|chair|bench|keg|mug|bottle)\b", low)
             else "table")
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "interact", "act": "mend",
             "object": obj}])
    if re.search(r"\b(leave|exit)\b.*\b(tavern|house|room|place)\b", low) \
            or re.search(r"\bwalk to the (door|street)\b", low) \
            or low.strip() in ("i leave", "leave"):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "move",
             "to_zone": "door_exterior"}])
    if re.search(r"\b(enter|re-?enter|step in(to|side)?|go (back )?in"
                 r"(side)?)\b", low) and not re.search(r"\bbooth\b", low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "move",
             "to_zone": "common_room"}])
    m = re.search(r"\b(?:set|put|stand)\b.*\b(stool|table|chair|bench|"
                  r"keg)\b.*\b(upright|up|right)\b", low)
    if m:
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "interact", "act": "right",
             "object": m.group(1)}])
    low = re.sub(r"\b(steal|filch|swipe|pilfer|nick)\b", "take", low)

    # ---- the Gygax table verbs -------------------------------------------
    m = re.search(r"\b(give|hand|pass|offer|toss)\b.*?\b(the |my |an? )?"
                  r"(\w+)\b\s+to\s+(\w+)", low)
    if m and _npc_in(low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "give", "item": m.group(3),
             "target": _npc_in(low)}])
    m = re.search(r"\b(give|hand|pass|toss)\s+(\w[\w ]*?)\s+(the |my |an? )?"
                  r"(\w+)$", low)
    if m and _npc_in(low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "give", "item": m.group(4),
             "target": _npc_in(low)}])
    if re.search(r"\b(search|rummage|feel (under|behind|beneath)|"
                 r"look (under|behind|beneath)|pat down|scour)\b", low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "search"}])
    m = re.search(r"\b(examine|inspect|study|look at|look over|peer at)"
                  r"\b\s*(the |my |an? )?([\w ]+)$", low)
    if m:
        obj = m.group(3).strip().replace(" ", "_")
        tgt = _npc_in(low)
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "examine",
             "object": tgt or obj}])
    if re.search(r"\b(listen|eavesdrop|press (my |an? )?ear)\b", low):
        return Plan("listen", text=raw)
    if re.search(r"\b(rest|bind (my )?wounds|tend (my )?wounds|"
                 r"recuperate|warm myself)\b", low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "rest"}])
    m = re.search(r"\b(close|shut|pull shut)\b.*\b(door|curtain)\b", low)
    if m:
        d = "booth_curtain" if "curtain" in low or "booth" in low \
            else "front_door"
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "close_door", "door": d}])

    # ---- attack -----------------------------------------------------------
    seize = re.search(r"\b(grab|seize|grapple|wrestle|tackle|restrain|"
                      r"pick(?:\s+\w+)?\s+up|pin|choke|drag|kick|boot|"
                      r"knee|elbow|bite|slam|shove)\b", low)
    if seize and _npc_in(low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "attack", "target": _npc_in(low)}])
    if re.search(r"\b(attack|hit|punch|strike|stab|fight|swing at|slap|"
                 r"tackle|headbutt)\b", low):
        target = _npc_in(low)
        if target is None:
            # violence at the furniture is still an attempt: adjudicate
            return Plan("task", text=raw, attempt=act, ability="STR")
        weapon = "dagger" if ("dagger" in low or "stab" in low) else None
        it = {"agent": TRAVELER, "intend": "attack", "target": target}
        if weapon:
            it["weapon"] = weapon
        return Plan("gm", text=raw, intentions=[it])

    # ---- doors ------------------------------------------------------------
    m = re.search(r"\b(open|close|force|kick(?:\s+open|\s+down)?|barge)\b.*"
                  r"\b(door|curtain|hatch|arch)\b", low)
    if m:
        door = DOOR_WORDS.get(m.group(2), "front_door")
        intend = "force_door" if m.group(1).startswith(("force", "kick",
                                                        "barge")) \
            else "open_door"
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": intend, "door": door}])

    # ---- throw something at someone ---------------------------------------
    m = re.search(r"\b(throw|hurl|toss|chuck|fling|lob)\b\s+"
                  r"(?:the\s+|a\s+|my\s+)?([\w]+)\b.*?\bat\b", low)
    if m and _npc_in(low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "throw", "item": m.group(2),
             "target": _npc_in(low)}])

    # ---- drop / put down --------------------------------------------------
    m = re.search(r"\b(drop|put down|set down|lay down)\b\s+"
                  r"(?:the\s+|my\s+|a\s+)?([\w]+)", low)
    if m:
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "drop", "item": m.group(2)}])

    # ---- object interactions: the world remembers -------------------------
    m = re.search(r"\b(push over|knock over|tip over|topple|overturn|"
                  r"flip over|upend|kick over)\b\s+"
                  r"(?:the\s+|a\s+)?([\w]+)", low)
    if m:
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "interact", "act": "topple",
             "object": m.group(2)}])
    m = re.search(r"\b(right|set upright|stand up|set up|pick up and right)"
                  r"\b\s+(?:the\s+)?([\w]+)", low)
    if m and m.group(2) not in ("to", "and"):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "interact", "act": "right",
             "object": m.group(2)}])
    m = re.search(r"\b(break|smash|shatter|crush|splinter)\b\s+"
                  r"(?:the\s+|a\s+|my\s+)?([\w]+)", low)
    if m and not _npc_in(m.group(2)):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "interact", "act": "break",
             "object": m.group(2)}])

    # ---- steal / take from an NPC ----------------------------------------
    m = re.search(r"\b(steal|pickpocket|snatch|swipe|lift)\b\s+"
                  r"(?:the\s+)?(\w+)", low)
    if m and _npc_in(low):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "take", "item": m.group(2),
             "from": _npc_in(low)}])

    # ---- order an ale -----------------------------------------------------
    if re.search(r"\b(order|buy|get|another|fetch)\b.*\b(ale|drink|beer|mug)\b",
                 low) or low in ("ale", "an ale", "ale please"):
        plan = Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "take", "item": "ale",
             "from": "zone"}])
        plan.packet = build_packet(act, ["si", "te"])
        plan.packet_opts = {"targeting": "explicit", "targets": ["merrick"],
                            "demand": "mild"}
        return plan

    # ---- take from the room ----------------------------------------------
    m = re.search(r"\b(take|pick up|grab|pocket)\b\s+(?:the\s+|a\s+)?(\w+)",
                  low)
    if m and not _npc_in(m.group(2)):
        return Plan("gm", text=raw, intentions=[
            {"agent": TRAVELER, "intend": "take", "item": m.group(2),
             "from": "zone"}])

    # ---- movement ---------------------------------------------------------
    m_mv = re.match(r"(?:just\s+|then\s+)?(go(?:\s+(?:to|into|over|out|"
                    r"back|through))?|walk|move|enter|sit|stand|approach|"
                    r"leave|step|head|cross|wander|stroll|amble|return|"
                    r"come back)\b", low)
    if m_mv:
        zone = _zone_in(low)
        if zone is None and _npc_in(low):
            zone = CAST[_npc_in(low)]["zone"]
        if zone:
            return Plan("gm", text=raw, intentions=[
                {"agent": TRAVELER, "intend": "move", "to_zone": zone}])
        # movement with no destination is still an attempt: adjudicate
        return Plan("task", text=raw, attempt=act, ability="DEX")

    # ---- amends: apology / paying for damage -------------------------------
    if re.search(r"\b(sorry|apolog|amends|forgive|my fault|pay for the "
                 r"damage|make it right|beg your pardon)\b", low):
        return Plan("amends", text=raw)

    # ---- music ------------------------------------------------------------
    # directed social REQUEST: an ask made by speaking. The GM's dice
    # and the target's own kernel decide; words never move tokens alone.
    tgt = _npc_in(low)
    if tgt and re.search(r"\b(follow|come with|join|walk with|stand with|"
                         r"with me|companion|travel with|come along|"
                         r"by my side)\b", low):
        return Plan("request", text=raw, intentions=[{"target": tgt}])
    if tgt and re.search(r"\b(stay here|wait here|stay behind|"
                         r"remain here)\b", low):
        return Plan("dismiss", text=raw, intentions=[{"target": tgt}])
    if re.search(r"\b(stay here|wait here|stay behind|stop following|"
                 r"release you|you are released|go your own way)\b", low):
        return Plan("dismiss", text=raw, intentions=[{"target": None}])
    # spoken commerce: ordering at the bar IS speech that transacts
    if re.search(r"\b(a round|drinks|ales)\b.*\bfor\b", low) or \
            (re.search(r"\bround\b", low) and tgt == "merrick"):
        n = 1 + len(re.findall(
            r"\b(brin|lila|tomas|garrick|wat|pell|old nan|"
            r"friends|companions|us|everyone|all)\b", low))
        plan = Plan("gm", text=raw, intentions=(
            [{"agent": TRAVELER, "intend": "speak", "content": raw[:200]}]
            + [{"agent": TRAVELER, "intend": "take", "item": "ale",
                "from": "zone"} for _ in range(min(n, 3))]))
        plan.packet = build_packet(raw, ["si", "te"])
        plan.packet_opts = {"targeting": "explicit",
                            "targets": ["merrick"], "demand": "mild"}
        return plan
    if re.search(r"\b(tune|song|music|fiddle)\b", low) \
            and re.search(r"\b(play|perform|strike up|give us)\b", low) \
            and not re.search(r"\b(join|follow|come|stand|companion|"
                              r"with me|walk with)\b", low):
        return Plan("tune", text=raw)

    # ---- GENERIC PHYSICAL ATTEMPT: anything imaginable --------------------
    ability = _infer_ability(low)
    if ability is not None:
        return Plan("task", text=raw, attempt=act, ability=ability)

    # first token looks like an imperative verb -> still an attempt (the GM
    # adjudicates the unknown at default DEX; discrete either way)
    first = re.match(r"([a-z\-']+)", low)
    SPEECHY = {"hello", "hi", "hey", "greetings", "evening", "good", "well",
               "so", "what", "who", "where", "when", "why", "how", "yes",
               "no", "aye", "nay", "thanks", "thank", "cheers", "sorry",
               "please", "friend", "friends", "oi", "ho", "hail", "my",
               "the", "a", "an", "you", "your", "it", "that", "this"}
    if first and first.group(1) not in SPEECHY and \
            re.match(r"^[a-z\-']+\s+(a|an|the|my|over|up|down|onto|off|"
                     r"across|at|on|with|into)\b", low):
        return Plan("task", text=raw, attempt=act, ability="DEX")

    # ---- pure speech fallback --------------------------------------------
    return _speech_plan(raw, act)


META_KINDS = ("quit", "help", "about", "wait", "describe", "map")
PHYSICAL = ("attack", "move", "take", "drop", "throw", "interact",
            "open_door", "force_door", "give", "search", "rest",
            "close_door", "consume", "assist")
PERCEPTION = ("examine", "listen")


def map_utterance(text: str) -> Plan:
    """THE CHANNEL RULE: *between asterisks* is ACTION; bare text is
    SPEECH. Emotes run the total physical pipeline (the unmatched is
    still adjudicated); words outside the asterisks are spoken first.
    Bare text never triggers physics — saying "I punch Merrick" is a
    thing said, not a thing done. Meta commands work in either channel;
    spoken requests (amends, a tune) remain speech."""
    raw = text.strip()
    emotes = re.findall(r"\*([^*]+)\*", raw)
    if emotes:
        inner = " ".join(e.strip() for e in emotes)
        plan = _map_any(inner)
        if plan.kind in META_KINDS:
            pass                                    # /quit works emoted too
        elif plan.kind in ("request", "dismiss"):
            pass                        # a directed ask, however emoted
        elif not (plan.kind == "task"
                  or (plan.kind == "gm" and plan.intentions
                      and plan.intentions[0].get("intend") in PHYSICAL)):
            low_i = inner.lower()
            tgt = _npc_in(low_i)
            if tgt and re.search(r"\b(beckon|invite|offer|ask|gesture|"
                                 r"wave|motion|recruit|persuade)\b",
                                 low_i):
                plan = Plan("request", text=raw,
                            intentions=[{"target": tgt}])
            else:
                ab = "CHA" if re.search(
                    r"\b(beckon|invite|offer|charm|persuade|toast|"
                    r"gesture|appeal|impress)\b", low_i) else "DEX"
                plan = Plan("task", text=raw, attempt=inner, ability=ab)
        leftover = re.sub(r"\*[^*]*\*", " ", raw).strip()
        if len(leftover.split()) >= 2 and plan.kind not in META_KINDS:
            plan.pre_speech = leftover
        return plan
    plan = _map_any(raw)
    if plan.kind == "listen" or (plan.kind == "gm" and plan.intentions
                                 and plan.intentions[0].get("intend")
                                 in PERCEPTION):
        return plan            # perception is allowed plainly, as at table
    if plan.kind == "task" or (plan.kind == "gm" and plan.intentions
                               and plan.intentions[0].get("intend")
                               in PHYSICAL):
        return _speech_plan(raw, _strip(raw))       # bare text is speech
    return plan
