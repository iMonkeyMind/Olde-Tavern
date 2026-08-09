# Tavern Vertical Slice — Adapters & End-to-End Wiring (v0.1)

Thin residual-honest adapters plus one end-to-end acceptance path proving:

```
Funnel Coordinate Packet -> Higher-Layer Router injection
  -> Living Engine pure metabolism -> Orchestrator fan-out
    -> GM World State resolution -> outcome events back to
       Living Knots and Traveler
```

No engine file is modified. The acceptance run hashes every frozen file
(pure kernel sources, both verification mirrors, both orchestrator
modules) before and after and fails if a single byte moved, and re-runs
the kernel+router suite (10/10, 27/27) and orchestrator suite (13/13)
as its first two guards.

## Freezes respected (confirmed, enforced by guard tests)

- `cube_geometry` position-to-access lattice — read-only via `ACCESS` /
  `position_of`.
- CAPE raise rule — never reimplemented; the raise observed in the slice
  is the frozen `advance` clause firing (raise iff zero residual Shells).
- The four locked Shell signs — the adapter's Authority path checks
  against `le.SHELL_SIGNS` and refuses anything else *before* the kernel
  would.
- Residual #1 / #2, identical-element transmission, pure_projection
  excluding surface — all exercised only through the frozen router and
  kernel; the slice adds the `reconstruction_bit_identical_without_any_
  higher_layer` guard on top.
- Funnel packaging — out of scope; the slice consumes an already-valid
  Coordinate Packet fixture in the locked shape.

## Files

- `adapters.py`
  - `LivingKnotsAdapter` — one frozen `Router` (which holds the Living
    Knots) behind the orchestrator's duck-typed `LivingEngine` boundary.
    Owns no pure state of its own (`vars() == {_le, _router}`, tested).
    - `receive_outcome_events(agent_id, events)` — GM outcomes land as
      intention **metadata on a `noop` pure transition** by default: pure
      geometry consumes nothing, the causal trace records receipt. An
      outcome may opt into a pure effect via `authority_pure_event`,
      restricted to `{noop, advance_cape, mark_shell, clear_shell}` with
      locked signs only; `set_domain_content` / `enrich_surface` are
      refused on this path (content enters only via Funnel->Router,
      surface only via the router's Fi+valid rule). Refusal is atomic —
      a bad event in a batch means zero transitions applied.
    - `form_intentions()` — deterministic, from each Knot's own traces +
      Atlas envelope only: intend = the metabolized packet's locked route
      verb (already riding as injection metadata — nothing invented);
      expression rendered from the envelope and gated by `le.validate`,
      with violations refused, never prettified.
  - `WorldLoop` — two references, no state. Steps:
    `step_traveler_utterance` (packet -> router), `step_knots`
    (formation -> orchestrator -> GM -> fan-out), `step_traveler_physical`
    (traveler intention -> GM -> player), `authority` (explicit
    world-process pure event through the same locked surface).
- `acceptance_e2e.py` — the single acceptance path + 36 guards
  (freeze suites, Axiom 6, independent metabolism, shell-blocked raise,
  verbatim forwarding, unchanged outcome delivery, ascending-only
  monotonicity, Super-Id narrowing, bit-identical reconstruction,
  float-free projections, surface non-load-bearing with/without,
  seed determinism, refusals at every boundary, ownership invariants,
  log immutability, byte-identical frozen files).

## Run

```
export LIVING_ENGINE_DIR=/path/to/living_engine/living_engine
export ORCHESTRATOR_DIR=/path/to/tavern_orchestrator
python3 acceptance_e2e.py        # 36/36
```

(The kernel prints its own 10-test self-check at import — that is the
frozen mirror re-verifying itself, by design.)

## Interpretive decisions flagged for the source authors

1. **Traveler-action consequences to Knots.** The orchestrator's player
   route fans events only to the Player sink (its locked design) but
   returns the raw events to the caller. The `WorldLoop`, as caller,
   hands the Knot-concerning subset of those same events — unchanged, and
   selected with the orchestrator's own `agent_ids_in` so the layers
   cannot disagree — to the Living Engine as Authority input. The
   orchestrator is untouched and already logged the events. One-method
   change (`WorldLoop._feed_back_to_knots`) if a different reading is
   intended.
2. **Default outcome metabolism = noop metadata.** Mapping GM content
   ("hit", "miss") onto pure events would be the adapter *inventing*
   pure Stage-1 meaning from physical content. The residual-honest
   default is receipt-without-effect; any pure effect must be an
   explicit Authority designation (`authority_pure_event`). One-function
   change (`normalize_authority_event`) to widen or narrow.
3. **Formation = route-verb echo.** With no formation spec in scope, the
   Knot's formal intention is the minimal Living-Engine-derived one: the
   route verb it metabolized, plus its envelope-gated expression. Richer
   formation belongs to a future Living Engine layer, not to this
   adapter.

*Routes and delegates only. Refuses, never repairs. Ascending only.
Layers preserved without collapse. Pure Stage-1 freezes absolute.*
