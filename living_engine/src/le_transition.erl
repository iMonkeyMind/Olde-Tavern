%% le_transition — pure transition/4. FROZEN SEMANTICS:
%%   transition(State, Intention, Event, Seq) -> {ok, State', TraceEntry}
%% Pure, deterministic, total over the locked event vocabulary. No new pure
%% operators. Layer boundary (Layer 1 spec): domain pairs, ITRs and Benefit
%% remain OUTSIDE pure Stage-1 kernel behavior — this module never consults
%% them; domain_content is stored as opaque discrete formal content only.
%% Shell marks are restricted to the four locked Shell signs (le_shells).
%% Surface enrichment is written through {enrich_surface, M} but is NEVER
%% read by any clause here — pure evolution is independent of it.
-module(le_transition).
-include("living_engine.hrl").
-export([transition/4, replay/2]).

transition(#state{} = S, Intention, Event, Seq) ->
    S1 = apply_event(Event, S),
    Trace = #{seq => Seq,
              intention => Intention,          %% intentions remain pure
              event => Event,
              before => le_state:pure_projection(S),
              'after' => le_state:pure_projection(S1),
              cause => cause_of(Event)},
    {ok, S1, Trace}.

%% ---- locked event vocabulary ----
apply_event(advance_cape, S) ->
    le_cape:advance(S);
apply_event({mark_shell, Sign}, #state{shell_signs = Sh} = S) ->
    true = le_shells:is_locked_sign(Sign),     %% only the four locked signs
    S#state{shell_signs = lists:usort([Sign | Sh])};
apply_event({clear_shell, Sign}, #state{shell_signs = Sh} = S) ->
    S#state{shell_signs = lists:delete(Sign, Sh)};
apply_event({set_domain_content, C}, #state{} = S) when is_map(C) ->
    S#state{domain_content = C};               %% opaque discrete content
apply_event({enrich_surface, M}, #state{} = S) when is_map(M); M =:= undefined ->
    S#state{surface = M};                      %% optional; never identity
apply_event(noop, S) ->
    S.

cause_of(advance_cape)            -> cape_cycle;
cause_of({mark_shell, _})         -> shell_residual;
cause_of({clear_shell, _})        -> shell_resolution;
cause_of({set_domain_content, _}) -> domain_pair_update;
cause_of({enrich_surface, _})     -> surface_only_no_pure_effect;
cause_of(noop)                    -> none.

%% Reconstructibility: replay events over an initial state WITHOUT the Atlas.
replay(S0, Events) ->
    lists:foldl(fun(E, S) -> apply_event(E, S) end, S0, Events).
