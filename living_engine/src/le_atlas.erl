%% le_atlas — Higher-Layer Living Interface (Pure Phenomenological Primitives
%% Atlas, all 16 TIMs). HIGHER LAYER ONLY: reads pure traces, never writes back.
%% Deterministic for a given pure trace + TIM. The four layers are kept
%% distinct and are never collapsed. Romance styles / temperaments appear only
%% as surface phenotypes of the currently dominant drive sensation.
-module(le_atlas).
-export([envelope/1, drive_sensation/2, layers/1, face_of/1,
         vital_supports/1, allowed_channels/1]).

%% ---- Perceptual Signature: pure face of the dominant perceiving element
%% ONLY (locked): Ne = openness/unresolved potential; Si = comfort/embodied
%% stabilization; Se = force/impact/territorial claim; Ni = trajectory/
%% anticipation. Romance styles are NOT here — they are surface phenotypes.
face_of(ne) -> openness_unresolved_potential;
face_of(si) -> comfort_embodied_stabilization;
face_of(se) -> force_impact_territorial_claim;
face_of(ni) -> trajectory_anticipation.

%% Romance styles: surface phenotype vocabulary of the currently dominant
%% drive sensation only; never generative.
romance_style(ne) -> childlike;
romance_style(si) -> caring;
romance_style(se) -> aggressor;
romance_style(ni) -> victim.

%% ---- Vital Drive Cycle (Direction-1 polarity via positions 5-8) ----
%% Extro: Activating 6 + Demonstrative 8.  Intro: Suggestive 5 + Ignoring 7.
vital_supports(TIM) ->
    case le_tim:attitude(le_tim:leading(TIM)) of
        extro -> #{polarity => extro, supports => [{6, activating}, {8, demonstrative}]};
        intro -> #{polarity => intro, supports => [{5, suggestive}, {7, ignoring}]}
    end.

%% ---- Four universal drive sensations ----
sensation_cycle() -> [p_leading_extro, j_leading_extro, p_leading_intro, j_leading_intro].

primary_supports(p_leading_extro) -> [6, 8];
primary_supports(j_leading_extro) -> [6, 8];
primary_supports(p_leading_intro) -> [5, 7];
primary_supports(j_leading_intro) -> [5, 7].

native_sensation(TIM) ->
    L = le_tim:leading(TIM),
    case {le_tim:rationality(L), le_tim:attitude(L)} of
        {irrational, extro} -> p_leading_extro;
        {rational,   extro} -> j_leading_extro;
        {irrational, intro} -> p_leading_intro;
        {rational,   intro} -> j_leading_intro
    end.

%% Estafette: the conscious frame moves through the four sensations as the
%% CAPE phase advances, starting from the type's native sensation.
%% (Interpretive realization — see VERIFICATION_NEEDED.md; higher layer only.)
drive_sensation(TIM, CapePhase) ->
    Cycle = sensation_cycle(),
    Native = native_sensation(TIM),
    NIdx = length(lists:takewhile(fun(X) -> X =/= Native end, Cycle)),
    Idx = (NIdx + le_cape:phase_index(CapePhase)) rem 4,
    lists:nth(Idx + 1, Cycle).

%% ---- The four pure layers for a TIM (kept distinct; never collapsed) ----
layers(TIM) ->
    {L, C} = le_tim:ego(TIM),
    DomP = le_tim:dominant_perceiving(TIM),
    #{native_romantic_emergence =>
          #{ego_pair => [L, C], valued => true,
            field => generative_attraction},
      perceptual_signature =>
          #{element => DomP, face => face_of(DomP)},
      competence_based_execution =>
          #{domain_pair => le_domain_pairs:element_pair(C),
            lawful => true, direction => ascending_only},
      vital_drive_cycle => vital_supports(TIM)}.

%% Channels expression may lawfully use: ego pair + current vital supports.
allowed_channels(TIM) ->
    {L, C} = le_tim:ego(TIM),
    #{supports := Sup} = vital_supports(TIM),
    lists:usort([L, C | [le_tim:element_at(TIM, P) || {P, _} <- Sup]]).

%% ---- Section 5.2: deterministic pure-traces -> envelope mapping ----
%% Depends ONLY on pure keys (rotation, cape_phase, shell_signs, altitude,
%% domain_content). Surface enrichment is never consulted. Recomputable at
%% any time from pure state; nothing writes back.
envelope(Traces) when is_map(Traces) ->
    TIM   = maps:get(rotation, Traces),
    Phase = maps:get(cape_phase, Traces),
    Sh    = maps:get(shell_signs, Traces),
    Alt   = maps:get(altitude, Traces),
    Dom   = maps:get(domain_content, Traces),
    Sens  = drive_sensation(TIM, Phase),
    Layers = layers(TIM),
    #{tim => TIM,
      cape_phase => Phase,
      altitude => Alt,
      drive_sensation => #{dominant => Sens,
                           primary_supports => primary_supports(Sens)},
      layers => Layers,
      surface_phenotypes =>       %% of the dominant drive sensation only;
          #{romance_style => romance_style(le_tim:dominant_perceiving(TIM)),
            temperament => le_tim:temperament(TIM),
            of_drive_sensation => Sens,
            generative => never},
      itr_route => le_itr:route(TIM),
      domain_content => Dom,
      allowed_channels => allowed_channels(TIM),
      shell_constraints =>
          #{residual_signs => Sh,
            rule => non_conductive_must_remain_visible,
            prettify => forbidden}}.
