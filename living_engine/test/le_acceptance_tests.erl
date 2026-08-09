%% le_acceptance_tests — residual-honesty acceptance tests (updated to the
%% supplied freezes). The Living Engine is accepted only when ALL pass.
-module(le_acceptance_tests).
-include_lib("eunit/include/eunit.hrl").
-include("living_engine.hrl").

surface() -> #{p => 0.62, d => 0.31, kappa => 0.7, style_pole => positivist}.

%% A. Pure core isolatable: every pure-kernel module's remote calls stay
%% inside the pure set + stdlib (living layers strippable). Domain pairs,
%% ITRs and Benefit are OUTSIDE kernel behavior.
isolatability_test() ->
    Pure = [cube_geometry, le_tim, le_shells, le_cape, le_state, le_transition],
    Allowed = Pure ++ [lists, maps, erlang],
    lists:foreach(
      fun(Mod) ->
          {module, Mod} = code:ensure_loaded(Mod),
          {ok, {Mod, [{imports, Imps}]}} =
              beam_lib:chunks(code:which(Mod), [imports]),
          Called = lists:usort([M || {M, _F, _A} <- Imps]),
          ?assertEqual([], Called -- Allowed)
      end, Pure).

%% B. Pure #state{} free of continuous magnitudes as identity; Finding-E
%% surface metrics optional and never load-bearing.
purity_test() ->
    S  = le_state:new(ile),
    Ss = le_state:new(ile, surface()),
    ?assertEqual(le_state:pure_projection(S), le_state:pure_projection(Ss)),
    Events = [advance_cape, {mark_shell, forced_placement}, advance_cape],
    ?assertEqual(le_state:pure_projection(le_transition:replay(S,  Events)),
                 le_state:pure_projection(le_transition:replay(Ss, Events))),
    P = le_state:pure_projection(Ss),
    ?assertNot(lists:any(fun is_float/1, maps:values(maps:remove(domain_content, P)))),
    ?assert(le_surface:valid(surface())),
    ?assert(le_surface:valid(undefined)),
    ?assertNot(le_surface:valid(#{p => -1, d => 0, kappa => 0.5,
                                  style_pole => positivist})),
    ?assertNot(le_surface:valid(#{p => 1, d => 0, kappa => 1.5,
                                  style_pole => negativist})).

%% C. Shell marks restricted to the four locked signs; Soft/Hard failures
%% map only onto them.
locked_shell_signs_test() ->
    ?assertEqual([premature_translation, forced_placement,
                  new_defensive_structure, residual_fragmentation],
                 le_shells:signs()),
    S = le_state:new(sle),
    ?assertMatch({ok, _, _},
                 le_transition:transition(S, #{}, {mark_shell, residual_fragmentation}, 1)),
    ?assertError(_, le_transition:transition(S, #{}, {mark_shell, made_up_sign}, 1)),
    ?assertEqual({mark_shell, premature_translation},
                 le_surface:failure_to_shell(soft, premature_translation)),
    ?assertMatch({error, _}, le_surface:failure_to_shell(hard, prettified)).

%% D. Pure transitions reconstructible without reference to the Atlas.
reconstruction_test() ->
    S0 = le_state:new(lii),
    Events = [advance_cape, advance_cape, {mark_shell, new_defensive_structure},
              {set_domain_content, #{its => x, i => y}},
              advance_cape, advance_cape, {clear_shell, new_defensive_structure},
              advance_cape],
    Final = le_transition:replay(S0, Events),
    ?assertEqual(ok, le_observer:verify_reconstruction(S0, Events, Final)).

%% E. Atlas mapping deterministic; four distinct layers + drive sensation for
%% all 16 TIMs; locked Perceptual Signature faces.
atlas_determinism_test() ->
    lists:foreach(
      fun(TIM) ->
          lists:foreach(
            fun(Ph) ->
                T = (le_state:emit_traces(le_state:new(TIM)))#{cape_phase => Ph},
                E1 = le_atlas:envelope(T), E2 = le_atlas:envelope(T),
                ?assertEqual(E1, E2),
                L = maps:get(layers, E1),
                ?assertEqual(4, maps:size(L)),
                ?assert(maps:is_key(dominant, maps:get(drive_sensation, E1)))
            end, le_cape:phases())
      end, le_tim:tims()),
    ?assertEqual(openness_unresolved_potential,   face(ile)),
    ?assertEqual(comfort_embodied_stabilization,  face(sei)),
    ?assertEqual(force_impact_territorial_claim,  face(esi)),
    ?assertEqual(trajectory_anticipation,         face(ili)),
    %% romance styles: surface phenotype of dominant drive sensation only
    E = le_atlas:envelope(le_state:emit_traces(le_state:new(ile))),
    ?assertMatch(#{romance_style := childlike, generative := never,
                   of_drive_sensation := _},
                 maps:get(surface_phenotypes, E)).

face(TIM) ->
    E = le_atlas:envelope(le_state:emit_traces(le_state:new(TIM))),
    maps:get(face, maps:get(perceptual_signature, maps:get(layers, E))).

%% F. Stage-4 / Grok expression never leaves the current Atlas envelope.
expression_envelope_test() ->
    S = le_transition:replay(le_state:new(eie), [{mark_shell, premature_translation}]),
    Env = le_observer:living_view(S),
    Out = le_expression:render(#{say => hello}, Env),
    ?assertEqual(ok, le_expression:validate(Out, Env)),
    Bad = Out#{channels => [te]},
    ?assertMatch({violation, _}, le_expression:validate(Bad, Env)).

%% G. Shell residual signs remain visible; never prettified away.
shell_visibility_test() ->
    S = le_transition:replay(le_state:new(sli), [{mark_shell, residual_fragmentation}]),
    Env = le_observer:living_view(S),
    Out = le_expression:render(#{}, Env),
    ?assertEqual([residual_fragmentation], maps:get(residual_marks, Out)),
    ?assertMatch({violation, _},
                 le_expression:validate(Out#{residual_marks => []}, Env)).

%% H. CAPE raises only when residual Shell signs = 0 after a full cycle.
cape_raising_test() ->
    Cycle = [advance_cape, advance_cape, advance_cape, advance_cape],
    Clean = le_transition:replay(le_state:new(see), Cycle),
    ?assertEqual(1, Clean#state.altitude),
    Marked = le_transition:replay(le_state:new(see),
                                  [{mark_shell, forced_placement} | Cycle]),
    ?assertEqual(0, Marked#state.altitude),
    Cleared = le_transition:replay(Marked,
                                   [{clear_shell, forced_placement} | Cycle]),
    ?assertEqual(1, Cleared#state.altitude).

%% I. Dual-regime observation: pure causal chains from pure data alone;
%% residual #2 dimensionality with independent contributions.
observer_test() ->
    S0 = le_state:new(iee),
    {ok, S1, T1} = le_transition:transition(S0, #{}, advance_cape, 1),
    {ok, S2, T2} = le_transition:transition(S1, #{}, {mark_shell, forced_placement}, 2),
    {ok, S3, T3} = le_transition:transition(S2, #{}, {enrich_surface, surface()}, 3),
    Chain = le_observer:causal_chain([T1, T2, T3]),
    ?assertMatch([#{cause := cape_cycle, changed := [cape_phase]},
                  #{cause := shell_residual, changed := [shell_signs]},
                  #{cause := surface_only_no_pure_effect, changed := []}],
                 Chain),
    #{dimensionality := Dim} = le_observer:pure_view(S3),
    ?assertMatch(#{model_a := 4, radial := 0, contributions := independent},
                 maps:get(1, Dim)),
    ?assertMatch(#{finding_e_valid := true}, le_observer:surface_metrics(S3)).

%% J. Structure: 16 locked stacks; ITR ego transfer; the four closed
%% higher-order Benefit routing cycles; four supervision rings.
structure_test() ->
    lists:foreach(fun(TIM) ->
        ?assertEqual(8, length(lists:usort(le_tim:stack(TIM))))
    end, le_tim:tims()),
    Rings = lists:usort([lists:sort(le_itr:benefit_ring(T)) || T <- le_tim:tims()]),
    ?assertEqual(4, length(Rings)),
    ?assert(lists:all(fun(R) -> length(R) =:= 4 end, Rings)),
    SupRings = lists:usort([lists:sort(le_itr:supervision_ring(T)) || T <- le_tim:tims()]),
    ?assertEqual(4, length(SupRings)),
    ?assertEqual(#{from => [its, i], to => [its, it],
                   rule => leading_pair_to_creative_pair},
                 le_itr:route(ile)),
    %% ILE -> SEI (duality): Ne lands at SEI pos 5 (suggestive), Ti at pos 6.
    [Lead, Crea] = le_itr:ego_transfer(ile, sei),
    ?assertMatch(#{role := leading_pair, element := ne,
                   receiver_position := 5}, Lead),
    ?assertMatch(#{role := creative_pair, element := ti,
                   receiver_position := 6}, Crea).
