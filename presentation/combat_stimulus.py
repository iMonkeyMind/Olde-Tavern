"""Combat-class stimulus predicate + concerned-agent policy (gap spec §4.1).

Pure functions, no I/O, shared by session, WorldLoop callers, and tests.
Stimulus is data, not prose.
"""

from __future__ import annotations

from typing import Callable, Dict, List

FIGHT_RULES = {"no_fighting_in_common_room", "no_drawn_weapons_common"}


def is_combat_class(event: Dict) -> bool:
    """True for any event that constitutes a threat stimulus."""
    if not isinstance(event, dict):
        return False
    if event.get("miss") or event.get("hit"):
        return True
    if event.get("thrown_hit") or event.get("thrown_miss"):
        return True
    if event.get("action_blocked") and event.get("rule") in FIGHT_RULES:
        return True
    if event.get("alert_changed") and event.get("new") in ("alert",
                                                           "locked_down"):
        return True
    if event.get("incapacitated") or event.get("dead"):
        return True
    return False


def aggressor_of(events: List[Dict]) -> str:
    for e in events:
        for k in ("attacker",):
            if isinstance(e, dict) and e.get(k):
                return e[k]
        if isinstance(e, dict) and e.get("action_blocked") \
                and e.get("rule") in FIGHT_RULES:
            return e.get("agent", "")
    return ""


def targets_of(events: List[Dict]) -> List[str]:
    out = []
    for e in events:
        t = isinstance(e, dict) and e.get("target")
        if t and t not in out:
            out.append(t)
    return out


def agents_concerned(events: List[Dict], view: Dict,
                     adjacent: Callable[[str, str], bool],
                     traveler: str = "traveler") -> List[str]:
    """Target(s) first, then same-zone witnesses, then open-passage
    (adjacent-zone) witnesses. Traveler and downed agents excluded —
    reaction rolls are for NPCs who can still react.

    view: gm.pure_view_physical(); adjacent: env.adjacent."""
    agg = aggressor_of(events)
    fight_zone = view.get(agg, view.get(traveler, {})).get("zone")
    hit = any(e.get("hit") or e.get("thrown_hit") for e in events
              if isinstance(e, dict))
    out: List[str] = []
    for t in targets_of(events):
        if t != traveler and t in view \
                and view[t]["condition"] in ("normal", "wounded"):
            out.append(t)
    for aid, snap in sorted(view.items()):
        if aid in out or aid in (traveler, agg):
            continue
        if snap["condition"] not in ("normal", "wounded"):
            continue
        same = snap["zone"] == fight_zone
        near = adjacent(snap["zone"], fight_zone) if fight_zone else False
        # same-zone witnesses always react; adjacent ones only to a HIT
        # (a landed blow carries; a whiffed swing does not cross rooms)
        if same or (near and hit):
            out.append(aid)
    return out
