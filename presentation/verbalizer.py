"""Stage-4 verbalizer — deterministic templates (build docx §8).

Input : discrete outcome events / pure signatures / knot expressions +
        Authority public facts + a fixed style hint.
Output: 1–4 sentences of room text in the voice of the moment.

Contract: NEVER returns an intention; NEVER mutates pure or GM state.
Templates are preferred over an LLM for determinism and residual honesty.
Template choice is a pure function of the event content (stable hash), so
same seed -> same event stream -> byte-identical transcript.
"""

from __future__ import annotations

import re as _re

import hashlib
import json
from typing import Dict, List, Sequence

from cast_and_initial_state import DISPLAY

STYLE_HINT = "AOL chatroom, charming tavern, evening, low light"

ZONE_NAMES = {
    "common_room": "the common room", "bar": "the long bar",
    "hearth": "the hearth", "private_booth": "the corner booth",
    "door_exterior": "the doorway",
}


def _name(aid) -> str:
    return DISPLAY.get(aid, str(aid))


def _cap(aid) -> str:
    n = _name(aid)
    return "You" if n == "you" else (n[:1].upper() + n[1:])


def _vb(aid, second: str, third: str) -> str:
    """Verb form: base for 'You', -s form for everyone else."""
    return second if _name(aid) == "you" else third


def _is(aid) -> str:
    return "are" if _name(aid) == "you" else "is"


def _pick(options: Sequence[str], ev: Dict) -> str:
    """Deterministic template choice from event content only."""
    h = hashlib.sha256(json.dumps(ev, sort_keys=True,
                                  default=str).encode()).digest()
    return options[h[0] % len(options)]


def _nice(s) -> str:
    return str(s).replace("_", " ")


# ---------------------------------------------------------------- events ---

def verbalize_event(ev: Dict) -> str:
    """One discrete outcome event -> one short room line. Total: every event
    shape yields a line (possibly empty for internal carriage)."""

    if ev.get("type") == "authority":
        return ""            # Authority pure-event carriage; no room line

    if ev.get("action_blocked"):
        rule = ev.get("rule") or ev.get("fact_key") or ev.get("reason", "")
        a = ev.get("agent")
        return _pick([
            f"{_cap(a)} {_is(a)} stopped short — {_nice(rule)}.",
            f"A firm look from the house: not here. ({_nice(rule)})",
        ], ev)

    for k in ("move_blocked", "take_blocked", "door_blocked", "speak_blocked"):
        if ev.get(k):
            return (f"{_cap(ev.get('agent'))} can't — "
                    f"{_nice(ev.get('reason', 'not now'))}.")

    if ev.get("invalid"):
        return _pick([
            "The room waits politely; nothing comes of it.",
            "That doesn't quite land — the evening carries on.",
        ], ev)

    if ev.get("hit"):
        a = ev.get("attacker")
        line = (f"{_cap(a)} {_vb(a, 'strike', 'strikes')} {_name(ev.get('target'))}"
                f" with {_nice(ev.get('weapon', 'a fist'))} — "
                f"{ev.get('damage')} damage.")
        if ev.get("new_condition") not in (None, "normal"):
            line += f" {_cap(ev.get('target'))} is {_nice(ev['new_condition'])}."
        return line

    if ev.get("miss"):
        why = ev.get("reason")
        a = ev.get("attacker")
        if why == "out_of_reach":
            return (f"{_cap(a)} {_vb(a, 'lunge', 'lunges')} at "
                    f"{_name(ev.get('target'))}, but the distance saves them.")
        return (f"{_cap(a)} {_vb(a, 'swing', 'swings')} at "
                f"{_name(ev.get('target'))} and {_vb(a, 'miss', 'misses')} wide.")

    if ev.get("dead"):
        return f"{_cap(ev.get('agent'))} falls and does not rise. The room goes very quiet."
    if ev.get("incapacitated"):
        return f"{_cap(ev.get('agent'))} goes down hard."

    if ev.get("recovered"):
        a = ev.get("agent")
        return (f"{_cap(a)} {_vb(a, 'come', 'comes')} round on the boards, "
                f"breath ragged, back to the world at 1 HP "
                f"(d20 {ev.get('roll')} vs CON {ev.get('target')}).")
    if ev.get("recovery_failed"):
        a = ev.get("agent")
        return (f"{_cap(a)} {_vb(a, 'stir', 'stirs')}, but the dark holds "
                f"on a while yet (d20 {ev.get('roll')} vs CON "
                f"{ev.get('target')}).")

    if ev.get("consumed"):
        return (f"{_cap(ev.get('agent'))} {_vb(ev.get('agent'), 'drain', 'drains')} "
                f"the {_nice(ev.get('item'))}; the mug goes back empty.")
    if ev.get("assisting"):
        return (f"{_cap(ev.get('agent'))} {_vb(ev.get('agent'), 'get', 'gets')} "
                f"an arm under {_name(ev.get('target'))}.")
    if ev.get("action_blocked") and ev.get("reason") == "beyond_mending_here":
        return ("That is beyond mending with bare hands in a taproom; "
                "the wood remembers.")
    if ev.get("action_blocked") and ev.get("reason") == "they_are_up":
        return f"{_name(ev.get('target')).capitalize()} is already on their feet."

    if ev.get("given"):
        return (f"{_cap(ev.get('agent'))} {_vb(ev.get('agent'), 'hand', 'hands')} "
                f"the {_nice(ev.get('item'))} to {_name(ev.get('target'))}.")
    if ev.get("examined"):
        if ev.get("kind") == "person":
            return (f"{_name(ev.get('target')).capitalize()} — "
                    f"{_nice(ev.get('condition'))}, at "
                    f"{_nice(ev.get('zone'))}, carrying "
                    f"{ev.get('carrying', 0)} thing(s).")
        holder = ev.get("held_by")
        where = (f"in {_name(holder)}'s keeping" if holder
                 else f"at {_nice(ev.get('zone'))}")
        return (f"The {_nice(ev.get('object'))}: "
                f"{_nice(ev.get('condition'))}, {where}.")
    if ev.get("searched"):
        if ev.get("found"):
            return (f"Under board and shadow, {_cap(ev.get('agent'))} "
                    f"{_vb(ev.get('agent'), 'turn', 'turns')} up "
                    f"a {_nice(ev.get('found'))}!")
        return (f"{_cap(ev.get('agent'))} {_vb(ev.get('agent'), 'find', 'finds')} "
                f"nothing but dust and old wax.")
    if ev.get("door_closed"):
        return (f"{_cap(ev.get('agent'))} {_vb(ev.get('agent'), 'pull', 'pulls')} "
                f"the {_nice(ev.get('door')).replace('door ', '')} door to.")
    if ev.get("rested"):
        if ev.get("healed"):
            return (f"{_cap(ev.get('agent'))} {_vb(ev.get('agent'), 'rest', 'rests')} "
                    f"by the fire; warmth does its slow work "
                    f"({ev.get('hp')} HP).")
        return f"{_cap(ev.get('agent'))} {_vb(ev.get('agent'), 'are', 'is')} already hale."
    if ev.get("tab_chalked"):
        return (f"Merrick chalks a stroke on the slate "
                f"(tab: {ev.get('tab')}).")
    if ev.get("tab_settled"):
        return "The coin rings on the bar; Merrick wipes the slate clean."

    if ev.get("follow_started"):
        a = ev.get("agent")
        return (f"{_cap(a)} {_vb(a, 'fall', 'falls')} in beside "
                f"{_name(ev.get('leader'))}.")
    if ev.get("follow_ended"):
        a = ev.get("agent")
        if ev.get("reason") == "violence":
            return (f"{_cap(a)} {_vb(a, 'step', 'steps')} away from "
                    f"{_name(ev.get('leader'))} — not after that.")
        return f"{_cap(a)} {_vb(a, 'stay', 'stays')} behind."

    if ev.get("moved"):
        dest = ZONE_NAMES.get(ev.get("to_zone"), _nice(ev.get("to_zone")))
        if ev.get("with"):
            a = ev.get("agent")
            return (f"{_cap(a)} {_vb(a, 'keep', 'keeps')} step with "
                    f"{_name(ev['with'])}.")
        a = ev.get("agent")
        return _pick([
            f"{_cap(a)} {_vb(a, 'cross', 'crosses')} to {dest}.",
            f"{_cap(a)} {_vb(a, 'make', 'makes')} for {dest}, boards creaking underfoot.",
        ], ev)

    if ev.get("item_taken"):
        item = _nice(ev.get("item", "something"))
        a = ev.get("agent")
        if str(ev.get("item", "")).startswith("ale"):
            return _pick([
                f"{_cap(a)} {_vb(a, 'come', 'comes')} away with a mug of ale, foam over the rim.",
                "An ale slides across the bar into "
                + ("your" if _name(a) == "you" else _name(a) + "'s")
                + " hands.",
            ], ev)
        return f"{_cap(a)} {_vb(a, 'pick', 'picks')} up the {item}."

    if ev.get("speak_allowed"):
        content = str(ev.get("content", "")).strip()
        if content:
            return f'{_cap(ev.get("agent"))}: "{content}"'
        return f"{_cap(ev.get('agent'))} says a few low words."

    if ev.get("authority_exercised"):
        act = ev.get("act")
        by, tgt = ev.get("by"), ev.get("target")
        if act == "bar":
            return (f"{_cap(by)} points at {_name(tgt)}: \"Out. You're not "
                    f"served here, and you're not welcome.\" The word is "
                    f"law in this house.")
        if act == "unbar":
            return (f"{_cap(by)} looks {_name(tgt)} over a long moment, "
                    f"then nods once. The house relents.")
        tail = f" toward {_name(tgt)}" if tgt else ""
        return f"{_cap(by)} raises a hand — {_nice(act)}{tail}."

    if ev.get("item_dropped"):
        a = ev.get("agent")
        return (f"{_cap(a)} {_vb(a, 'set', 'sets')} the "
                f"{_nice(ev.get('item'))} down within reach.")

    if ev.get("drop_blocked") or ev.get("throw_blocked"):
        return (f"{_cap(ev.get('agent'))} {_vb(ev.get('agent'), 'reach', 'reaches')}"
                f" for the {_nice(ev.get('item'))} — but "
                f"{'you are' if _name(ev.get('agent')) == 'you' else 'they are'}"
                f" not holding it.")

    if ev.get("thrown_hit"):
        a = ev.get("attacker")
        return (f"{_cap(a)} {_vb(a, 'send', 'sends')} the "
                f"{_nice(ev.get('item'))} spinning across the room — it "
                f"catches {_name(ev.get('target'))} square on "
                f"({ev.get('damage')} damage; d20 {ev.get('roll')} vs "
                f"{ev.get('needed')}).")

    if ev.get("thrown_miss"):
        a = ev.get("attacker")
        return (f"{_cap(a)} {_vb(a, 'hurl', 'hurls')} the "
                f"{_nice(ev.get('item'))} at {_name(ev.get('target'))} — it "
                f"sails wide and clatters down (d20 {ev.get('roll')} vs "
                f"{ev.get('needed')}).")

    if ev.get("object_state_changed"):
        obj, new = _nice(ev.get("object")), ev.get("new")
        if new == "toppled":
            return f"The {obj} goes over with a bang; the room looks up."
        if new == "broken":
            return f"The {obj} breaks — pieces of it skitter under the tables."
        if new == "intact":
            return f"The {obj} is set upright again, good as it'll get."
        return f"The {obj} is now {_nice(new)}."

    if ev.get("interact_failed"):
        a = ev.get("agent")
        return (f"{_cap(a)} {_vb(a, 'strain', 'strains')} at the "
                f"{_nice(ev.get('object'))} — it doesn't budge "
                f"(d20 {ev.get('roll')} vs STR {ev.get('target')}).")

    if ev.get("interact_noop"):
        return (f"The {_nice(ev.get('object'))} is "
                f"{_nice(str(ev.get('reason','')).replace('already_',''))} "
                f"already; nothing more to do.")

    if ev.get("interact_blocked"):
        return (f"{_cap(ev.get('agent'))} can't reach the "
                f"{_nice(ev.get('object'))} from here.")

    if ev.get("initiative"):
        return "Chairs scrape back; for a heartbeat everyone measures everyone."

    if ev.get("reaction_result"):
        band = ev.get("result")
        a = ev.get("agent")
        table = {
            "hostile_attack": f"{_cap(a)} {_vb(a,'go','goes')} white-knuckled — this will be answered.",
            "hostile": f"{_cap(a)} squares up, jaw set.",
            "uncertain": f"{_cap(a)} freezes, reading the room.",
            "friendly": f"{_cap(a)} raises both palms, steady.",
            "enthusiastic": f"{_cap(a)} steps in calm and open-handed.",
        }
        return table.get(band, f"{_cap(a)} weighs the moment ({_nice(band)}).")

    if ev.get("door_opened"):
        return f"The {_nice(ev.get('door'))} swings open."

    if ev.get("alert_changed"):
        return {"calm": "The room breathes out again.",
                "tense": "Talk thins; the room has gone watchful.",
                "alert": "The whole room is on its feet-edge now.",
                "locked_down": "Bolts are thrown. Nobody is leaving just yet."
                }.get(ev.get("new"), "Something in the room's weather changes.")

    if ev.get("standing_changed"):
        return (f"The house now counts {_name(ev.get('agent'))} as "
                f"{_nice(ev.get('new'))}.")

    if ev.get("ownership_changed"):
        return ""            # bookkeeping; the take line already covered it

    if (ev.get("lore_fact_set") or ev.get("lore_fact_updated")
            or ev.get("lore_fact_cleared") or ev.get("lore_fact_appended")):
        return ""            # registry bookkeeping; not a room beat

    if ev.get("task_result") or ev.get("save_result"):
        a = ev.get("agent")
        outcome = ("manage it" if _name(a) == "you" else "manages it") \
            if ev.get("success") else \
            ("don't quite manage it" if _name(a) == "you"
             else "doesn't quite manage it")
        return f"{_cap(a)} {_vb(a, 'try', 'tries')}, and {outcome}."

    return _pick([
        "The evening carries on: low talk, the fire settling.",
        "Somewhere a mug is set down; the room keeps its warmth.",
    ], ev)


def verbalize_events(events: Sequence[Dict]) -> List[str]:
    out = []
    for ev in events:
        line = verbalize_event(dict(ev))
        if line:
            out.append(line)
    return out


def verbalize_task_attempt(attempt: str, ev: Dict) -> List[str]:
    import re as _re
    attempt = _re.sub(r"^(i\s+)", "", attempt.strip(),
                      flags=_re.IGNORECASE)
    """Narrate a GM-adjudicated generic attempt. The GM's discrete
    task_result decides; this only phrases it, with the roll shown so the
    adjudication stays residual-honest."""
    a = attempt.rstrip(".!")
    roll = f"(d20 {ev.get('roll')} vs {ev.get('ability')} {ev.get('target')})"
    if ev.get("success"):
        return [_pick([
            f"You {a} — the dice smile on the attempt. {roll}",
            f"You {a}; the attempt lands as well as trying can. {roll}",
            f"You {a} — well tried, and the roll agrees. {roll}",
        ], ev)]
    return [_pick([
        f"You attempt to {a}, and the floor wins; laughter, not unkind. {roll}",
        f"You try to {a} — it goes sideways; someone hides a smile. {roll}",
        f"You attempt to {a}; the tavern is briefly, kindly, unimpressed. {roll}",
    ], ev)]


# ------------------------------------------------------- knot expressions --

def verbalize_expression(agent_id: str, expression: Dict) -> str:
    """Render a Living Knot's Atlas-envelope expression (pure signature in,
    prose out). The expression is produced and validated by the locked
    engine; this only phrases it and never feeds anything back."""
    who = _cap(agent_id)
    register = _nice(expression.get("register", ""))
    polarity = expression.get("vital_polarity", "")
    marks = expression.get("residual_marks") or []
    beat = ("gathering" if polarity == "accumulation" else "giving out")
    if register:
        line = f"{who}, quietly {beat}, carries the moment toward {register}."
    else:
        line = f"{who} stirs, present in their own way."
    if marks:
        line += f" Something unresolved rides along ({_nice(marks[0])})."
    return line


# ------------------------------------------------------------- the room ----

def describe_room(snapshot: Dict, public_facts: Dict) -> List[str]:
    """Stage-4 look-around from Authority public facts only."""
    lines = ["The Charming Tavern, evening. Warm wood, low light, a fiddle "
             "on its wall peg; the hearth throws long shadows."]
    by_zone: Dict[str, List[str]] = {}
    for aid, s in snapshot.items():
        if aid == "traveler" or aid.startswith("__"):
            continue
        by_zone.setdefault(s["zone"], []).append(_cap(aid))
    for zone, names in sorted(by_zone.items()):
        lines.append(f"At {ZONE_NAMES.get(zone, zone)}: "
                     f"{', '.join(sorted(names))}.")
    you = snapshot.get("traveler")
    if you:
        lines.append(f"You stand at {ZONE_NAMES.get(you['zone'], you['zone'])}"
                     f" ({you['hp']}/{you['max_hp']} HP), carrying "
                     f"{', '.join(_re.sub(r'_[0-9]+$', '', str(i)).replace('_', ' ') for i in you['inventory']) or 'nothing'}.")
    states = snapshot.get("__object_states__") or {}
    toppled = sorted(o for o, c in states.items() if c == "toppled")
    broken = sorted(o for o, c in states.items() if c == "broken")
    if toppled:
        lines.append("Lying on its side: "
                     + ", ".join(_nice(o) for o in toppled) + ".")
    if broken:
        lines.append("Broken and past mending: "
                     + ", ".join(_nice(o) for o in broken) + ".")
    if public_facts.get("last_call_active"):
        lines.append("Merrick has called last call; no more ale tonight.")
    return lines
