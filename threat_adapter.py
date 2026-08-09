"""Threat-aware Living Engine adapter — v2: KERNEL-DRIVEN formation.

The blow enters each concerned knot as a Coordinate Packet through the
LOCKED gate (Se evidence citing the discrete events — violence is
"force, impact, territorial claim", one of the eight locked faces).
Where it lands is judged by the locked engine itself: element, position,
and the access classification (base / creative / role / vulnerable /
suggestive / mobilizing / ignoring / demonstrative; valued; bandwidth).

The response CLASS is then read from the kernel, not from a role table:

  landing on a strong valued function (base/creative)  -> CONFRONT
  landing on the vulnerable function (PoLR)            -> WITHDRAW
  landing on suggestive/mobilizing (valued but weak)   -> APPEAL
  landing on role                                      -> WARN
  landing on ignoring/demonstrative (strong, unvalued) -> HOLD
  residual marks on the rendered reply                 -> SHAKEN

The GM's 2d6 reaction band remains the Authority's systemic morale and
only gates INTENSITY (hostile bands unlock confrontation; friendly bands
forbid it and upgrade to peace; uncertain caps at words). The ONLY
role-driven behavior left is the room authority's institutional acts —
demand order, bar a repeat offender — because the ITS is an institution,
not a psyche: the office acts through its holder. Everything personal is
the knot's own.

This module still cannot avoid being a translator (the pure kernel's
vocabulary is metabolic, not physical; teaching it "attack" would
rewrite Stage-1) — but a translator's honesty is what it READS, and this
one reads the locked engine's own judgments.
"""

from __future__ import annotations

import os
import sys
from typing import Dict, List, Optional

ROOT = os.path.dirname(os.path.abspath(__file__))
for p in (ROOT, os.path.join(ROOT, "tavern_slice")):
    if p not in sys.path:
        sys.path.insert(0, p)

from adapters import LivingKnotsAdapter                            # noqa: E402

ROOM_AUTHORITY = "merrick"            # ITS office, not personality
SIDEARMS = ("dagger",)                # drawn only if actually held (GM gates)

FLEE_STEP = {"private_booth": "common_room", "hearth": "common_room",
             "bar": "common_room", "common_room": "door_exterior",
             "door_exterior": "door_exterior"}

PROBE_SE = "what can this presently impose or resist"


def build_threat_packet(fact: str) -> Dict:
    """A valid Coordinate Packet whose evidence is the discrete public
    fact of the violence. The locked gate stays the sole judge of it."""
    return {
        "input_summary": f"violence in the room: {fact[:70]}",
        "active_primitives": [
            {"element": "se", "evidence": fact[:120],
             "probe_match": PROBE_SE}],
        "origin": {"perspective": "we", "club": "st"},
        "polarity": "expenditure",
        "route": "mobilize",
        "conductivity": {"status": "clean", "residual_signs": []},
        "packaged_form": "mobilize against the blow in the room",
        "social_request_flag": False,
        "confidence": "high",
    }


class ThreatAwareAdapter(LivingKnotsAdapter):
    """Threat packets through the locked gate; response classes read from
    the kernel's own landing judgments. Durable offense memory for the
    institutional office. All pure-engine surfaces inherited unchanged."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._stimulus: Dict[str, Dict] = {}   # agent -> threat facts
        self._offenses: Dict[str, int] = {}    # aggressor -> violent turns

    # ---- durable grudge memory (institutional) ---------------------------

    def count_offense(self, aggressor: str) -> int:
        self._offenses[aggressor] = self._offenses.get(aggressor, 0) + 1
        return self._offenses[aggressor]

    def forgive(self, aggressor: str) -> None:
        self._offenses.pop(aggressor, None)

    # ---- C: the blow enters the kernels through the locked gate ----------

    def apply_threat_packet(self, fact: str, concerned: List[str],
                            aggressor: str, fight_zone: str,
                            targets: List[str]) -> None:
        pkt = build_threat_packet(fact)
        verdict, _ = self.inject_packet(pkt, targeting="explicit",
                                        targets=list(concerned),
                                        demand="mild")
        per_target = {}
        if verdict == "ok" and self.injection_log:
            for t in self.injection_log[-1].get("per_target", []):
                per_target[t.get("target")] = t
        for aid in concerned:
            entry = per_target.get(aid, {})
            landing = (entry.get("landings") or [{}])[0]
            self._stimulus[aid] = {
                "aggressor": aggressor, "zone": fight_zone,
                "target": aid in targets,
                "access": dict(landing.get("access") or {}),
                "band": None,
            }

    def receive_reaction(self, agent_id: str, events: List[Dict]) -> None:
        for e in events:
            if isinstance(e, dict) and e.get("reaction_result") \
                    and e.get("agent") == agent_id:
                self._stimulus.setdefault(agent_id, {})["band"] = \
                    e.get("result")

    def clear_threat(self) -> None:
        self._stimulus.clear()

    # ---- the kernel's judgment -> a response class -----------------------

    def threat_class(self, aid: str) -> str:
        st = self._stimulus.get(aid, {})
        # the rendered reply carries the marks (locked render + envelope)
        env = self.envelope(aid)
        expr = self._le.render({"reply_to_route": "mobilize",
                                "polarity": "expenditure"}, env)
        if expr.get("residual_marks"):
            return "shaken"
        acc = st.get("access") or {}
        name = acc.get("name", "")
        if name == "vulnerable":
            return "withdraw"
        if name in ("suggestive", "mobilizing", "activating"):
            return "appeal"
        if name == "role":
            return "warn"
        if acc.get("valued") and name in ("base", "creative", "leading"):
            return "confront"
        if name in ("ignoring", "demonstrative"):
            return "hold"
        return "warn"

    # ---- E: formal intention formation ----------------------------------

    def form_threat_intentions(self, view: Dict,
                               standings: Optional[Dict] = None
                               ) -> List[Dict]:
        """Drain the Living Engine's NATIVE intention stream (route-verb
        intentions from real metabolism of the threat packet) through the
        conator. Nothing is formed here; only translated and bound."""
        from presentation import conator
        standings = standings or {}
        stimulated = {a for a, st in self._stimulus.items()
                      if st.get("band") is not None}
        klass = {a: self.threat_class(a) for a in stimulated}
        band = {a: self._stimulus[a].get("band") for a in stimulated}
        targets = [a for a in stimulated
                   if self._stimulus[a].get("target")]
        agg = next((self._stimulus[a].get("aggressor")
                    for a in stimulated), "traveler")
        fz = next((self._stimulus[a].get("zone")
                   for a in stimulated), None)
        ctx = {"threat": True, "aggressor": agg, "fight_zone": fz,
               "targets": targets, "band": band, "klass": klass,
               "authority_id": "merrick", "offenses": dict(self._offenses),
               "standings": standings}
        out: List[Dict] = []
        seen = set()
        for native in self.form_intentions():
            aid = native.get("agent")
            if aid not in stimulated or aid in seen:
                continue
            if view.get(aid, {}).get("condition") not in ("normal",
                                                          "wounded"):
                continue
            seen.add(aid)
            out.extend(conator.translate(native, view, ctx))
        # the office acts even if its holder's knot was silent this beat
        if "merrick" in stimulated and "merrick" not in seen                 and view.get("merrick", {}).get("condition") in ("normal",
                                                                 "wounded"):
            out.extend(conator.translate(
                {"agent": "merrick", "intend": "mobilize",
                 "polarity": "expenditure"}, view, ctx))
        return out

    # ---- companionship: the target's OWN answer to a spoken request ----

    def form_request_response(self, target: str, leader: str, band: str,
                              landing_access: Dict) -> Dict:
        """The GM's dice (reaction band) + the target's own kernel (where
        the request LANDED, per the locked gate) decide. Deterministic:
        friendly bands accept; an uncertain band accepts only if the
        request landed on a valued function; hostile declines."""
        valued = bool((landing_access or {}).get("valued"))
        accept = band in ("friendly", "enthusiastic") \
            or (band == "uncertain" and valued)
        if accept:
            return {"agent": target, "intend": "follow", "target": leader}
        return {"agent": target, "intend": "speak", "speak_kind": "peace"}

    # ---- amends: the road back (institutional) ---------------------------

    def form_amends_intention(self, authority_id: str, offender: str,
                              band: str, paid: bool, calm: bool,
                              barred: bool = True) -> Optional[Dict]:
        if not barred:
            return None
        accept = calm and (band in ("friendly", "enthusiastic")
                           or (band == "uncertain" and paid))
        if not accept:
            return None
        self.forgive(offender)
        return {"agent": authority_id, "intend": "authority_act",
                "act": "unbar", "target": offender}
