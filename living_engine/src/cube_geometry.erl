%% cube_geometry — Model A positional lattice. ABSOLUTE FREEZE.
%% Position-to-access rules: bandwidth, conscious/automatic, valued/unvalued,
%% accepting/producing are fixed by position number and never reopened.
-module(cube_geometry).
-export([positions/0, access/1, bandwidth/1, frame/1, valued/1, mode/1, name/1,
         dimensionality/2]).

positions() -> lists:seq(1, 8).

%% pos => bandwidth, frame, valued, mode, canonical name
access(1) -> #{bandwidth => 4, frame => conscious, valued => true,  mode => accepting, name => leading};
access(2) -> #{bandwidth => 3, frame => conscious, valued => true,  mode => producing, name => creative};
access(3) -> #{bandwidth => 2, frame => conscious, valued => false, mode => accepting, name => role};
access(4) -> #{bandwidth => 1, frame => conscious, valued => false, mode => producing, name => vulnerable};
access(5) -> #{bandwidth => 1, frame => automatic, valued => true,  mode => accepting, name => suggestive};
access(6) -> #{bandwidth => 2, frame => automatic, valued => true,  mode => producing, name => activating};
access(7) -> #{bandwidth => 3, frame => automatic, valued => false, mode => accepting, name => ignoring};
access(8) -> #{bandwidth => 4, frame => automatic, valued => false, mode => producing, name => demonstrative}.

bandwidth(P) -> maps:get(bandwidth, access(P)).
frame(P)     -> maps:get(frame, access(P)).
valued(P)    -> maps:get(valued, access(P)).
mode(P)      -> maps:get(mode, access(P)).
name(P)      -> maps:get(name, access(P)).

%% Residual #2 (ABSOLUTE FREEZE): dimensionality receives INDEPENDENT
%% contributions from Model A position and radial altitude. CAPE expands the
%% second without erasing Model A asymmetry — the two are never collapsed.
dimensionality(Pos, Altitude) ->
    #{model_a => bandwidth(Pos),        %% positional asymmetry, never erased
      radial  => Altitude,              %% expanded by CAPE raising only
      contributions => independent}.
