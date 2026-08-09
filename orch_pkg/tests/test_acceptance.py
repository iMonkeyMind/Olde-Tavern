"""Acceptance tests for the Tavern Orchestrator, mapped onto handoff §6.

§6.1  Owns no pure state and no physical/ITS/lore-fact state.
§6.2  Living Engine pure-core tests still pass with orchestrator attached.
§6.3  GM tests still pass with orchestrator attached.
§6.4  Same intentions + same GM seed => same outcome stream.
§6.5  No intention is generated or rewritten by the orchestrator.
§6.6  No continuous narrative is produced (discrete event dicts only,
      passed through unchanged).
"""

from __future__ import annotations

import copy
import dataclasses
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from tavern_orchestrator import (
    OrchestratorContractError,
    TavernOrchestrator,
    TRAVELER_AGENT_ID,
)
from tests.fakes import FakeGMWorldState, FakeLivingEngine, ListPlayerSink


def make_stack(seed: int = 42):
    le = FakeLivingEngine()
    gm = FakeGMWorldState(seed=seed)
    player = ListPlayerSink()
    orch = TavernOrchestrator(living_engine=le, gm=gm, player=player)
    return orch, le, gm, player


# ---------------------------------------------------------------------------
# §6.1 — Orchestrator owns no pure or physical state
# ---------------------------------------------------------------------------

ALLOWED_FIELDS = {"living_engine", "gm", "player", "_log"}


def test_orchestrator_holds_only_references_and_log():
    orch, *_ = make_stack()
    fields = {f.name for f in dataclasses.fields(orch)}
    assert fields == ALLOWED_FIELDS
    assert vars(orch).keys() == ALLOWED_FIELDS


def test_routing_does_not_grow_hidden_state():
    orch, *_ = make_stack()
    orch.route_player_intention(
        {"agent": TRAVELER_AGENT_ID, "intend": "attack", "target": "bartender"}
    )
    orch.start_round(["traveler", "bartender"])
    assert vars(orch).keys() == ALLOWED_FIELDS  # nothing new appeared


def test_log_is_copies_not_live_state():
    """The log must be a record, not a second source of truth: mutating a
    logged event must not touch what the engines/player actually received,
    and vice versa."""
    orch, _, _, player = make_stack()
    orch.route_player_intention(
        {"agent": TRAVELER_AGENT_ID, "intend": "attack", "target": "bartender"}
    )
    logged = orch.routing_log[0].outcomes[0]
    delivered = player.received[0]
    assert logged == delivered and logged is not delivered
    delivered["type"] = "tampered"
    assert orch.routing_log[0].outcomes[0]["type"] != "tampered"


# ---------------------------------------------------------------------------
# §6.2 / §6.3 — Both engines still pass their own tests with orchestrator
# attached, and remain independently startable
# ---------------------------------------------------------------------------

def test_engines_pass_own_tests_with_orchestrator_attached():
    orch, le, gm, _ = make_stack()
    orch.route_npc_intentions(le.form_intentions())  # orchestrator in play
    assert le.self_test()  # pure-core probe still green
    assert gm.self_test()  # GM determinism probe still green


def test_engines_startable_without_orchestrator():
    assert FakeLivingEngine().self_test()
    assert FakeGMWorldState(seed=7).self_test()


# ---------------------------------------------------------------------------
# §6.4 — Reconstructibility: same intentions + same GM seed => same stream
# ---------------------------------------------------------------------------

def run_scripted_session(seed: int):
    orch, le, _, _ = make_stack(seed=seed)
    orch.route_player_intention(
        {"agent": TRAVELER_AGENT_ID, "intend": "attack", "target": "bartender"}
    )
    orch.route_npc_intentions(le.form_intentions())
    orch.start_round(["traveler", "bartender", "bard"])
    orch.npc_reaction("bard", stimulus="brawl")
    orch.route_player_intention({"agent": TRAVELER_AGENT_ID, "intend": "block"})
    return orch.outcome_stream(), orch.routing_log


def test_same_seed_same_outcome_stream():
    stream_a, log_a = run_scripted_session(seed=1234)
    stream_b, log_b = run_scripted_session(seed=1234)
    assert stream_a == stream_b
    assert log_a == log_b


def test_different_seed_diverges():
    stream_a, _ = run_scripted_session(seed=1)
    stream_b, _ = run_scripted_session(seed=2)
    assert stream_a != stream_b  # proves the stream reflects GM resolution


# ---------------------------------------------------------------------------
# §6.5 — No intention is generated or rewritten
# ---------------------------------------------------------------------------

def test_intentions_forwarded_verbatim():
    orch, _, gm, _ = make_stack()
    seen = []
    original_resolve = gm.resolve
    gm.resolve = lambda i: (seen.append(i), original_resolve(i))[1]
    intention = {"agent": TRAVELER_AGENT_ID, "intend": "attack", "target": "bard"}
    snapshot = copy.deepcopy(intention)
    orch.route_player_intention(intention)
    assert seen[0] is intention          # same object handed to the GM
    assert intention == snapshot          # and not mutated on the way


def test_malformed_intention_refused_not_repaired():
    orch, *_ = make_stack()
    with pytest.raises(OrchestratorContractError):
        orch.route_player_intention({"agent": TRAVELER_AGENT_ID})  # no 'intend'
    with pytest.raises(OrchestratorContractError):
        orch.route_npc_intentions([{"intend": "attack"}])  # no 'agent'
    assert orch.routing_log == ()  # nothing was invented to fill the gap


def test_player_route_rejects_non_traveler():
    orch, *_ = make_stack()
    with pytest.raises(OrchestratorContractError):
        orch.route_player_intention({"agent": "bartender", "intend": "attack"})


# ---------------------------------------------------------------------------
# §6.6 / §4.4 — Events pass through unchanged; no narrative, no collapsing
# ---------------------------------------------------------------------------

def test_events_delivered_are_gm_objects_unchanged():
    orch, _, gm, player = make_stack()
    produced = []
    original_resolve = gm.resolve
    gm.resolve = lambda i: (lambda evs: (produced.extend(evs), evs)[1])(original_resolve(i))
    returned = orch.route_player_intention(
        {"agent": TRAVELER_AGENT_ID, "intend": "attack", "target": "bartender"}
    )
    assert list(returned) == produced
    assert all(r is p for r, p in zip(returned, produced))  # same objects
    assert player.received == [e for e in produced
                               if "traveler" in (e.get("actor"), e.get("target"),
                                                 e.get("agent"))] or player.received == produced


def test_event_count_never_collapsed():
    """Every event the GM emits appears in the outcome stream — none merged,
    none summarised into narrative."""
    orch, le, gm, _ = make_stack(seed=99)
    emitted = []
    original_resolve = gm.resolve
    gm.resolve = lambda i: (lambda evs: (emitted.extend(evs), evs)[1])(original_resolve(i))
    orch.route_npc_intentions(le.form_intentions())
    assert list(orch.outcome_stream()) == emitted


def test_npc_traces_reach_living_engine_and_traveler_events_reach_player():
    orch, le, _, player = make_stack(seed=5)
    orch.route_npc_intentions(
        [{"agent": "bartender", "intend": "attack", "target": "traveler"}]
    )
    touched_agents = {agent for agent, _ in le.received}
    assert "bartender" in touched_agents          # actor got its trace
    assert all(a != TRAVELER_AGENT_ID for a in touched_agents)  # player not an NPC
    assert player.received                         # traveler saw the outcome
