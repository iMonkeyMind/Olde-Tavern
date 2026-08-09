"""Interface contracts for the two engines the orchestrator coordinates.

The orchestrator depends ONLY on these public surfaces (handoff §4.3).
It never reaches into engine internals, and neither engine imports the other.

These are structural Protocols: the real Living Engine and GM World State
Engine satisfy them without inheriting from anything in this package, which
keeps both engines independently startable, testable, and isolatable (§1).
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Protocol, Sequence, runtime_checkable

# ---------------------------------------------------------------------------
# Shapes (documentation only — payloads are passed through unchanged, §4.4)
# ---------------------------------------------------------------------------

#: A formal intention: a mapping with at least {"agent": <agent_id>, "intend": ...}.
Intention = Mapping[str, Any]

#: A discrete outcome event dict as produced by the GM (hit, miss, block,
#: standing change, ...). The orchestrator treats these as OPAQUE and forwards
#: them unchanged. It never rewrites content, invents narrative, or collapses
#: events (§4.4).
OutcomeEvent = Mapping[str, Any]

#: Agent id reserved for the player character.
TRAVELER_AGENT_ID = "traveler"


# ---------------------------------------------------------------------------
# GM World State Engine — public resolution API only (§4.3)
# ---------------------------------------------------------------------------

@runtime_checkable
class GMWorldStateEngine(Protocol):
    """The only three GM entry points the orchestrator may call."""

    def resolve(self, intention: Intention) -> Sequence[OutcomeEvent]:
        """Resolve one formal intention into a list of discrete outcome events.

        The GM alone decides physical success/failure (§3)."""
        ...

    def start_round(self, *args: Any, **kwargs: Any) -> Sequence[OutcomeEvent]:
        """Begin a turn/round when violence or simultaneous declarations
        require sequencing (§2.3). Signature is passed through verbatim."""
        ...

    def npc_reaction(self, *args: Any, **kwargs: Any) -> Sequence[OutcomeEvent]:
        """Ask the GM for an NPC's reaction result (§2.3). Passed through
        verbatim; results are routed back to the Living Engine."""
        ...


# ---------------------------------------------------------------------------
# Living Engine — public trace/authority input surface only
# ---------------------------------------------------------------------------

@runtime_checkable
class LivingEngine(Protocol):
    """The only Living Engine surface the orchestrator may touch.

    The orchestrator never writes into pure #state{} directly (§3); it only
    delivers outcome events as pure traces / Authority input via this public
    API. Intention *formation* stays entirely inside the Living Engine.
    """

    def receive_outcome_events(
        self, agent_id: str, events: Sequence[OutcomeEvent]
    ) -> None:
        """Deliver the discrete outcome events that concern one NPC agent,
        as pure traces / Authority input (§2.2, §4.1)."""
        ...


# ---------------------------------------------------------------------------
# Player sink — how outcomes reach the Traveler (§4.2)
# ---------------------------------------------------------------------------

@runtime_checkable
class PlayerSink(Protocol):
    """Wherever Traveler-observable outcomes go (UI, CLI, network, test list)."""

    def receive_outcome_events(self, events: Sequence[OutcomeEvent]) -> None:
        ...


def is_intention(obj: Any) -> bool:
    """Minimal structural check for a formal intention (never rewrites it)."""
    return isinstance(obj, Mapping) and "agent" in obj and "intend" in obj


def agent_ids_in(events: Iterable[OutcomeEvent]) -> set:
    """Collect every agent id an event declares itself to concern.

    Read-only inspection used purely for routing fan-out. Recognised keys:
    'agent', 'agents', 'actor', 'target', 'targets'. Events are not modified.
    """
    ids: set = set()
    for ev in events:
        for key in ("agent", "actor", "target"):
            v = ev.get(key)
            if isinstance(v, str):
                ids.add(v)
        for key in ("agents", "targets"):
            v = ev.get(key)
            if isinstance(v, (list, tuple, set)):
                ids.update(x for x in v if isinstance(x, str))
    return ids
