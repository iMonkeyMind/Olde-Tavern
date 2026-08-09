#!/usr/bin/env python3
"""Residual-honest adapters — Tavern vertical slice wiring (v0.1).

Wires four already-built, already-frozen components into one closed loop
WITHOUT modifying any of them:

    Funnel Coordinate Packet          (consumed, never produced here)
      -> Higher-Layer Router          (le_router_ref: gate + inject)
        -> Living Knots               (pure Stage-1 metabolism, frozen)
          -> [adapter] form_intentions
            -> Tavern Orchestrator    (routes verbatim, owns no state)
              -> GM World State       (resolve / start_round / npc_reaction)
                -> outcome events
                  -> [adapter] receive_outcome_events  (back to Knots)
                  -> Player sink                        (back to Traveler)

Freezes respected absolutely (never imported for mutation, only called
through public functions): cube_geometry access lattice, the CAPE raise
rule (raise iff zero residual Shell signs, one clause), the four locked
Shell signs, residual #1 domain pairs, residual #2 independent
contributions, position-to-access, pure_projection excluding surface.

Adapter-layer laws (mirroring the orchestrator's own contract):
  * REFUSE, never repair. Unknown agents, unlocked signs, unlocked
    authority events, envelope-violating expressions -> AdapterContractError.
  * Outcome events are never rewritten. By default they ride as intention
    METADATA on a `noop` pure transition — pure geometry never consumes
    them, but the causal trace records receipt (dual-regime observation).
  * A GM/Authority outcome event may carry an explicit
    `authority_pure_event`; only the Authority sub-vocabulary
    {noop, advance_cape, (mark_shell|clear_shell, <locked sign>)} is
    accepted. set_domain_content and enrich_surface are refused on this
    path: content lands only through the Funnel->Router path (Axiom 6),
    and surface only through the router's Fi+valid rule.
  * Intention formation stays inside Living-Engine data: formed
    deterministically from each Knot's own traces + Atlas envelope,
    expression gated by le.validate (prettifying is a violation).
  * No continuous magnitudes become load-bearing identity: pure
    projections are float-free by construction; the acceptance run
    re-checks after every delivery.
  * Ascending only. Layers preserved without collapse.
"""

from __future__ import annotations

import copy
import importlib.util
import os
import sys
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple


class AdapterContractError(RuntimeError):
    """Raised when the adapter is handed something outside its contract.
    The adapter refuses rather than repairs — repairing would be rewriting."""


# ---------------------------------------------------------------------------
# Engine module loading (read-only; the engine tree is never edited)
# ---------------------------------------------------------------------------

def _load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except SystemExit as e:
        # living_engine_ref runs its own acceptance suite at import time and
        # ends with SystemExit; nonzero means the FROZEN kernel itself fails,
        # in which case nothing above it may run.
        if e.code not in (0, None):
            raise AdapterContractError(
                f"frozen engine self-check failed for {name}") from e
    return mod


def load_engine_modules(engine_dir: Optional[str] = None):
    """Load (living_engine_ref, le_router_ref) from the frozen engine tree.

    `engine_dir` is the directory containing verify/living_engine_ref.py.
    Resolution order: argument, $LIVING_ENGINE_DIR, common relative spots.
    """
    candidates = []
    if engine_dir:
        candidates.append(engine_dir)
    if os.environ.get("LIVING_ENGINE_DIR"):
        candidates.append(os.environ["LIVING_ENGINE_DIR"])
    here = os.path.dirname(os.path.abspath(__file__))
    candidates += [
        os.path.join(here, "..", "living_engine", "living_engine"),
        os.path.join(here, "..", "..", "living_engine", "living_engine"),
    ]
    for c in candidates:
        ref = os.path.join(c, "verify", "living_engine_ref.py")
        if os.path.isfile(ref):
            le = _load("living_engine_ref", ref)
            rr = _load("le_router_ref",
                       os.path.join(c, "verify", "le_router_ref.py"))
            return le, rr
    raise AdapterContractError(
        "Living Engine tree not found; set LIVING_ENGINE_DIR to the "
        "directory containing verify/living_engine_ref.py")


# ---------------------------------------------------------------------------
# Authority sub-vocabulary (outcome-event -> pure event, opt-in only)
# ---------------------------------------------------------------------------

def normalize_authority_event(le, ev_field: Any):
    """Return the lawful pure event for an `authority_pure_event` field, or
    raise. Accepts 'noop', 'advance_cape', and (mark_shell|clear_shell, sign)
    as tuple OR list (JSON transport); anything else is refused, including
    set_domain_content / enrich_surface (those belong to the Router path)."""
    if ev_field in ("noop", "advance_cape"):
        return ev_field
    if (isinstance(ev_field, (list, tuple)) and len(ev_field) == 2
            and ev_field[0] in ("mark_shell", "clear_shell")):
        if ev_field[1] not in le.SHELL_SIGNS:
            raise AdapterContractError(
                f"not one of the four locked Shell signs: {ev_field[1]!r}")
        return (ev_field[0], ev_field[1])
    raise AdapterContractError(
        "authority_pure_event outside the Authority sub-vocabulary "
        f"{{noop, advance_cape, mark_shell, clear_shell}}: {ev_field!r}")


# ---------------------------------------------------------------------------
# LivingKnotsAdapter — satisfies the orchestrator's LivingEngine Protocol
# ---------------------------------------------------------------------------

class LivingKnotsAdapter:
    """One Router (which holds the Living Knots) behind the orchestrator's
    duck-typed LivingEngine boundary. Holds NO pure state of its own —
    every Knot lives inside the router registry; the adapter only calls
    public/locked surfaces."""

    def __init__(self, le, rr):
        self._le = le
        self._router = rr.Router()

    # -- registry / Funnel->Router path (delegation only) ------------------

    def register_knot(self, name: str, tim: str, surface=None) -> str:
        return self._router.register_agent(name, tim, surface)

    def inject_packet(self, packet: Mapping[str, Any], **opts):
        """Deliver one validated Coordinate Packet via the frozen router.
        The packet is consumed as-is (packaging is out of scope here)."""
        return self._router.inject(packet, **opts)

    # -- observation (read-only) ------------------------------------------

    @property
    def knot_names(self) -> Tuple[str, ...]:
        return tuple(sorted(self._router.agents))

    @property
    def injection_log(self) -> Tuple[dict, ...]:
        return tuple(self._router.log)

    def pure_view(self, name: str) -> dict:
        self._require_knot(name)
        return self._le.pure_projection(self._router.agents[name]["state"])

    def traces(self, name: str) -> Tuple[dict, ...]:
        self._require_knot(name)
        return tuple(self._router.agents[name]["traces"])

    def envelope(self, name: str) -> dict:
        self._require_knot(name)
        return self._le.living_view(self._router.agents[name]["state"])

    # -- orchestrator surface: LivingEngine Protocol -----------------------

    def receive_outcome_events(
            self, agent_id: str, events: Sequence[Mapping[str, Any]]) -> None:
        """Deliver GM outcome events to one Knot as pure traces / Authority
        input. Refusal is atomic: the whole batch is validated before any
        transition is applied, so a refusal never half-applies."""
        self._require_knot(agent_id)
        planned = []
        for ev in events:
            if not isinstance(ev, Mapping):
                raise AdapterContractError(
                    f"outcome event is not a mapping: {ev!r}")
            pe = ("noop" if "authority_pure_event" not in ev else
                  normalize_authority_event(self._le,
                                            ev["authority_pure_event"]))
            planned.append((ev, pe))
        for ev, pe in planned:
            intention = {"source": "gm_outcome", "via": "orchestrator",
                         # deep copy: the trace log must never become a
                         # mutation channel back into GM-owned objects.
                         "event": copy.deepcopy(dict(ev))}
            self._transition(agent_id, intention, pe)

    # -- intention formation (Living-Engine data only) ---------------------

    def form_intentions(self) -> List[Dict[str, Any]]:
        """Deterministic formation from each Knot's own traces + envelope.

        A Knot forms one intention iff it has metabolized at least one
        Funnel packet: intend = that packet's route verb (already riding
        as intention metadata on the injection transitions — nothing is
        invented here). Expression is rendered from the current Atlas
        envelope and gated by le.validate; a violation is REFUSED, never
        prettified. Silent Knots (no funnel trace yet) form nothing.
        """
        intentions: List[Dict[str, Any]] = []
        for name in self.knot_names:
            ag = self._router.agents[name]
            src = next((t["intention"] for t in reversed(ag["traces"])
                        if t["intention"].get("source") == "funnel_packet"),
                       None)
            if src is None:
                continue
            env = self._le.living_view(ag["state"])
            expression = self._le.render(
                {"reply_to_route": src["route"],
                 "polarity": src["polarity"]}, env)
            verdict = self._le.validate(expression, env)
            if verdict != "ok":
                raise AdapterContractError(
                    f"expression for {name!r} violates its envelope: "
                    f"{verdict!r} — refusing (prettifying is forbidden)")
            intentions.append({
                "agent": name,
                "intend": src["route"],           # locked route verb
                "polarity": src["polarity"],
                "in_reply_to": src["packet_hash"],
                "expression": expression,
            })
        return intentions

    # -- internals ---------------------------------------------------------

    def _require_knot(self, name: str) -> None:
        if name not in self._router.agents:
            raise AdapterContractError(
                f"unknown Living Knot {name!r}; the adapter does not "
                "auto-register or repair")

    def _transition(self, name: str, intention: dict, ev) -> dict:
        """One pure transition through the locked vocabulary, appended to
        the Knot's single ordered trace log (same log the router uses)."""
        ag = self._router.agents[name]
        ag["n"] += 1
        s1, tr = self._le.transition(ag["state"], intention, ev, ag["n"])
        ag["state"] = s1
        ag["traces"].append(tr)
        return self._le.pure_projection(s1)


# ---------------------------------------------------------------------------
# WorldLoop — the thin end-to-end harness (wiring only, no state, no policy)
# ---------------------------------------------------------------------------

class WorldLoop:
    """Holds two references and nothing else. One deliberate wiring
    decision, flagged interpretive for the source authors:

    The orchestrator's player route returns the raw GM events to its
    caller but fans them only to the Player sink (by its own locked
    design). The world loop — as caller — additionally hands the
    Knot-concerning subset of those SAME events (by reference, unchanged)
    to the Living Engine as Authority input, so a Traveler action's
    physical consequences reach the Knots it concerns. The orchestrator
    is not modified and its log already contains the events; nothing is
    duplicated into a third source of truth."""

    def __init__(self, adapter: LivingKnotsAdapter, orchestrator):
        self.adapter = adapter
        self.orchestrator = orchestrator

    def step_traveler_utterance(self, packet, **opts):
        """Funnel Coordinate Packet -> Router injection -> Knot metabolism."""
        return self.adapter.inject_packet(packet, **opts)

    def step_traveler_physical(self, intention):
        """Traveler formal intention -> GM resolve -> Player sink, then the
        Knot-concerning subset back to the Knots as Authority input."""
        events = self.orchestrator.route_player_intention(intention)
        self._feed_back_to_knots(events)
        return events

    def step_knots(self):
        """Living Knots form intentions -> orchestrator routes -> GM
        resolves -> outcome events fan back (orchestrator does the fan-out
        to Knots and Traveler itself on this route)."""
        intentions = self.adapter.form_intentions()
        if not intentions:
            return []
        return self.orchestrator.route_npc_intentions(intentions)

    def authority(self, agent_id: str, pure_event, note: str = ""):
        """Explicit Authority/world-process pure event to one Knot, shaped
        as an outcome event so it flows through the same locked surface."""
        self.adapter.receive_outcome_events(agent_id, [
            {"type": "authority", "agent": agent_id, "note": note,
             "authority_pure_event": pure_event}])

    def _feed_back_to_knots(self, events) -> None:
        from_orch = sys.modules.get("tavern_orchestrator")
        # read-only inspection with the orchestrator's OWN routing function
        # so the two layers can never disagree about who an event concerns
        agent_ids_in = from_orch.interfaces.agent_ids_in if from_orch else None
        if agent_ids_in is None:                       # pragma: no cover
            raise AdapterContractError("orchestrator package not importable")
        for name in self.adapter.knot_names:
            per = [ev for ev in events if name in agent_ids_in([ev])]
            if per:
                self.adapter.receive_outcome_events(name, per)
