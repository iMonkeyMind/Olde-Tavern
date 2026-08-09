"""Tavern Orchestrator — thin standalone coordinator (handoff v0.1).

Routes formal intentions in; routes discrete outcome events out.

What it holds:
    - a reference to one Living Engine instance
    - a reference to one GM World State Engine instance
    - a reference to one Player sink
    - an append-only routing log of (intention -> outcomes) pairs (§2.3)

What it deliberately does NOT hold (§1, §3):
    - no pure Living Engine state
    - no physical / ITS / lore-fact state
    - no world state, no Atlas, no CAPE
    - no generated or rewritten intentions, no narrative

Every outcome event is forwarded by reference, unchanged. The routing log
stores deep copies so that logging can never become a mutation channel.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, List, Sequence, Tuple

from .interfaces import (
    TRAVELER_AGENT_ID,
    GMWorldStateEngine,
    Intention,
    LivingEngine,
    OutcomeEvent,
    PlayerSink,
    agent_ids_in,
    is_intention,
)


class OrchestratorContractError(RuntimeError):
    """Raised when a caller hands the orchestrator something outside the
    interface contract (e.g. a malformed intention). The orchestrator refuses
    rather than repairs — repairing would be rewriting (§3)."""


@dataclass(frozen=True)
class RoutedCycle:
    """One reconstructibility log entry: the intention that went in and the
    outcome events that came out, both as immutable deep copies (§2.3, §6)."""

    seq: int
    channel: str  # "player" | "living_engine" | "round" | "npc_reaction"
    intention: Any  # deep copy; None for round/reaction entries
    outcomes: Tuple[Any, ...]  # deep copies of the GM's event dicts


@dataclass
class TavernOrchestrator:
    """The coordinator. Three references, one log, nothing else."""

    living_engine: LivingEngine
    gm: GMWorldStateEngine
    player: PlayerSink
    _log: List[RoutedCycle] = field(default_factory=list, repr=False)

    # ------------------------------------------------------------------
    # Phase 2 — Route Player
    # ------------------------------------------------------------------

    def route_player_intention(self, intention: Intention) -> Sequence[OutcomeEvent]:
        """Accept a Traveler intention -> GM.resolve -> outcomes to Player.

        Returns the GM's event list unchanged (same objects) so callers that
        invoke the orchestrator synchronously also see the raw outcomes.
        """
        self._check(intention, expected_agent=TRAVELER_AGENT_ID)
        events = self.gm.resolve(intention)
        self._record("player", intention, events)
        self.player.receive_outcome_events(events)
        return events

    # ------------------------------------------------------------------
    # Phase 3 — Route Living Engine
    # ------------------------------------------------------------------

    def route_npc_intentions(
        self, intentions: Sequence[Intention]
    ) -> Sequence[OutcomeEvent]:
        """Accept NPC intentions from the Living Engine -> GM.resolve each ->
        feed outcome events back as pure traces / Authority input (§2.2).

        Events are fanned out to every NPC agent they concern, and any event
        concerning the Traveler is also pushed to the Player sink. Events are
        delivered as-is; fan-out duplicates references, never content.
        """
        all_events: List[OutcomeEvent] = []
        for intention in intentions:
            self._check(intention)
            events = self.gm.resolve(intention)
            self._record("living_engine", intention, events)
            all_events.extend(events)
            self._deliver(events)
        return all_events

    # ------------------------------------------------------------------
    # Phase 4 — Round & reaction (optional thin services, §2.3)
    # ------------------------------------------------------------------

    def start_round(self, *args: Any, **kwargs: Any) -> Sequence[OutcomeEvent]:
        """Trigger GM.start_round when violence / simultaneous declarations
        require sequencing, then route whatever events it emits."""
        events = self.gm.start_round(*args, **kwargs)
        self._record("round", None, events)
        self._deliver(events)
        return events

    def npc_reaction(self, *args: Any, **kwargs: Any) -> Sequence[OutcomeEvent]:
        """Pass a reaction query through to GM.npc_reaction and route the
        results back to the Living Engine so the NPC can form its next
        intention (formation itself stays inside the Living Engine)."""
        events = self.gm.npc_reaction(*args, **kwargs)
        self._record("npc_reaction", None, events)
        self._deliver(events)
        return events

    # ------------------------------------------------------------------
    # Reconstructibility log (§2.3, §6)
    # ------------------------------------------------------------------

    @property
    def routing_log(self) -> Tuple[RoutedCycle, ...]:
        """Immutable view of every routed intention -> outcome pair, in order.
        Same intentions + same GM seed => identical log (acceptance §6)."""
        return tuple(self._log)

    def outcome_stream(self) -> Tuple[Any, ...]:
        """Flat, ordered stream of all outcome events ever routed (copies)."""
        return tuple(ev for cycle in self._log for ev in cycle.outcomes)

    # ------------------------------------------------------------------
    # Internals — routing only, no state, no rewriting
    # ------------------------------------------------------------------

    def _check(self, intention: Intention, expected_agent: str | None = None) -> None:
        if not is_intention(intention):
            raise OrchestratorContractError(
                "Not a formal intention (needs 'agent' and 'intend'): "
                f"{intention!r}. The orchestrator does not repair or generate "
                "intentions."
            )
        if expected_agent is not None and intention["agent"] != expected_agent:
            raise OrchestratorContractError(
                f"Player route only accepts agent_id={expected_agent!r}, "
                f"got {intention['agent']!r}."
            )

    def _deliver(self, events: Sequence[OutcomeEvent]) -> None:
        """Fan events out to the parties they concern, unchanged."""
        concerned = agent_ids_in(events)
        for agent_id in sorted(concerned - {TRAVELER_AGENT_ID}):
            per_agent = [ev for ev in events if agent_id in agent_ids_in([ev])]
            if per_agent:
                self.living_engine.receive_outcome_events(agent_id, per_agent)
        if TRAVELER_AGENT_ID in concerned:
            traveler_events = [
                ev for ev in events if TRAVELER_AGENT_ID in agent_ids_in([ev])
            ]
            self.player.receive_outcome_events(traveler_events)

    def _record(
        self, channel: str, intention: Any, events: Sequence[OutcomeEvent]
    ) -> None:
        self._log.append(
            RoutedCycle(
                seq=len(self._log),
                channel=channel,
                intention=copy.deepcopy(intention),
                outcomes=tuple(copy.deepcopy(ev) for ev in events),
            )
        )
