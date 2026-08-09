%% le_observer — Section 7 dual-regime observation & inspection.
%% Pure layer and living layer are independently inspectable. The living view
%% is observational only and recomputable at any time from pure state.
-module(le_observer).
-include("living_engine.hrl").
-export([pure_view/1, living_view/1, verify_reconstruction/3,
         causal_chain/1, surface_metrics/1]).

%% 7.1 Full pure layer view.
pure_view(#state{positions = Pos} = S) ->
    (le_state:pure_projection(S))#{positions => Pos,
        dimensionality =>
            maps:from_list([{P, cube_geometry:dimensionality(P, S#state.altitude)}
                            || P <- cube_geometry:positions()])}.

%% 7.2 Living layer view — derived, observational, recomputable.
living_view(#state{} = S) ->
    le_atlas:envelope(le_state:emit_traces(S)).

%% Residual honesty: the final pure projection must be reconstructible from
%% the initial state + event sequence alone, with no reference to the Atlas.
verify_reconstruction(S0, Events, #state{} = Final) ->
    Replayed = le_transition:replay(S0, Events),
    case le_state:pure_projection(Replayed) =:= le_state:pure_projection(Final) of
        true  -> ok;
        false -> {mismatch,
                  #{replayed => le_state:pure_projection(Replayed),
                    final    => le_state:pure_projection(Final)}}
    end.

%% Causal chain for dependent-variable changes, from pure trace entries only.
causal_chain(TraceEntries) ->
    [#{seq => maps:get(seq, T), cause => maps:get(cause, T),
       changed => changed_keys(maps:get(before, T), maps:get('after', T))}
     || T <- TraceEntries].

changed_keys(B, A) ->
    [K || K <- maps:keys(A), maps:get(K, B, undefined) =/= maps:get(K, A)].

%% OPTIONAL surface metrics (Finding E: P, D, kappa, style_pole).
%% Dual-regime LOGGING ONLY: read from surface, never fed into pure rules,
%% never a conductivity condition. Graded CAPE metric is reported alongside,
%% clearly marked as surface regime.
surface_metrics(#state{surface = undefined}) ->
    #{regime => surface, present => false};
surface_metrics(#state{surface = M, cape_phase = Ph, altitude = A}) ->
    #{regime => surface, present => true, load_bearing => never,
      finding_e_valid => le_surface:valid(M),
      values => M,
      graded_cape => #{phase => Ph, altitude => A,
                       graded => maps:with([p, d, kappa, style_pole], M)}}.
