%% le_router — Higher-Layer Router: Funnel Packet -> Living Knot injection.
%% (Higher-Layer Router Spec v1.0, all sections.) HIGHER LAYER ONLY.
%%
%% Layer discipline (Spec §2, §9 — ABSOLUTE):
%%   * Pure Stage-1 never sees the Funnel, the packet, or this router. The
%%     router talks to living_agent ONLY through the locked pure event
%%     vocabulary: {set_domain_content, C}, {mark_shell, Sign} (four locked
%%     signs), advance_cape, {enrich_surface, M}. It imports NO pure-kernel
%%     internals and modifies NO pure module. cube_geometry / le_tim /
%%     le_shells / le_surface / le_itr are consulted read-only, exactly as
%%     the Atlas layer already does.
%%   * The router never rewrites a packet. Planning is a pure function of
%%     (validated packet, target TIMs, options); the packet itself is only
%%     hashed and logged.
%%   * Identical-element transmission (Axiom 6): the element atom in every
%%     issued event is the element atom in the packet. No conversion.
%%   * No continuous magnitudes become load-bearing: the only continuous
%%     values ever forwarded are the optional Finding-E surface metrics,
%%     delivered via {enrich_surface, M} which no pure rule reads and which
%%     pure_projection excludes by construction.
%%   * Route / polarity / origin travel only as intention metadata on the
%%     pure transition (annotation; pure geometry does not consume them).
%%   * Ascending only. Layers preserved without collapse.
%%
%% Interpretive realizations (flagged, VERIFICATION_NEEDED style):
%%   (a) §5.2 Benefit-spirit landing — "deliver the transmitted elements
%%       into the receiver's Super-Id positions (suggestive/activating) for
%%       those elements" is realized residual-honestly as: element E lands
%%       at position_of(Receiver, E); when that locked position is 5 or 6
%%       the landing is a super_id landing (Benefit reception), otherwise
%%       it falls back to a content_true landing at the same locked
%%       position. Forcing E into a position it does not occupy would
%%       rewrite the Model A stack — forbidden — so preference operates
%%       through landing annotation and target selection, never through
%%       stack rewriting.
%%   (b) §4 content-driven targeting — every stack contains all eight
%%       elements, so bare containment is vacuous. Realized as: an agent
%%       matches when at least one active element sits in a VALUED position
%%       (1,2,5,6) of its stack; when social_request_flag = true and any
%%       agent has a Super-Id (5/6) hit, selection narrows to those agents
%%       ("valued Super-Id preferred").
-module(le_router).
-behaviour(gen_server).
-include("living_engine.hrl").

-export([start_link/0, start_link/1,
         register_agent/3, agents/1,
         inject/2, inject/3,
         injection_log/1, stop/1]).
-export([plan/3, select_targets/3, landing/3, events_for/2, packet_hash/1]).
-export([init/1, handle_call/3, handle_cast/2]).

-define(SUPER_ID, [5, 6]).
-define(VALUED,   [1, 2, 5, 6]).

%% ======================================================================
%% API
%% ======================================================================

start_link() -> start_link(#{}).
start_link(Opts) -> gen_server:start_link(?MODULE, Opts, []).

%% Register a Living Knot. TIM is read from the agent's own pure view —
%% the router asserts nothing about identity, it only observes it.
register_agent(Router, Name, Pid) ->
    gen_server:call(Router, {register_agent, Name, Pid}).

agents(Router) -> gen_server:call(Router, agents).

%% inject(Router, Packet)        — defaults: broadcast targeting,
%%                                 content_true policy, mild demand.
%% inject(Router, Packet, Opts)  — Opts is a map:
%%   targeting => explicit | content_driven | broadcast          (§4)
%%   targets   => [AgentName]        (required for explicit)
%%   policy    => content_true | content_true_and_super_id       (§5)
%%                (super_id preference applies only when
%%                 social_request_flag = true — §5.2)
%%   demand    => mild | severe      (discrete — §7)
%%   surface   => map() | undefined  (Finding-E metrics; optional,
%%                                    non-load-bearing — §6 row 4)
inject(Router, Packet) -> inject(Router, Packet, #{}).
inject(Router, Packet, Opts) ->
    gen_server:call(Router, {inject, Packet, Opts}, infinity).

%% §8 — every injection's causal trace, newest last.
injection_log(Router) -> gen_server:call(Router, injection_log).

stop(Router) -> gen_server:call(Router, stop).

%% ======================================================================
%% Pure planning layer (exported for tests; no process state, no packet
%% rewriting, no pure-kernel mutation)
%% ======================================================================

%% §4 — Targeting. Returns the selected [{Name, TIM}].
select_targets(#{targeting := explicit, targets := Names}, Agents, _Packet) ->
    [{N, maps:get(tim, maps:get(N, Agents))} || N <- Names,
                                                maps:is_key(N, Agents)];
select_targets(#{targeting := explicit}, _Agents, _Packet) ->
    [];   %% explicit mode without designated targets: inject nowhere
select_targets(#{targeting := broadcast}, Agents, _Packet) ->
    [{N, maps:get(tim, A)} || {N, A} <- lists:sort(maps:to_list(Agents))];
select_targets(#{targeting := content_driven}, Agents, Packet) ->
    Els = active_elements(Packet),
    Social = maps:get(social_request_flag, Packet, false),
    All = [{N, maps:get(tim, A)} || {N, A} <- lists:sort(maps:to_list(Agents))],
    Valued = [NT || {_, TIM} = NT <- All, hits(TIM, Els, ?VALUED)],
    SuperId = [NT || {_, TIM} = NT <- Valued, hits(TIM, Els, ?SUPER_ID)],
    case {Social, SuperId} of
        {true, [_ | _]} -> SuperId;   %% valued Super-Id preferred (§4)
        _               -> Valued
    end.

hits(TIM, Els, Positions) ->
    lists:any(fun(E) -> lists:member(le_tim:position_of(TIM, E), Positions) end,
              Els).

active_elements(Packet) ->
    lists:usort([maps:get(element, Pr)
                 || Pr <- maps:get(active_primitives, Packet, [])]).

%% §5 — Landing of one identical element into one receiver stack.
%% The landing position is ALWAYS the element's locked position in the
%% receiver's Model A stack (Axiom 6 + no stack rewriting); the mode
%% records whether it constitutes a Benefit-spirit Super-Id reception.
landing(TIM, Element, Policy) ->
    Pos = le_tim:position_of(TIM, Element),
    Access = cube_geometry:access(Pos),
    Mode = case Policy =:= content_true_and_super_id
                andalso lists:member(Pos, ?SUPER_ID) of
               true  -> super_id;      %% §5.2 Benefit-spirit reception
               false -> content_true   %% §5.1 default
           end,
    #{element => Element, position => Pos, mode => Mode, access => Access}.

%% Full per-target plan. Pure function of (Packet, TIM, Opts+CurrentDomain).
%% CurrentDomain is the target's current pure domain_content (read-only
%% observation) so successive injections merge instead of clobbering.
plan(Packet, {Name, TIM}, #{policy := Policy0, demand := Demand,
                            surface := Surface, current_domain := Dom0}) ->
    Social = maps:get(social_request_flag, Packet, false),
    %% Super-Id preference is lawful ONLY under a social request (§5.2).
    Policy = case {Policy0, Social} of
                 {content_true_and_super_id, true} -> content_true_and_super_id;
                 _                                 -> content_true
             end,
    Prims = maps:get(active_primitives, Packet, []),
    Landings = [landing(TIM, maps:get(element, Pr), Policy) || Pr <- Prims],
    #{target => Name, tim => TIM, policy => Policy, demand => Demand,
      landings => Landings,
      events => events_for(#{packet => Packet, landings => Landings,
                             demand => Demand, surface => Surface,
                             current_domain => Dom0}, TIM)}.

%% §6 — Mapping to pure Stage-1 events, in a deterministic order:
%%   1. one {set_domain_content, Merged} per active primitive
%%      (residual-#1 domain pair of the identical element),
%%   2. {mark_shell, Sign} for each locked residual sign present,
%%      BEFORE any CAPE advance, so the raise-iff-zero-residual-Shell
%%      rule in le_cape:advance/1 sees them (§7: severe demand makes
%%      residual Shells more likely to block raising),
%%   3. advance_cape iff social_request_flag or Demand = severe,
%%   4. optional {enrich_surface, M} iff Fi is active, a surface map is
%%      supplied, and it is Finding-E valid — never load-bearing.
events_for(#{packet := Packet, landings := Landings, demand := Demand,
             surface := Surface, current_domain := Dom0}, _TIM) ->
    {DomainEvents, _} =
        lists:mapfoldl(
          fun(#{element := E, position := Pos, mode := Mode}, DomAcc) ->
                  Pair = le_domain_pairs:element_pair(E),
                  Dom1 = lists:foldl(
                           fun(D, Acc) ->
                                   Prev = maps:get(D, Acc, []),
                                   Entry = {E, Pos, Mode},
                                   Acc#{D => lists:usort([Entry | Prev])}
                           end, DomAcc, Pair),
                  true = le_domain_pairs:valid_domain_content(Dom1),
                  {{set_domain_content, Dom1}, Dom1}
          end, Dom0, Landings),
    Signs = maps:get(residual_signs,
                     maps:get(conductivity, Packet, #{}), []),
    ShellEvents = [{mark_shell, S} || S <- Signs],
    Social = maps:get(social_request_flag, Packet, false),
    CapeEvents = case Social orelse Demand =:= severe of
                     true  -> [advance_cape];
                     false -> []
                 end,
    FiActive = lists:any(fun(#{element := E}) -> E =:= fi end, Landings),
    SurfaceEvents =
        case FiActive andalso Surface =/= undefined
                 andalso le_surface:valid(Surface) of
            true  -> [{enrich_surface, Surface}];
            false -> []
        end,
    DomainEvents ++ ShellEvents ++ CapeEvents ++ SurfaceEvents.

%% §8 — packet hash for the causal trace (packet is logged by hash; the
%% router never rewrites it).
packet_hash(Packet) ->
    Bin = crypto:hash(sha256, term_to_binary(Packet)),
    binary:encode_hex(Bin).

%% ======================================================================
%% gen_server
%% ======================================================================

init(_Opts) ->
    {ok, #{agents => #{}, log => [], seq => 0}}.

handle_call({register_agent, Name, Pid}, _From, #{agents := Ags} = St) ->
    #{rotation := TIM} = living_agent:pure_view(Pid),
    {reply, {ok, TIM},
     St#{agents := Ags#{Name => #{pid => Pid, tim => TIM}}}};

handle_call(agents, _From, #{agents := Ags} = St) ->
    {reply, Ags, St};

handle_call({inject, Packet, Opts}, _From,
            #{agents := Ags, log := Log, seq := Seq} = St) ->
    %% Defensive re-validation: never trust an unvalidated packet (§3).
    case le_packet_gate:validate(Packet) of
        {reject, Reasons} ->
            Entry = #{seq => Seq + 1, packet_hash => packet_hash(Packet),
                      outcome => rejected, reasons => Reasons},
            {reply, {reject, Reasons},
             St#{log := Log ++ [Entry], seq := Seq + 1}};
        {ok, _} ->
            Targeting = maps:merge(#{targeting => broadcast}, Opts),
            Targets = select_targets(Targeting, Ags, Packet),
            Demand  = maps:get(demand, Opts, mild),
            Policy  = maps:get(policy, Opts, content_true),
            Surface = maps:get(surface, Opts, undefined),
            Results =
                [inject_one(Packet, T, Ags,
                            #{policy => Policy, demand => Demand,
                              surface => Surface})
                 || T <- Targets],
            Entry = #{seq => Seq + 1,
                      packet_hash => packet_hash(Packet),
                      outcome => injected,
                      targeting => maps:get(targeting, Targeting),
                      demand => Demand,
                      targets => [N || {N, _} <- Targets],
                      per_target => Results},
            {reply, {ok, Entry},
             St#{log := Log ++ [Entry], seq := Seq + 1}}
    end;

handle_call(injection_log, _From, #{log := Log} = St) ->
    {reply, Log, St};

handle_call(stop, _From, St) ->
    {stop, normal, ok, St}.

handle_cast(_Msg, St) -> {noreply, St}.

%% ---- one target: plan, issue pure events, observe, trace (§8) ----
inject_one(Packet, {Name, TIM} = Target, Ags, Opts) ->
    Pid = maps:get(pid, maps:get(Name, Ags)),
    %% read-only observation of the target's current pure domain content
    #{domain_content := Dom0} = living_agent:pure_view(Pid),
    Plan = plan(Packet, Target, Opts#{current_domain => Dom0}),
    %% §6 last row: route / polarity / origin ride ONLY as intention
    %% metadata (annotation). Pure geometry does not consume them.
    Intention = #{source => funnel_packet,
                  packet_hash => packet_hash(Packet),
                  route => maps:get(route, Packet),
                  polarity => maps:get(polarity, Packet),
                  origin => maps:get(origin, Packet),
                  demand => maps:get(demand, Plan),
                  policy => maps:get(policy, Plan)},
    Projections =
        [begin {ok, Proj} = living_agent:transition(Pid, Intention, Ev), Proj end
         || Ev <- maps:get(events, Plan)],
    Final = case Projections of
                [] -> maps:with([rotation, cape_phase, shell_signs,
                                 altitude, domain_content],
                                living_agent:pure_view(Pid));
                _  -> lists:last(Projections)
            end,
    #{target => Name, tim => TIM,
      landings => maps:get(landings, Plan),
      pure_events_issued => maps:get(events, Plan),
      surface_enrichment =>
          [M || {enrich_surface, M} <- maps:get(events, Plan)],
      resulting_pure_projection => Final}.
