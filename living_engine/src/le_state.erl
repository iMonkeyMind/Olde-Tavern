%% le_state — pure #state{} construction, pure projection, trace emission.
%% pure_projection/1 defines PURE IDENTITY. It excludes `surface` by
%% construction, so surface enrichment can never become load-bearing identity.
-module(le_state).
-include("living_engine.hrl").
-export([new/1, new/2, pure_projection/1, emit_traces/1, positions_for/1]).

positions_for(TIM) ->
    Stack = le_tim:stack(TIM),
    maps:from_list(
      [{P, (cube_geometry:access(P))#{element => lists:nth(P, Stack)}}
       || P <- cube_geometry:positions()]).

new(TIM) -> new(TIM, undefined).

%% Surface is optional enrichment (e.g. Fi metrics #{p, d, kappa, style_pole}).
new(TIM, Surface) ->
    true = lists:member(TIM, le_tim:tims()),
    #state{rotation = TIM,
           positions = positions_for(TIM),
           cape_phase = release,
           shell_signs = [],
           altitude = 0,
           domain_content = #{},
           surface = Surface}.

%% Pure identity of the agent. NO surface. Every dependent-variable change
%% must be reconstructible from sequences of these projections alone.
pure_projection(#state{rotation = R, cape_phase = P, shell_signs = Sh,
                       altitude = A, domain_content = D}) ->
    #{rotation => R, cape_phase => P, shell_signs => lists:sort(Sh),
      altitude => A, domain_content => D}.

%% Section 5.1 — pure traces emitted to the Atlas. Surface enrichment rides
%% along explicitly marked non-load-bearing; the Atlas mapping never uses it
%% to derive the envelope (see le_atlas: envelope depends on pure keys only).
emit_traces(#state{surface = Surf} = S) ->
    Base = pure_projection(S),
    case Surf of
        undefined -> Base#{surface_enrichment => none};
        M when is_map(M) -> Base#{surface_enrichment =>
                                      #{values => M, load_bearing => never}}
    end.
