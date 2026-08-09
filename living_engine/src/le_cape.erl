%% le_cape — CAPE four-phase cycle. ABSOLUTE FREEZE.
%% Release -> Leadership(St+Tm) -> Reversion -> Re-ownership.
%% RAISING RULE: altitude is raised iff residual Shell signs are ZERO at the
%% completion of Re-ownership. Otherwise the cycle re-enters Release at the
%% same altitude. Ascending only: altitude never decreases anywhere.
-module(le_cape).
-include("living_engine.hrl").
-export([phases/0, next_phase/1, phase_index/1, advance/1]).

phases() -> [release, leadership_st_tm, reversion, reownership].

next_phase(release)          -> leadership_st_tm;
next_phase(leadership_st_tm) -> reversion;
next_phase(reversion)        -> reownership;
next_phase(reownership)      -> release.

phase_index(release)          -> 0;
phase_index(leadership_st_tm) -> 1;
phase_index(reversion)        -> 2;
phase_index(reownership)      -> 3.

%% Pure. The only place altitude can change; the raising rule lives here alone.
advance(#state{cape_phase = reownership, shell_signs = [], altitude = A} = S) ->
    S#state{cape_phase = release, altitude = A + 1};   %% raise: iff zero residual Shells
advance(#state{cape_phase = reownership} = S) ->
    S#state{cape_phase = release};                     %% residual Shells: no raise
advance(#state{cape_phase = P} = S) ->
    S#state{cape_phase = next_phase(P)}.
