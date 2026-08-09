%% le_expression — Atlas-to-Stage-4 / Grok expression contract (Section 6).
%% Every expression receives (pure intention, current Atlas envelope) and must
%% stay inside the envelope. Residual Shell signs remain visible. Expression
%% never claims continuous personality magnitudes as identity and never writes
%% back into pure state (all functions here are pure; none return a #state{}).
-module(le_expression).
-export([render/2, validate/2, grok_request/2]).

%% Produce a lawful expression from pure intention + envelope.
render(Intention, Env) ->
    #{layers := Layers, allowed_channels := Chans,
      shell_constraints := #{residual_signs := Sh},
      drive_sensation := #{dominant := Sens}} = Env,
    #{intention => Intention,
      channels => Chans,
      register => maps:get(face, maps:get(perceptual_signature, Layers)),
      romantic_field => maps:get(ego_pair,
                                 maps:get(native_romantic_emergence, Layers)),
      execution_domain => maps:get(domain_pair,
                                   maps:get(competence_based_execution, Layers)),
      vital_polarity => maps:get(polarity, maps:get(vital_drive_cycle, Layers)),
      drive_sensation => Sens,
      residual_marks => Sh,          %% non-conductive material stays visible
      envelope_tim => maps:get(tim, Env)}.

%% Gate for ANY Stage-4 output or Grok API response before acceptance.
validate(Out, Env) ->
    Checks =
        [{channels_within_envelope,
          subset(maps:get(channels, Out, []), maps:get(allowed_channels, Env))},
         {residual_shells_visible,
          lists:sort(maps:get(residual_marks, Out, missing)) =:=
              lists:sort(maps:get(residual_signs,
                                  maps:get(shell_constraints, Env)))},
         {execution_domain_lawful,
          maps:get(execution_domain, Out, missing) =:=
              maps:get(domain_pair,
                       maps:get(competence_based_execution,
                                maps:get(layers, Env)))},
         {no_personality_magnitude_identity,
          not maps:is_key(personality_magnitudes, Out)
              andalso not maps:is_key(identity_magnitudes, Out)},
         {envelope_tim_match,
          maps:get(envelope_tim, Out, missing) =:= maps:get(tim, Env)}],
    case [K || {K, false} <- Checks] of
        [] -> ok;
        Violations -> {violation, Violations}
    end.

subset(Xs, Ys) -> lists:all(fun(X) -> lists:member(X, Ys) end, Xs).

%% Build the constrained request for a Stage-4 / Grok call. Transport is a
%% deployment concern; the contract is that BOTH inputs are supplied and the
%% response is gated by validate/2 before acceptance.
grok_request(Intention, Env) ->
    #{pure_intention => Intention,
      atlas_envelope => Env,
      constraint =>
          <<"Expression must remain inside the supplied Atlas envelope: "
            "use only allowed channels; keep the four layers distinct; "
            "keep residual Shell signs visible (never rewrite non-conductive "
            "material as conductive); never claim continuous personality "
            "magnitudes as identity; never write back into pure state.">>}.
