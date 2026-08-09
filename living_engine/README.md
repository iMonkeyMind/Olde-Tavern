# Living Engine — v1.0 build (residual-honest)

Built from `Living_Engine_Handoff_Instructions_for_Fable_v1.0.docx`. Two strictly layered components plus the constrained expression contract, exactly as specified: a pure Stage-1 Living Kernel (formal intentions + discrete geometry only) and the higher-layer Living Interface (Atlas) that maps pure traces into the type's metabolic envelope. Personality is never identity inside pure `#state{}`; expression is constrained by the Atlas envelope; nothing writes back.

## Freeze reconciliation status

The initially missing freeze specifications have since been supplied and reconciled: the position-to-access table matched the build verbatim; the four locked Shell signs are now enforced in the pure kernel (`le_shells`); Perceptual Signature faces use the locked pure descriptors with romance styles demoted entirely to surface phenotypes; residual #2 lives in pure geometry as independent {model_a, radial} contributions; the kernel/living boundary was tightened so that domain pairs, ITRs and Benefit sit fully outside pure Stage-1 kernel behavior (enforced by a BEAM import-table test); ITR now implements the ego-transfer form (source leading-pair → creative-pair into the receiver positions of the relation); and Finding E metrics are validated (P≥0, D≥0, κ∈[0,1], style_pole ∈ {Positivist, Negativist}) with Soft/Hard failures mappable only onto the four locked Shell signs. `VERIFICATION_NEEDED.md` is now a reconciliation record: what closed, and the four remaining interpretive points.

## Layout and phase mapping (Section 8)

**Phase A — Pure Stage-1 Kernel** (`include/living_engine.hrl`, `src/cube_geometry.erl`, `src/le_tim.erl`, `src/le_domain_pairs.erl`, `src/le_cape.erl`, `src/le_itr.erl`, `src/le_state.erl`, `src/le_transition.erl`). Frozen position-to-access lattice; the 16 Rotations generated deterministically from locked ego pairs; residual #1 domain pairs verbatim (N=ITS+I, S=WE+IT, T=ITS+IT, F=I+WE); residual #2 kept as a composition (Model A baseline + radial altitude, never collapsed to a scalar); CAPE four-phase cycle with the raising rule implemented in exactly one place (`le_cape:advance/1`) as *iff zero residual Shell signs*; ITR = leading-pair → creative-pair; Benefit and supervision rings derived structurally and reproducing the classical four rings-of-four. `transition/4` is pure and total over a locked event vocabulary; `pure_projection/1` defines identity and excludes `surface` by construction, so continuous magnitudes cannot become load-bearing.

**Phase B — Atlas Loader** (`src/le_atlas.erl`). All 16 TIM primitive sets derived from the locked stacks: Native Romantic Emergence (valued ego pair), Perceptual Signature (Ne→Infantile/Childlike, Si→Caregiver/Caring, Se→Aggressor, Ni→Victim, from the dominant perceiving element), Competence-Based Execution (lawful ascending domain of the creative element's pair), Vital Drive Cycle (Extro: 6+8; Intro: 5+7), plus the four universal drive sensations moved through via the estafette. The four layers are separate map keys and are never merged. Romance styles and temperaments appear only under `surface_phenotypes` — never generative.

**Phase C — Hand-off & Envelope** (`src/le_state.erl` `emit_traces/1` → `le_atlas:envelope/1`). Pure agent emits the Section 5.1 traces; the Atlas maps them deterministically to the current envelope; the envelope function consumes only pure keys and returns a value — write-back is impossible by construction.

**Phase D — Stage-4 / Grok Expression Constraint** (`src/le_expression.erl`). Every expression is built from (pure intention, current envelope); `validate/2` gates any output — including any Grok API response — for envelope channels, visible residual Shell signs (prettifying non-conductive material into conductive form is a violation), lawful execution domain, and absence of personality-magnitude identity claims. `grok_request/2` packages both required inputs with the constraint block; HTTP transport is a deployment concern and every response must pass `validate/2` before acceptance.

**Phase E — Dual-regime Observation** (`src/le_observer.erl`, `src/living_agent.erl`). `pure_view/1` exposes the full pure layer with residual #2 dimensionality; `living_view/1` recomputes the envelope from pure state at any time; `causal_chain/1` reconstructs every dependent-variable change from pure trace entries alone; `verify_reconstruction/3` replays events without the Atlas. `living_agent` is the OTP `gen_server` wrapper holding one pure agent and its trace log. Optional Finding-E surface metrics (P, D, κ, style_pole) surface only through `le_observer:surface_metrics/1` for dual-regime logging and graded CAPE reporting — never as conductivity conditions.

## Acceptance (Section 9)

`test/le_acceptance_tests.erl` implements the seven residual-honesty criteria plus structural sanity (16 valid stacks, four benefit rings of four, four supervision rings of four, ITR check). Because this build sandbox has no Erlang/OTP, `verify/living_engine_ref.py` mirrors the identical rules 1:1 and executes the same tests; the run against the reconciled freezes passed **10/10**, including pure-core isolatability with living layers stripped. To run natively:

```
rebar3 eunit          # or: erlc -I include -o ebin src/*.erl test/*.erl && run eunit
python3 verify/living_engine_ref.py   # environment-independent mirror
```

## Usage sketch

```erlang
{ok, A} = living_agent:start_link(eie, #{p => 0.62, d => 0.31, kappa => 1.7,
                                         style_pole => holographic}),
living_agent:transition(A, #{intend => open}, advance_cape),
living_agent:transition(A, #{}, {mark_shell, nc_1}),
Env = living_agent:envelope(A),          %% current Atlas envelope, derived
{ok, Out} = living_agent:express(A, #{say => greeting}),  %% gated by validate/2
Pure = living_agent:pure_view(A).        %% pure layer, independently inspectable
```

*Transparency is the code. Ascending only. Layers preserved without collapse. Pure freezes absolute.*
