"""Test doubles standing in for the real engines.

Each fake is independently startable and testable with the orchestrator
absent (§1, §6). They exercise only the public APIs the real engines expose.
"""

from __future__ import annotations

import copy
import random
from typing import Any, Dict, List, Mapping, Sequence


class FakeGMWorldState:
    """Seeded, deterministic GM stand-in.

    Same seed + same sequence of resolve() calls => byte-identical event
    stream, which is what makes the §6 reconstructibility test meaningful.
    """

    def __init__(self, seed: int):
        self._rng = random.Random(seed)
        self._standing: Dict[str, int] = {}  # GM-side physical state, GM-owned

    def resolve(self, intention: Mapping[str, Any]) -> List[Dict[str, Any]]:
        agent = intention["agent"]
        intend = intention["intend"]
        roll = self._rng.randint(1, 20)
        events: List[Dict[str, Any]] = []
        if intend == "attack":
            target = intention.get("target", "unknown")
            if roll >= 11:
                events.append({"type": "hit", "actor": agent, "target": target, "roll": roll})
                self._standing[target] = self._standing.get(target, 10) - 3
                if self._standing[target] <= 0:
                    events.append({"type": "standing_change", "agent": target, "standing": "down"})
            else:
                events.append({"type": "miss", "actor": agent, "target": target, "roll": roll})
        elif intend == "block":
            events.append({"type": "block", "actor": agent, "roll": roll})
        else:
            events.append({"type": "resolved", "actor": agent, "intend": intend, "roll": roll})
        return events

    def start_round(self, participants: Sequence[str]) -> List[Dict[str, Any]]:
        order = list(participants)
        self._rng.shuffle(order)
        return [{"type": "round_start", "agents": order, "order": copy.copy(order)}]

    def npc_reaction(self, agent: str, stimulus: str) -> List[Dict[str, Any]]:
        roll = self._rng.randint(1, 20)
        return [{"type": "reaction", "agent": agent, "stimulus": stimulus, "roll": roll}]

    # Isolatability probe used by tests, not by the orchestrator.
    def self_test(self) -> bool:
        gm = FakeGMWorldState(seed=1)
        a = gm.resolve({"agent": "x", "intend": "attack", "target": "y"})
        gm2 = FakeGMWorldState(seed=1)
        b = gm2.resolve({"agent": "x", "intend": "attack", "target": "y"})
        return a == b


class FakeLivingEngine:
    """Living Engine stand-in: owns its own pure state, forms its own
    intentions, and accepts outcome events only via the public trace input."""

    def __init__(self):
        self._pure_state: Dict[str, Dict[str, Any]] = {}  # pure #state{} analog
        self.received: List[tuple] = []

    def form_intentions(self) -> List[Dict[str, Any]]:
        """Intention formation lives HERE, never in the orchestrator (§3)."""
        return [
            {"agent": "bartender", "intend": "attack", "target": "traveler"},
            {"agent": "bard", "intend": "block"},
        ]

    def receive_outcome_events(self, agent_id: str, events) -> None:
        self.received.append((agent_id, [copy.deepcopy(e) for e in events]))
        self._pure_state.setdefault(agent_id, {"traces": []})["traces"].extend(events)

    # Isolatability probe: pure core works with no orchestrator attached.
    def self_test(self) -> bool:
        le = FakeLivingEngine()
        le.receive_outcome_events("bard", [{"type": "block", "actor": "bard"}])
        return le._pure_state["bard"]["traces"][0]["type"] == "block"


class ListPlayerSink:
    """Traveler-observable outcomes accumulate here."""

    def __init__(self):
        self.received: List[Dict[str, Any]] = []

    def receive_outcome_events(self, events) -> None:
        self.received.extend(events)
