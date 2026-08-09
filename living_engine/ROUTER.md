# Higher-Layer Router — Funnel Packet → Living Knot Injection (v1.0 build)

Built from `Higher_Layer_Router_Funnel_to_Living_Knots_v1.0.docx` against the
Living Engine v1.1 build. Two thin higher-layer modules plus a 1:1 Python
verification mirror. No pure Stage-1 module was touched; all freezes remain
absolute.

## Modules

**`src/le_packet_gate.erl`** — the deterministic validation gate (Funnel
Spec §4). Pure and total: every §4.1 reject rule is a discrete check
(sixteen named routes with origin match, two polarities, locked
perspectives/clubs, eight elements with mandatory evidence spans, four
locked Shell signs sourced from `le_shells:signs/0`, discrete confidence,
trait-reduction guard, and a whole-packet float scan that permits continuous
values only under the optional non-load-bearing `surface` key). The gate
never rewrites a packet — it returns the same term or a reason list.

**`src/le_router.erl`** — the router proper, a `gen_server` that holds only
a registry of Living Knots (name → pid + observed TIM) and the §8 injection
log. Planning is a pure exported function of (packet, target TIM, options),
so it is testable without processes. The router talks to `living_agent`
exclusively through the locked pure event vocabulary; route, polarity and
origin travel only as intention metadata on the transition, which pure
geometry never consumes.

**`verify/le_router_ref.py`** — mirrors gate + router 1:1 against
`verify/living_engine_ref.py` so the acceptance tests execute without an
Erlang runtime (the same pattern the engine build uses). Run:

```
python3 verify/le_router_ref.py     # kernel 10/10 gate, then router 27/27
rebar3 eunit                        # native: includes test/le_router_tests.erl
```

## Pipeline (Spec §6 mapping, deterministic order per target)

1. `{set_domain_content, Merged}` — one per active primitive. The identical
   element (Axiom 6) is landed at the position it occupies in the target's
   locked Model A stack; the residual-#1 domain pair of that element keys
   the content entry `{Element, Position, Mode}`. Content merges with the
   target's current pure `domain_content` (read-only observation) so
   successive injections never clobber.
2. `{mark_shell, Sign}` — one per locked residual sign in
   `conductivity.residual_signs`, issued **before** any CAPE advance so the
   raise-iff-zero-residual-Shell rule in `le_cape:advance/1` sees them
   (§7: severe demand makes residual Shells more likely to block raising).
3. `advance_cape` — iff `social_request_flag = true` or demand = `severe`.
   Demand is discrete (`mild | severe`) and recorded in intention metadata.
4. `{enrich_surface, M}` — optional; only when Fi is among the active
   elements, a surface map was supplied, and it is Finding-E valid
   (`le_surface:valid/1`). Never load-bearing: `pure_projection` excludes
   it by construction, verified by the `surface_never_load_bearing` test.

## Targeting (Spec §4)

* **explicit** — Authority/GM designates any, a couple, or all (by name).
* **content-driven** — an agent matches when at least one active element
  sits in a valued position (1, 2, 5, 6) of its locked stack; when
  `social_request_flag = true` and any agent has a Super-Id (5/6) hit,
  selection narrows to those agents ("valued Super-Id preferred").
* **broadcast** — all registered agents; each metabolizes independently
  under its own access regime (verified: same packet lands at different
  positions across TIMs).

## Injection policies (Spec §5)

* **content_true** (default, always applied) — element lands at
  `position_of(TIM, Element)` with that position's access regime.
* **content_true_and_super_id** — lawful only when
  `social_request_flag = true`. Landings whose locked position is 5 or 6
  are annotated `super_id` (Benefit-spirit reception); all others fall
  back to `content_true` at the same locked position.

## Causal trace (Spec §8)

Every injection appends one log entry:
`#{seq, packet_hash (sha256), outcome, targeting, demand, targets,
per_target}` where each per-target record carries the landings used
(element, position, mode, access), the exact pure events issued, any
surface enrichment applied, and the resulting `pure_projection`. The
`reconstruction_without_atlas` test replays the issued events over a fresh
pure state and requires bit-identical projections — the Investor-Packaging
style inspectable causal trace. Rejected packets are logged by hash with
their reason list and produce zero events.

## Interpretive realizations (flag for the source authors)

1. **§5.2 Benefit-spirit landing.** "Deliver the transmitted elements into
   the receiver's Super-Id positions … for those elements" is realized as:
   element E always lands at its locked position in the receiver's stack;
   when that position is 5/6 the landing *is* the Super-Id reception,
   otherwise content-true fallback. Forcing an element into a position it
   does not occupy would rewrite the Model A stack (forbidden), so the
   Benefit preference operates through landing annotation plus target
   selection, never through stack rewriting. One-function change
   (`le_router:landing/3`) if a different reading is intended.
2. **§4 content-driven matching.** Every stack contains all eight
   elements, so bare containment is vacuous; "match against each TIM's
   stack" is realized as valued-position (1,2,5,6) hits, narrowing to
   Super-Id hits under a social request. One-function change
   (`le_router:select_targets/3`) if a different sensitivity set is
   intended.

## What never happens (Spec §9 — enforced and tested)

The router never rewrites a packet (gate returns the same term); never
invents continuous magnitudes (whole-packet float scan; only Finding-E
surface values pass through, and only via `enrich_surface`); never calls a
frozen pure module except read-only (`le_tim:position_of`,
`cube_geometry:access`, `le_shells:is_locked_sign`,
`le_domain_pairs:element_pair`, `le_surface:valid`); and the Funnel
packaging instance receives nothing from this layer.

*Transparency is the code. Ascending only. Layers preserved without
collapse. Pure Stage-1 freezes absolute.*
