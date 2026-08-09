# Tavern Orchestrator (v0.1)

Thin standalone coordinator for the tavern vertical slice, built to the
*Tavern Orchestrator Handoff for Fable v0.1*. Routes formal intentions in;
routes discrete outcome events out. Does not merge the engines.

## Layout

```
tavern_orchestrator/
  interfaces.py    §4 interface contract — Protocols for the GM's public
                   resolution API (resolve / start_round / npc_reaction),
                   the Living Engine's trace-input surface, and the Player sink
  orchestrator.py  the coordinator itself: 3 references + 1 append-only log
tests/
  fakes.py             seeded deterministic GM + Living Engine stand-ins,
                       each independently startable and self-testable
  test_acceptance.py   13 tests mapped one-to-one onto handoff §6
  run_tests.py         zero-dependency runner (also runs under real pytest)
demo.py            the closed loop end to end
```

## Run

```
python tests/run_tests.py    # acceptance suite
python demo.py               # closed-loop walkthrough
```

## Phase → code map (§5)

| Phase | Where |
|---|---|
| 1 Skeleton | `TavernOrchestrator` dataclass — holds references only |
| 2 Route Player | `route_player_intention()` |
| 3 Route Living Engine | `route_npc_intentions()` |
| 4 Round & reaction | `start_round()`, `npc_reaction()` |
| 5 Acceptance | `tests/test_acceptance.py` |

## Acceptance criteria → test map (§6)

| §6 criterion | Test(s) |
|---|---|
| Owns no pure / physical / ITS / lore-fact state | `test_orchestrator_holds_only_references_and_log`, `test_routing_does_not_grow_hidden_state`, `test_log_is_copies_not_live_state` |
| Living Engine pure-core tests still pass attached | `test_engines_pass_own_tests_with_orchestrator_attached` |
| GM tests still pass attached; engines isolatable | same + `test_engines_startable_without_orchestrator` |
| Same intentions + same GM seed ⇒ same outcome stream | `test_same_seed_same_outcome_stream`, `test_different_seed_diverges` |
| No intention generated or rewritten | `test_intentions_forwarded_verbatim`, `test_malformed_intention_refused_not_repaired`, `test_player_route_rejects_non_traveler` |
| No continuous narrative; events pass through unchanged, never collapsed | `test_events_delivered_are_gm_objects_unchanged`, `test_event_count_never_collapsed`, `test_npc_traces_reach_living_engine_and_traveler_events_reach_player` |

## Design decisions worth knowing

- **Refuse, don't repair.** A malformed intention raises
  `OrchestratorContractError` rather than being patched — patching would be
  rewriting (§3).
- **Log is copies.** Events are forwarded to the engines/player *by
  reference, unchanged*; the reconstructibility log stores deep copies so the
  log can never become a mutation channel or a third source of truth.
- **Fan-out by inspection only.** Routing reads `agent / actor / target(s)`
  keys off event dicts to decide who gets which trace; it never adds, removes,
  or edits keys. If the real GM's event shape names agents differently, the
  one place to extend is `interfaces.agent_ids_in` (still read-only).
- **Duck-typed engine boundary.** The real Living Engine and GM plug in by
  satisfying the Protocols in `interfaces.py` — no imports, no inheritance,
  no shared process state required. Both fakes prove the seam works.

## Wiring in the real engines

```python
from tavern_orchestrator import TavernOrchestrator

orch = TavernOrchestrator(
    living_engine=real_living_engine,   # must expose receive_outcome_events(agent_id, events)
    gm=real_gm_world_state,             # must expose resolve / start_round / npc_reaction
    player=your_player_sink,            # must expose receive_outcome_events(events)
)
```

If the real engines run as separate processes, wrap each connection in a
small adapter object exposing the same methods — the orchestrator neither
knows nor cares, which is the point.

*Routes only. Owns no pure or physical state. Engines remain separate.*
