%% le_tim — the 16 Rotations (TIMs) and locked element algebra.
%% Stacks are generated deterministically from (leading, creative); no tables to drift.
-module(le_tim).
-export([tims/0, ego/1, stack/1, element_at/2, position_of/2,
         class/1, attitude/1, rationality/1, sib/1, opp/1,
         temperament/1, dominant_perceiving/1, leading/1, creative/1]).

%% ---- element algebra (locked) ----
class(ne) -> n; class(ni) -> n;
class(se) -> s; class(si) -> s;
class(te) -> t; class(ti) -> t;
class(fe) -> f; class(fi) -> f.

attitude(E) when E =:= ne; E =:= se; E =:= te; E =:= fe -> extro;
attitude(_) -> intro.

rationality(E) ->
    case class(E) of
        n -> irrational; s -> irrational;
        t -> rational;   f -> rational
    end.

%% sibling element: same attitude, paired class (N<->S, T<->F)
sib(ne) -> se; sib(se) -> ne; sib(ni) -> si; sib(si) -> ni;
sib(te) -> fe; sib(fe) -> te; sib(ti) -> fi; sib(fi) -> ti.

%% opposite attitude, same class
opp(ne) -> ni; opp(ni) -> ne; opp(se) -> si; opp(si) -> se;
opp(te) -> ti; opp(ti) -> te; opp(fe) -> fi; opp(fi) -> fe.

%% ---- the 16 TIMs: {tim, leading, creative} ----
tims() ->
    [ile, sei, ese, lii, eie, lsi, sle, iei,
     see, ili, lie, esi, lse, eii, iee, sli].

ego(ile) -> {ne, ti}; ego(sei) -> {si, fe}; ego(ese) -> {fe, si}; ego(lii) -> {ti, ne};
ego(eie) -> {fe, ni}; ego(lsi) -> {ti, se}; ego(sle) -> {se, ti}; ego(iei) -> {ni, fe};
ego(see) -> {se, fi}; ego(ili) -> {ni, te}; ego(lie) -> {te, ni}; ego(esi) -> {fi, se};
ego(lse) -> {te, si}; ego(eii) -> {fi, ne}; ego(iee) -> {ne, fi}; ego(sli) -> {si, te}.

leading(TIM)  -> element(1, ego(TIM)).
creative(TIM) -> element(2, ego(TIM)).

%% Model A stack, positions 1..8, generated from the ego pair.
stack(TIM) ->
    {L, C} = ego(TIM),
    [L, C, sib(L), sib(C), opp(sib(L)), opp(sib(C)), opp(L), opp(C)].

element_at(TIM, Pos) -> lists:nth(Pos, stack(TIM)).

position_of(TIM, El) ->
    Stack = stack(TIM),
    length(lists:takewhile(fun(X) -> X =/= El end, Stack)) + 1.

%% EP/EJ/IP/IJ from the leading element only (surface phenotype, never generative).
temperament(TIM) ->
    L = leading(TIM),
    case {attitude(L), rationality(L)} of
        {extro, irrational} -> ep;
        {extro, rational}   -> ej;
        {intro, irrational} -> ip;
        {intro, rational}   -> ij
    end.

%% Dominant perceiving element of the ego block (drives the Perceptual Signature).
dominant_perceiving(TIM) ->
    {L, C} = ego(TIM),
    case rationality(L) of
        irrational -> L;
        rational   -> C
    end.
