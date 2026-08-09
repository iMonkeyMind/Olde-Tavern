%% le_itr — Intertype routing. HIGHER-ORDER LAYER (outside pure Stage-1
%% kernel behavior). Freezes honored:
%%   * ITR = ordered movement of the SOURCE leading-pair -> creative-pair
%%     into the RECEIVER positions given by the Ego transfer of that relation
%%     (source ego elements land at their locked positions in the receiver's
%%     Model A stack).
%%   * Benefit rings are the four closed higher-order social routing cycles.
%% Benefit and supervision are derived structurally (no tables to drift):
%%   Benefit:      benefactor's leading  = beneficiary's demonstrative (pos 8)
%%                 benefactor's creative = beneficiary's suggestive    (pos 5)
%%   Supervision:  supervisor's creative = supervisee's leading        (pos 1)
%%                 supervisor's leading  = supervisee's vulnerable     (pos 4)
%% The benefit derivation closes into exactly four rings of four, matching
%% the frozen "four closed higher-order social routing cycles".
-module(le_itr).
-export([route/1, route/2, ego_transfer/2,
         beneficiary/1, benefactor/1, supervisee/1, supervisor/1,
         benefit_ring/1, supervision_ring/1, tim_from_ego/2]).

%% Intra-view route: the locked leading-pair -> creative-pair mapping.
route(TIM) ->
    #{from => le_domain_pairs:element_pair(le_tim:leading(TIM)),
      to   => le_domain_pairs:element_pair(le_tim:creative(TIM)),
      rule => leading_pair_to_creative_pair}.

%% Ego transfer of the relation Source -> Receiver: where the source's ego
%% elements sit in the receiver's locked stack, with their access properties.
ego_transfer(Src, Rcv) ->
    L = le_tim:leading(Src), C = le_tim:creative(Src),
    [#{role => leading_pair,  element => L,
       domain_pair => le_domain_pairs:element_pair(L),
       receiver_position => le_tim:position_of(Rcv, L),
       receiver_access => cube_geometry:access(le_tim:position_of(Rcv, L))},
     #{role => creative_pair, element => C,
       domain_pair => le_domain_pairs:element_pair(C),
       receiver_position => le_tim:position_of(Rcv, C),
       receiver_access => cube_geometry:access(le_tim:position_of(Rcv, C))}].

%% Full ITR: ordered movement leading-pair -> creative-pair into the
%% receiver positions given by the Ego transfer of the relation.
route(Src, Rcv) ->
    #{source => Src, receiver => Rcv,
      ordered_movement => ego_transfer(Src, Rcv),
      rule => leading_pair_then_creative_pair_via_ego_transfer}.

tim_from_ego(L, C) ->
    [TIM] = [T || T <- le_tim:tims(), le_tim:ego(T) =:= {L, C}],
    TIM.

%% ---- Benefit (the four closed higher-order social routing cycles) ----
beneficiary(TIM) ->
    L = le_tim:leading(TIM), C = le_tim:creative(TIM),
    tim_from_ego(le_tim:sib(le_tim:opp(C)), le_tim:opp(L)).

benefactor(TIM) ->
    [B] = [T || T <- le_tim:tims(), beneficiary(T) =:= TIM], B.

benefit_ring(TIM) -> ring(TIM, fun beneficiary/1).

%% ---- Supervision ----
supervisee(TIM) ->
    L = le_tim:leading(TIM), C = le_tim:creative(TIM),
    tim_from_ego(C, le_tim:sib(L)).

supervisor(TIM) ->
    [S] = [T || T <- le_tim:tims(), supervisee(T) =:= TIM], S.

supervision_ring(TIM) -> ring(TIM, fun supervisee/1).

ring(TIM, Step) -> ring(TIM, Step, [TIM]).
ring(TIM, Step, Acc) ->
    Next = Step(hd(lists:reverse(Acc))),
    case Next =:= TIM of
        true  -> Acc;
        false -> ring(TIM, Step, Acc ++ [Next])
    end.
