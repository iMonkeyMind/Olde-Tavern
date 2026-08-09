%% le_domain_pairs — Residual #1 domain pairs. ABSOLUTE FREEZE (verbatim):
%%   N = ITS + I,  S = WE + IT,  T = ITS + IT,  F = I + WE
%% LAYER NOTE: domain pairs remain OUTSIDE pure Stage-1 kernel BEHAVIOR.
%% This module is consulted only by higher layers (Atlas, ITR routing,
%% observation); the pure kernel stores domain content opaquely and never
%% calls in here.
-module(le_domain_pairs).
-export([pair/1, element_pair/1, domains/0, valid_domain_content/1]).

domains() -> [its, i, we, it].

pair(n) -> [its, i];
pair(s) -> [we, it];
pair(t) -> [its, it];
pair(f) -> [i, we].

element_pair(El) -> pair(le_tim:class(El)).

%% Higher-layer validation helper (not kernel behavior).
valid_domain_content(Content) when is_map(Content) ->
    lists:all(fun(K) -> lists:member(K, domains()) end, maps:keys(Content));
valid_domain_content(_) -> false.
