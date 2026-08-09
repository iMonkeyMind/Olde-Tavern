%% le_shells — the four locked Shell signs. ABSOLUTE FREEZE (point 5).
%% Shell diagnostics inside pure state use ONLY these four discrete signs.
%% Soft/Hard surface failures (Finding E) may map onto these and nothing else
%% (see le_surface:failure_to_shell/2 in the higher layer).
-module(le_shells).
-export([signs/0, is_locked_sign/1]).

signs() ->
    [premature_translation,
     forced_placement,
     new_defensive_structure,
     residual_fragmentation].

is_locked_sign(S) -> lists:member(S, signs()).
