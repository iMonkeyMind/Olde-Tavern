%% living_agent — Erlang/OTP process wrapping ONE pure Stage-1 agent.
%% The process holds the pure #state{} plus its trace log. The Atlas envelope
%% is computed on demand from emitted traces (never cached into pure state).
-module(living_agent).
-behaviour(gen_server).
-include("living_engine.hrl").
-export([start_link/1, start_link/2, transition/3, pure_view/1, envelope/1,
         express/2, trace_log/1, stop/1]).
-export([init/1, handle_call/3, handle_cast/2]).

start_link(TIM) -> start_link(TIM, undefined).
start_link(TIM, Surface) ->
    gen_server:start_link(?MODULE, {TIM, Surface}, []).

transition(Pid, Intention, Event) ->
    gen_server:call(Pid, {transition, Intention, Event}).
pure_view(Pid)  -> gen_server:call(Pid, pure_view).
envelope(Pid)   -> gen_server:call(Pid, envelope).
express(Pid, Intention) -> gen_server:call(Pid, {express, Intention}).
trace_log(Pid)  -> gen_server:call(Pid, trace_log).
stop(Pid)       -> gen_server:call(Pid, stop).

init({TIM, Surface}) ->
    {ok, #{state => le_state:new(TIM, Surface), traces => [], seq => 0}}.

handle_call({transition, Intention, Event}, _From,
            #{state := S, traces := Ts, seq := N} = W) ->
    {ok, S1, Trace} = le_transition:transition(S, Intention, Event, N + 1),
    {reply, {ok, le_state:pure_projection(S1)},
     W#{state := S1, traces := Ts ++ [Trace], seq := N + 1}};

handle_call(pure_view, _From, #{state := S} = W) ->
    {reply, le_observer:pure_view(S), W};

handle_call(envelope, _From, #{state := S} = W) ->
    {reply, le_observer:living_view(S), W};

handle_call({express, Intention}, _From, #{state := S} = W) ->
    Env = le_observer:living_view(S),
    Out = le_expression:render(Intention, Env),
    ok = le_expression:validate(Out, Env),
    %% pure state untouched by expression — W returned unchanged
    {reply, {ok, Out}, W};

handle_call(trace_log, _From, #{traces := Ts} = W) ->
    {reply, Ts, W};

handle_call(stop, _From, W) ->
    {stop, normal, ok, W}.

handle_cast(_Msg, W) -> {noreply, W}.
