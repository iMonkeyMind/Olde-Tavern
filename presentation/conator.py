"""The Conator — the funnel's exact mirror (reverse funnel).

Way in : saturated human words -> reader -> Coordinate Packet -> gate.
Way out: metabolism -> NATIVE route-verb intention (form_intentions:
         {agent, intend: <one of 16 locked routes>, polarity,
          in_reply_to, expression}) -> CONATOR -> formal GM intention.

Nothing here originates disposition: the route verb, polarity, and
expression arrive from the locked engine. The conator only TRANSLATES
the locked route semantics into the GM's physical vocabulary and BINDS
arguments from Authority-public facts (who is near, what lies toppled,
what the house serves). Like the funnel, it may under-claim (a route it
cannot ground becomes stillness), never over-claim.

Route semantics (locked perspectives in brackets):
  mobilize[we]        assert force        -> confront/withdraw (strength-gated)
  commune/identify[we] be-with            -> speak to the near
  institutionalize[we] invoke the rules   -> office act / rules-talk
  organize[it]        order the world     -> right what lies toppled
  coordinate/act[it]  joint/direct doing  -> move to the doing / task
  embody[it]          inhabit comfort     -> settle by the fire / drink
  apply/integrate/educate/understand[its] work knowledge -> speak
  theorize/contemplate[i] inward          -> stillness (forming nothing)
  express/share[i]    outward personal    -> speak
Polarity: accumulation draws in (ask/approach/hold);
          expenditure gives out (act/assert/tell).
"""

from __future__ import annotations

from typing import Dict, List, Optional

FLEE_STEP = {"private_booth": "common_room", "hearth": "common_room",
             "bar": "common_room", "common_room": "door_exterior",
             "door_exterior": "door_exterior"}
SIDEARMS = ("dagger",)

SPEAK_ROUTES = {"commune": "reply", "identify": "peace", "share": "reply",
                "express": "reply", "educate": "reply",
                "understand": "reply", "integrate": "peace",
                "apply": "reply"}
INWARD_ROUTES = ("theorize", "contemplate")


def translate(native: Dict, view: Dict, ctx: Dict) -> List[Dict]:
    """One native route-verb intention -> zero or more GM intentions.
    ctx: {threat: bool, aggressor, targets, band, klass, authority_id,
          offenses, standings, traveler_zone}"""
    aid = native["agent"]
    route = native["intend"]
    polarity = native.get("polarity", "expenditure")
    here = view[aid]["zone"]
    out: List[Dict] = []
    add = out.append

    # ---- institutional office overlays personal metabolism (ITS) --------
    if ctx.get("threat") and aid == ctx.get("authority_id"):
        fz = ctx.get("fight_zone", here)
        if here != fz:
            add({"agent": aid, "intend": "move", "to_zone": fz})
        agg = ctx.get("aggressor", "traveler")
        if ctx.get("standings", {}).get(agg) != "barred" \
                and ctx.get("offenses", {}).get(agg, 0) >= 2:
            add({"agent": aid, "intend": "authority_act", "act": "bar",
                 "target": agg})
        else:
            add({"agent": aid, "intend": "authority_act",
                 "act": "demand_order", "target": agg})
        return out

    # ---- mobilize: force, strength-gated by the kernel's own landing ----
    if route == "mobilize":
        if not ctx.get("threat"):
            return out                      # no force without an occasion
        klass = ctx.get("klass", {}).get(aid, "warn")
        band = ctx.get("band", {}).get(aid, "uncertain")
        hostile = band in ("hostile_attack", "hostile")
        friendly = band in ("friendly", "enthusiastic")
        agg = ctx.get("aggressor", "traveler")
        fz = ctx.get("fight_zone", here)
        if klass == "shaken":
            return out                      # frozen: forming nothing
        if klass == "withdraw":
            add({"agent": aid, "intend": "move",
                 "to_zone": FLEE_STEP.get(here, "common_room")})
            return out
        if klass == "confront" and hostile \
                and aid in ctx.get("targets", []):
            it = {"agent": aid, "intend": "attack", "target": agg}
            for w in SIDEARMS:
                if w in view[aid]["inventory"]:
                    it["weapon"] = w
                    break
            add(it)
            return out
        if klass == "confront" and hostile:
            if here != fz:
                add({"agent": aid, "intend": "move", "to_zone": fz})
            add({"agent": aid, "intend": "speak", "speak_kind": "warn"})
            return out
        if klass == "hold" and not friendly:
            return out                      # steady silence
        add({"agent": aid, "intend": "speak",
             "speak_kind": "peace" if friendly or klass == "appeal"
             else "warn"})
        return out

    # ---- peacetime routes ----------------------------------------------
    if route in INWARD_ROUTES:
        return out                          # stillness is an answer

    if route == "organize":
        for obj, cond in sorted(ctx.get("object_states", {}).items()):
            if cond == "toppled" and ctx.get("zone_of", {}).get(obj) == here:
                add({"agent": aid, "intend": "interact", "act": "right",
                     "object": obj})
                return out
        add({"agent": aid, "intend": "speak", "speak_kind": "reply"})
        return out

    if route == "embody":
        if polarity == "accumulation" and here != "hearth":
            add({"agent": aid, "intend": "move", "to_zone": "hearth"})
            return out
        add({"agent": aid, "intend": "speak", "speak_kind": "reply"})
        return out

    if route in ("coordinate", "act"):
        tz = ctx.get("traveler_zone")
        if polarity == "accumulation" and tz and tz != here:
            add({"agent": aid, "intend": "move", "to_zone": tz})
            return out
        add({"agent": aid, "intend": "speak", "speak_kind": "reply"})
        return out

    if route == "institutionalize":
        add({"agent": aid, "intend": "speak", "speak_kind": "warn"})
        return out

    kind = SPEAK_ROUTES.get(route)
    if kind:
        add({"agent": aid, "intend": "speak", "speak_kind": kind})
    return out
