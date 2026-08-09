%% le_packet_gate — deterministic validation gate for Coordinate Packets
%% (Funnel Packaging Spec §4; Router Spec §3). HIGHER LAYER ONLY.
%%
%% The gate is pure and deterministic: no Claude/Funnel output is ever
%% trusted without passing every reject rule. The router calls this
%% defensively even for packets marked pre-validated — re-checking never
%% rewrites the packet (Router Spec §9) and costs nothing.
%%
%% Locked sets enforced here (never reopened):
%%   * eight elements               {ne,se,fe,te,ni,si,fi,ti}
%%   * four origin perspectives     {i,it,we,its} × clubs {nf,st,sf,nt}
%%   * two polarities               {accumulation, expenditure}
%%   * sixteen named routes         (origin × destination matrix, exact)
%%   * four Shell signs             le_shells:signs/0 (pure-kernel source)
%%   * discrete confidence          {high, medium, low}
%%   * NO continuous magnitude as load-bearing identity anywhere in the
%%     packet (floats permitted ONLY under the optional `surface` key,
%%     which is non-load-bearing by construction: le_state:pure_projection
%%     excludes surface, and no pure rule reads it).
-module(le_packet_gate).
-export([validate/1, routes/0, route_origin/1, elements/0,
         perspectives/0, clubs/0, trait_terms/0]).

elements()     -> [ne, se, fe, te, ni, si, fi, ti].
perspectives() -> [i, it, we, its].
clubs()        -> [nf, st, sf, nt].
polarities()   -> [accumulation, expenditure].
confidences()  -> [high, medium, low].

%% The sixteen named routes with their locked origin perspective (Dir-2).
routes() ->
    #{contemplate      => i,   express    => i,   share       => i,   theorize  => i,
      embody           => it,  act        => it,  coordinate  => it,  organize  => it,
      identify         => we,  mobilize   => we,  commune     => we,
      institutionalize => we,
      understand       => its, apply      => its, educate     => its, integrate => its}.

route_origin(R) -> maps:get(R, routes(), undefined).

%% §4.1 trait-reduction guard vocabulary (adversarial guards). A primitive
%% whose evidence IS a bare trait word, or that carries a `definition` field
%% naming a trait, is a trait reduction: reject.
trait_terms() ->
    [<<"creativity">>, <<"aggression">>, <<"emotion">>, <<"productivity">>,
     <<"prediction skill">>, <<"comfort preference">>, <<"morality">>,
     <<"intelligence">>].

%% validate(Packet) -> {ok, Packet} | {reject, [Reason]}.
%% Packet is a map with atom keys per Funnel Spec §2. Reasons are discrete
%% terms suitable for the causal trace. The packet is NEVER rewritten.
%%
%% TOTALIZATION CONTRACT (residual-honesty hardening v1.1.1): validate/1
%% is total over packet STRUCTURE — every malformed shape (non-map origin
%% or conductivity, non-list or improper-list residual_signs / primitives,
%% floats hidden in map keys or improper tails) yields a clean
%% {reject, Reasons}; no shape may crash the gate. Valid packets pass
%% bit-identically. Mirrored 1:1 by verify/le_router_ref.py:validate.
validate(P) when is_map(P) ->
    Checks =
        lists:flatten(
          [check_route(P),
           check_polarity(P),
           check_origin(P),
           check_primitives(P),
           check_conductivity(P),
           check_confidence(P),
           check_social_flag(P),
           check_no_load_bearing_continuum(P)]),
    case Checks of
        [] -> {ok, P};
        Rs -> {reject, Rs}
    end;
validate(_) ->
    {reject, [packet_not_a_map]}.

%% ---- individual reject rules (§4.1) ----

check_route(P) ->
    R = maps:get(route, P, undefined),
    case route_origin(R) of
        undefined -> [{route_not_in_locked_sixteen, R}];
        Origin ->
            %% total over origin shape: a non-map origin has no perspective
            case origin_perspective(P) of
                Origin -> [];
                Other  -> [{route_origin_mismatch, R, Other}]
            end
    end.

%% Total helper: the packet's origin perspective, or `undefined` when the
%% origin field is missing or not a map (never crashes on shape).
origin_perspective(P) ->
    case maps:get(origin, P, #{}) of
        O when is_map(O) -> maps:get(perspective, O, undefined);
        _                -> undefined
    end.

check_polarity(P) ->
    Pol = maps:get(polarity, P, undefined),
    case lists:member(Pol, polarities()) of
        true  -> [];
        false -> [{polarity_not_locked, Pol}]
    end.

check_origin(P) ->
    case maps:get(origin, P, #{}) of
        O when is_map(O) ->
            Persp = maps:get(perspective, O, undefined),
            Club  = maps:get(club, O, undefined),
            [{origin_perspective_not_locked, Persp}
             || not lists:member(Persp, perspectives())] ++
            [{origin_club_not_locked, Club}
             || not lists:member(Club, clubs())];
        O ->
            [{origin_not_a_map, O}]
    end.

check_primitives(P) ->
    Prims = maps:get(active_primitives, P, undefined),
    %% is_list/1 accepts improper cons cells; require a PROPER non-empty
    %% list before traversing, or lists:flatmap/2 would crash on the tail.
    case is_proper_list(Prims) andalso Prims =/= [] of
        true  -> lists:flatmap(fun check_primitive/1, Prims);
        false -> [active_primitives_missing_or_empty]
    end.

check_primitive(#{element := E} = Prim) ->
    ElOk = case lists:member(E, elements()) of
               true  -> [];
               false -> [{element_not_locked, E}]
           end,
    EvOk = case maps:get(evidence, Prim, <<>>) of
               Ev when is_binary(Ev), byte_size(Ev) > 0 -> [];
               _ -> [{evidence_span_missing, E}]
           end,
    ElOk ++ EvOk ++ check_trait_reduction(Prim);
check_primitive(Other) ->
    [{primitive_malformed, Other}].

check_trait_reduction(Prim) ->
    Ev  = normalize(maps:get(evidence, Prim, <<>>)),
    Def = normalize(maps:get(definition, Prim, <<>>)),
    Hit = fun(T) -> Ev =:= T orelse binary_contains(Def, T) end,
    case lists:any(Hit, trait_terms()) of
        true  -> [{trait_reduction_as_primary_definition,
                   maps:get(element, Prim, undefined)}];
        false -> []
    end.

check_conductivity(P) ->
    case maps:get(conductivity, P, #{}) of
        C when is_map(C) ->
            St = maps:get(status, C, undefined),
            Signs = maps:get(residual_signs, C, []),
            StOk = case lists:member(St, [clean, shell_risk]) of
                       true  -> [];
                       false -> [{conductivity_status_not_locked, St}]
                   end,
            StOk ++ check_residual_signs(St, Signs);
        C ->
            [{conductivity_not_a_map, C}]
    end.

%% Total over the residual_signs shape: only a proper list is traversed.
check_residual_signs(St, Signs) ->
    case is_proper_list(Signs) of
        false ->
            [{residual_signs_not_a_list, Signs}];
        true ->
            SignsOk = [{shell_sign_not_locked, S}
                       || S <- Signs, not le_shells:is_locked_sign(S)],
            Coh = case {St, Signs} of
                      {clean, [_ | _]} -> [clean_status_with_residual_signs];
                      _ -> []
                  end,
            SignsOk ++ Coh
    end.

check_confidence(P) ->
    Cf = maps:get(confidence, P, undefined),
    case lists:member(Cf, confidences()) of
        true  -> [];
        false -> [{confidence_not_discrete, Cf}]   %% no continuous scores
    end.

check_social_flag(P) ->
    case maps:get(social_request_flag, P, false) of
        B when is_boolean(B) -> [];
        Other -> [{social_request_flag_not_boolean, Other}]
    end.

%% No continuous numeric field as load-bearing identity: floats are
%% permitted ONLY inside a value stored under the key `surface` (optional
%% Finding-E enrichment, never identity). Everything else must be discrete.
check_no_load_bearing_continuum(P) ->
    case has_float(maps:remove(surface, P)) of
        true  -> [continuous_magnitude_as_load_bearing_field];
        false -> []
    end.

%% Total float sweep: covers map KEYS as well as values, and traverses
%% improper list tails safely — a continuous magnitude is load-bearing
%% wherever it sits, and no shape may crash the sweep.
has_float(F) when is_float(F) -> true;
has_float(M) when is_map(M) ->
    lists:any(fun({K, V}) -> has_float(K) orelse has_float(V) end,
              maps:to_list(M));
has_float([H | T]) ->
    has_float(H) orelse has_float(T);   %% handles improper tails: T any term
has_float(T) when is_tuple(T) ->
    has_float(tuple_to_list(T));
has_float(_) -> false.

is_proper_list([])      -> true;
is_proper_list([_ | T]) -> is_proper_list(T);
is_proper_list(_)       -> false.

%% ---- helpers ----
normalize(B) when is_binary(B) ->
    << <<(lower(C))>> || <<C>> <= B >>;
normalize(_) -> <<>>.

lower(C) when C >= $A, C =< $Z -> C + 32;
lower(C) -> C.

binary_contains(_Hay, <<>>) -> false;
binary_contains(Hay, Needle) ->
    binary:match(Hay, Needle) =/= nomatch.
