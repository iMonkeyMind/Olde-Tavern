#!/usr/bin/env python3
"""End-to-end acceptance — Tavern vertical slice (v0.1).

ONE path, proven with guards on every layer boundary:

  Funnel Coordinate Packet -> Higher-Layer Router injection
    -> Living Engine pure metabolism -> adapter intention formation
      -> Orchestrator fan-out -> GM World State resolution
        -> outcome events back to Living Knots and Traveler.

Zero dependencies. Run:  python3 acceptance_e2e.py
Environment:  LIVING_ENGINE_DIR  (dir containing verify/living_engine_ref.py)
              ORCHESTRATOR_DIR   (dir containing tavern_orchestrator/ + tests/)
"""

from __future__ import annotations

import copy
import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- setup ----

def resolve_dirs():
    eng = os.environ.get("LIVING_ENGINE_DIR")
    orch = os.environ.get("ORCHESTRATOR_DIR")
    for c in (eng, os.path.join(HERE, "..", "living_engine", "living_engine")):
        if c and os.path.isfile(os.path.join(c, "verify",
                                             "living_engine_ref.py")):
            eng = os.path.abspath(c)
            break
    for c in (orch, os.path.join(HERE, "..", "orchestrator",
                                 "tavern_orchestrator")):
        if c and os.path.isfile(os.path.join(c, "tavern_orchestrator",
                                             "orchestrator.py")):
            orch = os.path.abspath(c)
            break
    if not (eng and orch):
        raise SystemExit("set LIVING_ENGINE_DIR and ORCHESTRATOR_DIR")
    return eng, orch


ENGINE_DIR, ORCH_DIR = resolve_dirs()
sys.path.insert(0, ORCH_DIR)   # tavern_orchestrator package + tests fakes
sys.path.insert(0, HERE)

import tavern_orchestrator  # noqa: E402
from tavern_orchestrator import (  # noqa: E402
    TRAVELER_AGENT_ID, OrchestratorContractError, TavernOrchestrator)
from tests.fakes import FakeGMWorldState, ListPlayerSink  # noqa: E402

from adapters import (  # noqa: E402
    AdapterContractError, LivingKnotsAdapter, WorldLoop, load_engine_modules)

# Frozen files guarded by hash across the whole run (pure Stage-1 + refs).
FROZEN_FILES = [
    os.path.join(ENGINE_DIR, "src", f) for f in (
        "cube_geometry.erl", "le_cape.erl", "le_shells.erl", "le_state.erl",
        "le_transition.erl", "le_tim.erl", "le_domain_pairs.erl")
] + [
    os.path.join(ENGINE_DIR, "include", "living_engine.hrl"),
    os.path.join(ENGINE_DIR, "verify", "living_engine_ref.py"),
    os.path.join(ENGINE_DIR, "verify", "le_router_ref.py"),
    os.path.join(ORCH_DIR, "tavern_orchestrator", "orchestrator.py"),
    os.path.join(ORCH_DIR, "tavern_orchestrator", "interfaces.py"),
]


def freeze_hashes():
    return {p: hashlib.sha256(open(p, "rb").read()).hexdigest()
            for p in FROZEN_FILES if os.path.isfile(p)}


def no_floats(v):
    if isinstance(v, float):
        return False
    if isinstance(v, dict):
        return all(no_floats(x) for x in v.values())
    if isinstance(v, (list, tuple, set)):
        return all(no_floats(x) for x in v)
    return True


# ------------------------------------------------------------- fixtures ----

def utterance_packet():
    """Validated Coordinate Packet (Funnel packaging is out of scope; this is
    the same locked shape the router's own suite consumes)."""
    return {"input_summary": "traveler asks the smith to hold the gate line",
            "active_primitives": [
                {"element": "se",
                 "evidence": "hold the gate line against the push",
                 "probe_match": "what can this presently impose or resist"},
                {"element": "fi",
                 "evidence": "asks the smith personally, as an ally",
                 "probe_match": "what coupling exists between these"}],
            "origin": {"perspective": "we", "club": "sf"},
            "polarity": "expenditure",
            "route": "mobilize",
            "conductivity": {"status": "shell_risk",
                             "residual_signs": ["forced_placement"]},
            "packaged_form": "mobilize embodied capacity through the ally bond",
            "social_request_flag": True,
            "confidence": "high"}


def clean_packet():
    p = utterance_packet()
    p["conductivity"] = {"status": "clean", "residual_signs": []}
    return p


SURFACE = {"p": 0.5, "d": 0.2, "kappa": 0.9, "style_pole": "negativist"}


def build(seed):
    le, rr = load_engine_modules(ENGINE_DIR)
    adapter = LivingKnotsAdapter(le, rr)
    adapter.register_knot("smith", "lsi")    # se at 2 (creative)
    adapter.register_knot("bard", "iee")     # fi at 2; se at 8
    adapter.register_knot("tinker", "ili")   # se 5 / fi 6 (Super-Id)
    gm = FakeGMWorldState(seed=seed)
    player = ListPlayerSink()
    orch = TavernOrchestrator(living_engine=adapter, gm=gm, player=player)
    return le, adapter, gm, player, orch, WorldLoop(adapter, orch)


def script(seed, surface=SURFACE):
    """The deterministic end-to-end story. Same seed => same everything."""
    le, adapter, gm, player, orch, world = build(seed)

    # 1. Traveler utterance -> Funnel packet -> Router -> Knot metabolism
    verdict, entry1 = world.step_traveler_utterance(
        utterance_packet(), targeting="broadcast",
        policy="content_true_and_super_id", demand="severe", surface=surface)

    # 2. Knots form intentions -> orchestrator -> GM -> outcomes fan back
    npc_events_1 = world.step_knots()

    # 3. Traveler physical action -> GM -> Player, consequences to Knots
    traveler_events = world.step_traveler_physical(
        {"agent": TRAVELER_AGENT_ID, "intend": "attack", "target": "smith"})

    # 4. Authority/world process resolves the smith's residual shell, then
    #    the CAPE cycle completes and the raise fires (ascending only).
    world.authority("smith", ["clear_shell", "forced_placement"],
                    note="shell resolved by world process")
    guard = 0
    while adapter.pure_view("smith")["altitude"] == 0:
        world.authority("smith", "advance_cape", note="cape cycle")
        guard += 1
        if guard > 8:                      # permanent: survives python -O
            raise RuntimeError("CAPE raise did not fire")

    # 5. Second, clean utterance: content-driven targeting with social
    #    request narrows to the Super-Id Knot (Benefit-spirit preference).
    verdict2, entry2 = world.step_traveler_utterance(
        clean_packet(), targeting="content_driven",
        policy="content_true_and_super_id", demand="mild")

    return {"le": le, "adapter": adapter, "player": player, "orch": orch,
            "world": world, "entry1": entry1, "entry2": entry2,
            "npc_events_1": npc_events_1, "traveler_events": traveler_events,
            "outcome_stream": orch.outcome_stream(),
            "projections": {n: adapter.pure_view(n)
                            for n in adapter.knot_names}}


# ----------------------------------------------------------------- tests ---

results = []


def T(name, cond):
    results.append((name, bool(cond)))


def run():
    hashes_before = freeze_hashes()

    # 0. Freeze guard: both frozen suites pass, unmodified, before wiring.
    for label, target in (("kernel+router", os.path.join(
            ENGINE_DIR, "verify", "le_router_ref.py")),
            ("orchestrator", os.path.join(ORCH_DIR, "tests",
                                          "run_tests.py"))):
        r = subprocess.run([sys.executable, target], capture_output=True,
                           cwd=os.path.dirname(target))
        T(f"freeze_guard_{label}_suite_passes", r.returncode == 0)

    run1 = script(seed=7)
    le, adapter, orch = run1["le"], run1["adapter"], run1["orch"]

    # 1. Injection: gate accepted; broadcast reached all three Knots; the
    #    identical elements landed (Axiom 6) at each TIM's locked positions.
    e1 = run1["entry1"]
    T("packet_injected_broadcast",
      e1["outcome"] == "injected"
      and sorted(e1["targets"]) == ["bard", "smith", "tinker"])
    T("axiom6_identical_elements_all_targets",
      all(sorted(x["element"] for x in pt["landings"]) == ["fi", "se"]
          for pt in e1["per_target"]))
    T("independent_metabolism_positions_differ",
      len({tuple((x["element"], x["position"]) for x in pt["landings"])
           for pt in e1["per_target"]}) == 3)
    T("residual_shell_blocks_raise_under_severe_demand",
      all(pt["resulting_pure_projection"]["altitude"] == 0
          and pt["resulting_pure_projection"]["shell_signs"]
          == ["forced_placement"] for pt in e1["per_target"]))

    # 2. Formation stayed inside Living-Engine data and the orchestrator
    #    forwarded it verbatim (its log copy equals what formation produced).
    formed = adapter.form_intentions()
    T("all_knots_formed_route_verb_intentions",
      [i["agent"] for i in formed] == ["bard", "smith", "tinker"]
      and all(i["intend"] == "mobilize" for i in formed))
    T("expressions_gated_by_envelope_validate",
      all(le.validate(i["expression"], adapter.envelope(i["agent"])) == "ok"
          for i in formed))
    logged = [c for c in orch.routing_log if c.channel == "living_engine"]
    T("orchestrator_forwarded_intentions_verbatim",
      [c.intention["agent"] for c in logged] == ["bard", "smith", "tinker"]
      and all(c.intention["intend"] == "mobilize" for c in logged))

    # 3. GM outcomes came back to each Knot as pure traces, UNCHANGED, via
    #    the noop metadata channel (pure geometry consumed nothing).
    for name in adapter.knot_names:
        gm_traces = [t for t in adapter.traces(name)
                     if t["intention"].get("source") == "gm_outcome"]
        T(f"gm_outcomes_reached_{name}_as_traces", len(gm_traces) >= 1)
        T(f"gm_outcomes_{name}_verbatim_and_inert",
          all((t["event"] == "noop" or t["intention"]["event"].get(
                  "authority_pure_event") is not None)
              and t["intention"]["event"].get("actor", name) in
              (name, TRAVELER_AGENT_ID)
              for t in gm_traces))
    npc_outcome = run1["npc_events_1"][0]
    receiver = npc_outcome["actor"]
    T("outcome_event_object_equality_into_trace",
      any(t["intention"]["event"] == dict(npc_outcome)
          for t in adapter.traces(receiver)
          if t["intention"].get("source") == "gm_outcome"))

    # 4. Traveler leg: player saw the traveler-concerning events; the smith
    #    (target of the attack) received the same events as Authority input.
    T("traveler_received_outcomes",
      len(run1["player"].received) >= 1
      and any(ev.get("actor") == TRAVELER_AGENT_ID
              for ev in run1["player"].received))
    T("traveler_action_consequences_reached_target_knot",
      any(t["intention"]["event"].get("target") == "smith"
          for t in adapter.traces("smith")
          if t["intention"].get("source") == "gm_outcome"))

    # 5. Ascending only: after the Authority cleared the shell, the CAPE
    #    raise fired; altitude is monotone non-decreasing over every trace.
    T("cape_raise_after_shell_cleared",
      run1["projections"]["smith"]["altitude"] == 1)
    T("ascending_only_all_knots_all_traces",
      all(t["after"]["altitude"] >= t["before"]["altitude"]
          for n in adapter.knot_names for t in adapter.traces(n)))

    # 6. Second injection: content-driven + social request narrowed to the
    #    Super-Id Knot only (Benefit-spirit preference, no stack rewrite).
    e2 = run1["entry2"]
    T("content_driven_super_id_preference_narrowed_to_tinker",
      e2["targets"] == ["tinker"]
      and all(x["mode"] == "super_id"
              for x in e2["per_target"][0]["landings"]))

    # 7. Reconstruction without router, adapter, orchestrator, or Atlas:
    #    replaying each Knot's pure events over a fresh kernel state gives a
    #    bit-identical projection (inspectable causal trace end to end).
    ok = True
    for name in adapter.knot_names:
        tim = adapter._router.agents[name]["tim"]
        events = [t["event"] for t in adapter.traces(name)]
        ok &= (le.pure_projection(le.replay(le.new(tim), events))
               == adapter.pure_view(name))
        ok &= (len(le.causal_chain(list(adapter.traces(name))))
               == len(events))
    T("reconstruction_bit_identical_without_any_higher_layer", ok)

    # 8. Purity: no floats anywhere in any pure projection; surface stayed
    #    non-load-bearing through the whole loop.
    T("pure_projections_float_free",
      all(no_floats(p) for p in run1["projections"].values()))
    no_surface_run = script(seed=7, surface=None)
    T("surface_never_load_bearing_end_to_end",
      no_surface_run["projections"] == run1["projections"])

    # 9. Determinism: same intentions + same GM seed => identical outcome
    #    stream, identical routing log shape, identical final projections.
    run2 = script(seed=7)
    T("same_seed_same_outcome_stream",
      run1["outcome_stream"] == run2["outcome_stream"])
    T("same_seed_same_final_pure_projections",
      run1["projections"] == run2["projections"])
    run3 = script(seed=8)
    T("different_seed_diverges",
      run1["outcome_stream"] != run3["outcome_stream"])

    # 10. Refuse, never repair — at every boundary.
    def refuses(fn):
        try:
            fn()
            return False
        except (AdapterContractError, OrchestratorContractError):
            return True
    T("adapter_refuses_unknown_knot",
      refuses(lambda: adapter.receive_outcome_events(
          "stranger", [{"type": "hit", "actor": "stranger"}])))
    T("adapter_refuses_unlocked_shell_sign_atomically",
      refuses(lambda: adapter.receive_outcome_events("smith", [
          {"type": "authority", "agent": "smith",
           "authority_pure_event": ["mark_shell", "prettified"]}]))
      and adapter.pure_view("smith")["shell_signs"] == [])
    T("adapter_refuses_content_events_on_authority_path",
      refuses(lambda: adapter.receive_outcome_events("smith", [
          {"type": "authority", "agent": "smith",
           "authority_pure_event": ["set_domain_content", {}]}])))
    T("orchestrator_refuses_malformed_intention",
      refuses(lambda: orch.route_npc_intentions([{"agent": "smith"}])))
    T("router_gate_rejects_and_logs_without_injection",
      adapter.inject_packet(dict(utterance_packet(), route="invented"))[0]
      == "reject"
      and adapter.injection_log[-1]["outcome"] == "rejected")

    # 11. Layer ownership: orchestrator still holds only 3 refs + log; the
    #     adapter holds only the router (Knots live there) + engine handles.
    T("orchestrator_owns_only_references_and_log",
      set(vars(orch)) == {"living_engine", "gm", "player", "_log"})
    T("adapter_owns_no_pure_state_of_its_own",
      set(vars(adapter)) == {"_le", "_router"})

    # 12. Log is copies: mutating a routed source event never changes the
    #     orchestrator log or the Knot's recorded trace.
    victim = run1["npc_events_1"][0]
    snapshot_log = copy.deepcopy(orch.outcome_stream())
    snapshot_tr = copy.deepcopy(adapter.traces(receiver))
    victim["type"] = "TAMPERED"
    T("logs_and_traces_immune_to_source_mutation",
      orch.outcome_stream() == snapshot_log
      and adapter.traces(receiver) == snapshot_tr)
    victim["type"] = "resolved"

    # 13. Freeze guard: every frozen file byte-identical after the run.
    T("frozen_files_byte_identical_after_run",
      freeze_hashes() == hashes_before)

    width = max(len(n) for n, _ in results)
    print("Tavern vertical slice — end-to-end acceptance")
    print("=" * (width + 6))
    for n, c in results:
        print(("PASS  " if c else "FAIL  ") + n.ljust(width))
    print("=" * (width + 6))
    passed = sum(c for _, c in results)
    print(f"{passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(run())
