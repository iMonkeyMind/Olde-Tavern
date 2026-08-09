%% le_surface — Layer 3, OPTIONAL surface (Finding E). HIGHER LAYER ONLY.
%% Continuous Fi protective-pair metrics:
%%   P >= 0 (preferred magnitude), D >= 0 (disturbance),
%%   kappa in [0,1] (supporting coefficient),
%%   style_pole in {positivist, negativist}.
%% Permitted uses: dual-regime logging and graded CAPE metrics.
%% NEVER load-bearing identity or conductivity conditions inside pure state
%% (enforced by construction: no pure module references this one, and
%% le_state:pure_projection/1 excludes surface).
%% Soft/Hard failures map ONLY onto the four locked Shell signs.
-module(le_surface).
-export([valid/1, failure_to_shell/2]).

valid(#{p := P, d := D, kappa := K, style_pole := Pole}) ->
    is_number(P) andalso P >= 0 andalso
    is_number(D) andalso D >= 0 andalso
    is_number(K) andalso K >= 0 andalso K =< 1 andalso
    lists:member(Pole, [positivist, negativist]);
valid(undefined) -> true;          %% surface is optional
valid(_) -> false.

%% Surface diagnostics may PROPOSE a pure {mark_shell, Sign} event; the only
%% lawful targets are the four locked Shell signs. This function enforces
%% exactly that constraint and invents no thresholds of its own — the caller
%% supplies the diagnosed severity and the intended sign.
failure_to_shell(Severity, Sign)
  when Severity =:= soft; Severity =:= hard ->
    case le_shells:is_locked_sign(Sign) of
        true  -> {mark_shell, Sign};
        false -> {error, {not_a_locked_shell_sign, Sign}}
    end.
