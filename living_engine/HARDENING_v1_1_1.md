# Residual-Honesty Hardening v1.1.1 — change record

Scope: close the two highest residual-honesty defects before live player
traffic. (1) Packet gate totalization. (2) Freeze checks that survive
optimization. Nothing else was touched. Every change, every behavior
delta, and everything that could NOT be verified in this environment is
recorded here.

## 1. Packet gate totalization

Empirically demonstrated defects in the shipped gate (pre-fix probe):
`origin` as str/None/list → AttributeError; `conductivity` as str/None →
AttributeError; `residual_signs` as int/None → TypeError; `route` as
list/dict → TypeError (unhashable membership test); a float inside a
set/frozenset or used as a dict key passed the gate with verdict "ok"
(escape); 200k-deep nesting → RecursionError. The Erlang gate had the
structural twins: `{badmap,_}` on non-map origin/conductivity, list-
comprehension crashes on non-list residual_signs, `lists:flatmap` crash
on improper `active_primitives` (which `is_list/1` accepts), and float
map KEYS escaping `has_float` (it walked `maps:values/1` only).

### Files changed
- `verify/le_router_ref.py` — `validate/1` made total over packet
  structure; `_has_float` rewritten iteratively (explicit stack; covers
  dict keys, set/frozenset members; immune to nesting depth).
- `src/le_packet_gate.erl` — same rules 1:1: total `check_route` via
  new `origin_perspective/1`; `check_origin` / `check_conductivity`
  guarded by `is_map/1`; new `check_residual_signs/2` and
  `is_proper_list/1`; `check_primitives` requires a PROPER list;
  `has_float` walks `maps:to_list/1` (keys AND values) and handles
  improper list tails. Totalization contract documented in the module
  header.
- `test/le_router_tests.erl` — new `gate_total_over_malformed_shapes_test`
  (eunit) covering every class above for native Erlang runs.
- `verify/adversarial_gate_suite.py` — NEW. 43 checks: every mandated
  malformed shape rejects cleanly; valid packet passes bit-identically
  and is returned by identity (never rewritten); classic §4.1 reject
  reasons unchanged; freeze-check raises verified in-process AND under
  `python -O` sub-runs of both frozen suites and of itself; 4000-case
  deterministic fuzz storm with zero exceptions.

### New discrete reject reasons (only for shapes that previously CRASHED
or ESCAPED — no previously-rejecting case changed its reasons)
- `{origin_not_a_map, O}` (perspective reads as undefined/None for the
  route-origin cross-check in that case)
- `{conductivity_not_a_map, C}` (inner checks skipped)
- `{residual_signs_not_a_list, S}` (sign + coherence checks skipped; a
  string of characters is now this one reason, not per-character
  `shell_sign_not_locked` garbage)
- unhashable / wrong-type routes fold into the existing
  `{route_not_in_locked_sixteen, R}`
- improper `active_primitives` lists fold into the existing
  `active_primitives_missing_or_empty`

### Behavior deltas, stated plainly
- Valid packets: bit-identical. Proven against the pristine v1.1 build:
  identical gate verdict + identity return, identical reason lists for
  all ten classic reject cases, and an identical full broadcast
  injection entry (sha256-equal serialization).
- TIGHTENING (flagged): two float placements that previously ESCAPED the
  gate — floats inside set/frozenset values and floats used as dict/map
  KEYS outside `surface` — are now rejected as
  `continuous_magnitude_as_load_bearing_field`. These packets were
  invalid per the locked rule ("floats permitted ONLY under the optional
  `surface` key"); the gate simply could not see them. No continuous
  magnitude became load-bearing; the opposite: two smuggling channels
  are closed.

## 2. Freeze checks that survive optimization

`python -O` strips `assert` statements. Demonstrated pre-fix: under -O,
`apply_event(("mark_shell","prettified"), ...)` silently admitted an
unlocked sign into pure state. All assert-based freeze protections are
now explicit raises via `FreezeViolation` — a subclass of
`AssertionError` defined INSIDE the PURE-KERNEL markers (so the
stripped-kernel isolatability test still executes it, and existing
`except AssertionError` handlers, including acceptance test C, keep
their exact meaning).

assert → raise replacements:
- `verify/living_engine_ref.py` `apply_event/mark_shell` — locked
  four-Shell-sign guard → `raise FreezeViolation`.
- `verify/living_engine_ref.py` `apply_event/set_domain_content` —
  opaque-discrete-map guard → `raise FreezeViolation`.
- `verify/living_engine_ref.py` `failure_to_shell` — Finding-E
  soft|hard severity guard → `raise FreezeViolation`.
- `verify/le_router_ref.py` `events_for` — residual #1 domain-keys
  guard → `raise le.FreezeViolation`.
- `tavern_slice/acceptance_e2e.py` — the CAPE-raise loop guard
  (`assert guard <= 8`) → explicit `raise RuntimeError` (under -O the
  assert form degraded to a potential infinite loop).

CAPE raise-iff-zero-residual-Shell, identical-element transmission, and
pure_projection float-free-ness are enforced by code clauses plus
T()-collected acceptance checks, which -O does not strip; verified by
re-running both frozen suites AND the adversarial suite under
`python -O` (all green). The Erlang pure kernel was left byte-identical:
its `true = ...` match guards (`le_transition`, `le_state`) cannot be
stripped by any BEAM compilation mode, so no equivalent hardening was
needed there — and not touching frozen kernel sources is itself the
residual-honest choice.

## 3. Freezes respected — unconditionally

Untouched, byte-identical: `cube_geometry.erl`, `le_cape.erl`,
`le_shells.erl`, `le_state.erl`, `le_transition.erl`, `le_tim.erl`,
`le_domain_pairs.erl`, `living_engine.hrl`, and every Atlas /
expression / observer module. CAPE rule semantics, residual #1/#2,
position-to-access, identical-element transmission: unchanged; the
hardening only makes their existing guards unstrippable and their gate
total.

## 4. Acceptance re-run — what ran, what could not

- Engine mirror suite: **10/10 PASS** (normal AND `python -O`).
- Router mirror suite: **27/27 PASS** (normal AND `python -O`).
- Adversarial gate suite: **43/43 PASS** (normal AND `python -O`).
- Native Erlang eunit (incl. the new totalization test): **NOT RUN** —
  no Erlang/OTP in this environment (same limitation as the original
  v1.0/v1.1 builds; the Python mirror is the 1:1 stand-in by the
  project's own established pattern). Run `rebar3 eunit` on an OTP host
  before live traffic.
- Orchestrator suite (13/13) and end-to-end (36/36): **NOT RUN** — the
  `tavern_orchestrator` package (orchestrator.py, interfaces.py,
  tests/) was not included in the provided archives. Nothing was
  fabricated in its place: it is a hash-frozen component, and inventing
  a stand-in would be exactly the kind of repair this codebase refuses.
  The only slice-side change (`acceptance_e2e.py` guard raise) is a
  one-line, -O-safety fix; re-run both suites as soon as the
  orchestrator tree is supplied.

*Refuses, never repairs. Ascending only. Layers preserved without
collapse. Pure Stage-1 freezes absolute.*
