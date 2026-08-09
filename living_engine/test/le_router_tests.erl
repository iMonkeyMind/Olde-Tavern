%% le_router_tests — residual-honesty acceptance tests for the higher-layer
%% router (Router Spec v1.0). Mirrored 1:1 by verify/le_router_ref.py for
%% environments without Erlang/OTP.
-module(le_router_tests).
-include_lib("eunit/include/eunit.hrl").

packet() ->
    #{input_summary => <<"traveler asks the smith to hold the gate line">>,
      active_primitives =>
          [#{element => se,
             evidence => <<"hold the gate line against the push">>,
             probe_match => <<"what can this presently impose or resist">>},
           #{element => fi,
             evidence => <<"asks the smith personally, as an ally">>,
             probe_match => <<"what coupling exists between these">>}],
      origin => #{perspective => we, club => sf},
      polarity => expenditure,
      route => mobilize,
      conductivity => #{status => shell_risk,
                        residual_signs => [forced_placement]},
      packaged_form => <<"mobilize embodied capacity through the ally bond">>,
      social_request_flag => true,
      confidence => high}.

surface() -> #{p => 0.5, d => 0.2, kappa => 0.9, style_pole => negativist}.

setup() ->
    {ok, R} = le_router:start_link(),
    {ok, A1} = living_agent:start_link(lsi),   %% se at pos 2 (creative)
    {ok, A2} = living_agent:start_link(iee),   %% se at pos 8; fi creative
    {ok, A3} = living_agent:start_link(ili),   %% se pos 5, fi pos 6 (Super-Id)
    {ok, _} = le_router:register_agent(R, smith, A1),
    {ok, _} = le_router:register_agent(R, bard, A2),
    {ok, _} = le_router:register_agent(R, tinker, A3),
    {R, [A1, A2, A3]}.

gate_rejects_test() ->
    Bad = fun(P) -> {reject, _} = le_packet_gate:validate(P), ok end,
    P = packet(),
    ok = Bad(P#{route := invented_route}),
    ok = Bad(P#{polarity := sideways}),
    ok = Bad(P#{origin := #{perspective => x, club => sf}}),
    ok = Bad(P#{route := contemplate}),        %% origin mismatch (we vs i)
    ok = Bad(P#{active_primitives :=
                    [#{element => qq, evidence => <<"x">>}]}),
    ok = Bad(P#{active_primitives := [#{element => se}]}),  %% no evidence
    ok = Bad(P#{conductivity := #{status => shell_risk,
                                  residual_signs => [prettified]}}),
    ok = Bad(P#{confidence := 0.93}),          %% continuous score
    ok = Bad(P#{demandedness => 0.7}),         %% stray continuous field
    ok = Bad(P#{active_primitives :=
                    [#{element => se, evidence => <<"aggression">>}]}),
    {ok, _} = le_packet_gate:validate(P).

%% Residual-honesty hardening v1.1.1: the gate is TOTAL over packet
%% structure — every malformed shape yields {reject, Reasons}, never a
%% crash; valid packets still pass with the packet returned unchanged.
gate_total_over_malformed_shapes_test() ->
    P = packet(),
    Reject = fun(Pk, Reason) ->
                     {reject, Rs} = le_packet_gate:validate(Pk),
                     ?assert(lists:any(fun(R) when is_tuple(R) ->
                                               element(1, R) =:= Reason;
                                          (R) -> R =:= Reason
                                       end, Rs))
             end,
    Reject(P#{origin := <<"we,sf">>},        origin_not_a_map),
    Reject(P#{origin := [we, sf]},           origin_not_a_map),
    Reject(P#{origin := undefined},          origin_not_a_map),
    Reject(maps:remove(route, P),            route_not_in_locked_sixteen),
    Reject(P#{route := [mobilize]},          route_not_in_locked_sixteen),
    Reject(P#{polarity := 3},                polarity_not_locked),
    Reject(P#{conductivity := <<"clean">>},  conductivity_not_a_map),
    Reject(P#{conductivity := undefined},    conductivity_not_a_map),
    Reject(P#{conductivity := #{status => shell_risk,
                                residual_signs => 7}},
           residual_signs_not_a_list),
    Reject(P#{conductivity := #{status => shell_risk,
                                residual_signs => [forced_placement | bad]}},
           residual_signs_not_a_list),
    Reject(P#{active_primitives := [#{element => se,
                                      evidence => <<"x">>} | bad]},
           active_primitives_missing_or_empty),
    Reject(P#{active_primitives := <<"none">>},
           active_primitives_missing_or_empty),
    Reject(P#{extra => #{0.7 => x}},         %% float as a map KEY
           continuous_magnitude_as_load_bearing_field),
    Reject(P#{extra => [a | 0.7]},           %% float in an improper tail
           continuous_magnitude_as_load_bearing_field),
    Reject(P#{social_request_flag := yes},
           social_request_flag_not_boolean),
    Reject(P#{confidence := 0.93},           confidence_not_discrete),
    %% valid behavior bit-identical: same packet term returned, unrewritten
    {ok, Same} = le_packet_gate:validate(P),
    ?assertEqual(P, Same).

content_true_landing_test() ->
    L = le_router:landing(lsi, se, content_true),
    ?assertEqual(2, maps:get(position, L)),
    ?assertEqual(content_true, maps:get(mode, L)),
    ?assertEqual(creative, maps:get(name, maps:get(access, L))).

super_id_landing_and_fallback_test() ->
    %% ili: fi at position 6 (activating), se at position 5 (suggestive)
    %% -> super_id landings under the policy; lsi: fi at position 3 (role)
    %% -> falls back to content_true at its locked position.
    Fi = le_router:landing(ili, fi, content_true_and_super_id),
    ?assertEqual(6, maps:get(position, Fi)),
    ?assertEqual(super_id, maps:get(mode, Fi)),
    Se = le_router:landing(ili, se, content_true_and_super_id),
    ?assertEqual(5, maps:get(position, Se)),
    ?assertEqual(super_id, maps:get(mode, Se)),
    Fb = le_router:landing(lsi, fi, content_true_and_super_id),
    ?assertEqual(3, maps:get(position, Fb)),
    ?assertEqual(content_true, maps:get(mode, Fb)).

broadcast_and_trace_test() ->
    {R, _} = setup(),
    {ok, Entry} = le_router:inject(R, packet(),
                                   #{targeting => broadcast,
                                     policy => content_true_and_super_id,
                                     demand => severe,
                                     surface => surface()}),
    ?assertEqual([bard, smith, tinker], lists:sort(maps:get(targets, Entry))),
    [begin
         Evs = maps:get(pure_events_issued, PT),
         %% shells marked before advance_cape; advance issued (social+severe)
         ?assert(lists:member({mark_shell, forced_placement}, Evs)),
         ?assert(lists:member(advance_cape, Evs)),
         %% identical-element transmission: only packet elements land
         Els = [E || #{element := E} <- maps:get(landings, PT)],
         ?assertEqual([fi, se], lists:sort(Els)),
         Proj = maps:get(resulting_pure_projection, PT),
         ?assertEqual([forced_placement], maps:get(shell_signs, Proj)),
         ?assertEqual(0, maps:get(altitude, Proj))   %% ascending only; no raise
     end || PT <- maps:get(per_target, Entry)],
    Log = le_router:injection_log(R),
    ?assertEqual(1, length(Log)).

reconstruction_test() ->
    %% Router-issued events replay to the same pure projection with no Atlas.
    {R, [A1 | _]} = setup(),
    {ok, Entry} = le_router:inject(R, packet(), #{targeting => explicit,
                                                  targets => [smith]}),
    [PT] = maps:get(per_target, Entry),
    Evs = maps:get(pure_events_issued, PT),
    S0 = le_state:new(lsi),
    Final = le_transition:replay(S0, Evs),
    ?assertEqual(maps:get(resulting_pure_projection, PT),
                 le_state:pure_projection(Final)),
    ?assertMatch(#{rotation := lsi}, living_agent:pure_view(A1)).

surface_not_load_bearing_test() ->
    %% Same packet with and without surface -> identical pure projections.
    {R1, _} = setup(), {R2, _} = setup(),
    {ok, E1} = le_router:inject(R1, packet(), #{targeting => explicit,
                                                targets => [bard],
                                                surface => surface()}),
    {ok, E2} = le_router:inject(R2, packet(), #{targeting => explicit,
                                                targets => [bard]}),
    [P1] = maps:get(per_target, E1), [P2] = maps:get(per_target, E2),
    ?assertEqual(maps:get(resulting_pure_projection, P1),
                 maps:get(resulting_pure_projection, P2)).

content_driven_super_id_preference_test() ->
    {R, _} = setup(),
    Ags = le_router:agents(R),
    Sel = le_router:select_targets(#{targeting => content_driven},
                                   Ags, packet()),
    %% se/fi valued hits: smith (lsi: se pos 2), bard (iee: fi pos 2),
    %% tinker (ili: se pos 5, fi pos 6 = Super-Id). social_request_flag =
    %% true and a Super-Id hit exists -> selection narrows to tinker.
    ?assertEqual([tinker], [N || {N, _} <- Sel]).
