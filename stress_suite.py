"""Stress suite for the Living Worlds tavern slice.

Sections:
  A. Malformed-intention fuzz (10k mutations) against RealGM.resolve
  B. Determinism under load: 10k seeded intentions, twin engines
  C. Invariant checking under 20k chaotic-but-valid intentions
  D. Soak: 100k resolutions — timing + event_log growth
Exit code 0 iff no section reports failures.
"""
import json
import os
import random
import string
import sys
import time
import tracemalloc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from real_gm_adapter import RealGM

FAIL = []


def report(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    if not ok:
        FAIL.append((name, detail))


def fresh_gm(seed=42):
    gm = RealGM(seed=seed)
    gm.build_default_roster()
    return gm


AGENTS = ["barkeeper", "bard", "tense_stranger", "regular_1", "regular_2", "traveler"]
ZONES = ["bar", "hearth", "common_room", "private_booth", "door_exterior", "cellar"]
ITEMS = ["mug", "dagger", "coin", "key", "chair_1", "ghost_item"]
DOORS = ["front_door", "cellar_door", "booth_curtain", "no_such_door"]
KINDS = ["attack", "move", "take", "open_door", "force_door", "speak", "task",
         "save", "authority_act"]

# ---------------------------------------------------------------- A. fuzz
def weird_values(rng):
    yield None
    yield ""
    yield 0
    yield -1
    yield 10**100
    yield 3.14159
    yield float("nan")
    yield float("inf")
    yield True
    yield []
    yield {}
    yield ["a", "b"]          # unhashable if used as agent key
    yield {"nested": {"deep": [1, 2]}}
    yield "x" * 100_000       # 100KB string
    yield "\x00\x01\x02"
    yield "🍺" * 500
    yield "'; DROP TABLE bodies; --"
    yield "../../etc/passwd"
    yield "__class__"
    yield object()
    yield b"bytes"
    yield ("tuple",)
    yield frozenset({"f"})
    yield rng.choice(AGENTS)  # occasionally valid, to reach deeper code


def fuzz_section():
    rng = random.Random(1337)
    gm = fresh_gm()
    exceptions = {}
    n = 0
    weird = list(weird_values(rng))
    fields = ["agent", "intend", "target", "weapon", "to_zone", "item", "from",
              "door", "content", "ability", "category", "act", "rule", "key",
              "value", "level"]
    t0 = time.time()
    for i in range(10_000):
        it = {}
        # random shape: 0-6 fields, values drawn from weird pool or plausible
        for _ in range(rng.randint(0, 6)):
            f = rng.choice(fields)
            r = rng.random()
            if r < 0.5:
                it[f] = rng.choice(weird)
            elif f == "agent":
                it[f] = rng.choice(AGENTS)
            elif f == "intend":
                it[f] = rng.choice(KINDS)
            else:
                it[f] = rng.choice(AGENTS + ZONES + ITEMS + DOORS)
        # 30% of the time force a valid agent+intend so gates/resolvers get hit
        if rng.random() < 0.3:
            it["agent"] = rng.choice(AGENTS)
            it["intend"] = rng.choice(KINDS)
        n += 1
        try:
            evs = gm.resolve(it)
            assert isinstance(evs, list), "resolve returned non-list"
            for e in evs:
                assert isinstance(e, dict), "event not a dict"
                json.dumps(e, default=str)  # events must be serializable-ish
        except Exception as ex:
            key = f"{type(ex).__name__}: {str(ex)[:90]}"
            exceptions.setdefault(key, []).append(dict(it) if all(
                isinstance(k, str) for k in it) else "unprintable")
    dt = time.time() - t0
    report("fuzz_10k_no_exceptions", not exceptions,
           f"({n} mutations, {dt:.1f}s)" if not exceptions else "")
    for key, examples in sorted(exceptions.items()):
        ex0 = examples[0]
        try:
            ex_s = json.dumps(ex0, default=repr)[:200]
        except Exception:
            ex_s = repr(ex0)[:200]
        print(f"        {len(examples):5d}x  {key}")
        print(f"               e.g. {ex_s}")

    # non-dict payloads (outside the documented contract, but adapters may pass them)
    crashes = []
    for payload in [None, [], "attack", 42, {"agent"}, b"x"]:
        try:
            gm.resolve(payload)
        except Exception as ex:
            crashes.append(f"{type(payload).__name__}→{type(ex).__name__}")
    report("non_dict_payloads_handled", not crashes,
           "" if not crashes else "; ".join(crashes))


# ------------------------------------------------- B. determinism under load
LOAD_KINDS = list(KINDS)  # task fixed — back in the load mix


def deterministic_intentions(seed, n):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        k = rng.choice(LOAD_KINDS)
        it = {"agent": rng.choice(AGENTS), "intend": k}
        if k == "attack":
            it["target"] = rng.choice(AGENTS)
            it["weapon"] = rng.choice(["dagger", "mug", None])
        elif k == "move":
            it["to_zone"] = rng.choice(ZONES)
        elif k == "take":
            it["item"] = rng.choice(ITEMS)
            it["from"] = rng.choice(ZONES + AGENTS)
        elif k in ("open_door", "force_door"):
            it["door"] = rng.choice(DOORS)
        elif k == "speak":
            it["content"] = "hail"
        elif k == "task":
            it["ability"] = rng.choice(["str", "dex", "wis"])
        elif k == "save":
            it["category"] = rng.choice(["poison", "wands", "death_ray"])
        elif k == "authority_act":
            it["act"] = rng.choice(["demand_order", "bar", "expel", "call_watch"])
            it["target"] = rng.choice(AGENTS)
        out.append(it)
    return out


def snapshot_state(gm):
    snap = {}
    for aid, b in gm.engine.bodies.items():
        snap[aid] = (b.hp, b.max_hp, b.zone, tuple(sorted(b.inventory)),
                     b.condition.value)
    lore = {k: (tuple(v) if isinstance(v, list) else v)
            for k, v in gm.engine.its.lore_facts.items()}
    return snap, lore


def determinism_section():
    its = deterministic_intentions(999, 10_000)
    streams, finals = [], []
    for run in range(2):
        gm = fresh_gm(seed=42)
        stream = []
        for it in its:
            stream.append(json.dumps(gm.resolve(dict(it)), sort_keys=True,
                                     default=str))
        streams.append(stream)
        finals.append(snapshot_state(gm))
    same_stream = streams[0] == streams[1]
    report("same_seed_identical_10k_event_stream", same_stream,
           "" if same_stream else next(
               f"first divergence at intention #{i}"
               for i in range(len(its)) if streams[0][i] != streams[1][i]))
    report("same_seed_identical_final_state", finals[0] == finals[1])

    gm3 = fresh_gm(seed=7)
    s3 = [json.dumps(gm3.resolve(dict(it)), sort_keys=True, default=str)
          for it in its]
    report("different_seed_diverges_under_load", s3 != streams[0])


# ------------------------------------------------- C. invariants under chaos
def invariants_section():
    rng = random.Random(2025)
    gm = fresh_gm()
    its_list = deterministic_intentions(2025, 20_000)
    violations = {}

    def viol(name, detail):
        violations.setdefault(name, []).append(detail)

    z = getattr(gm.env, "zones", None)
    valid_zones = set(z.keys()) if isinstance(z, dict) else (
        set(z) if isinstance(z, (list, set, tuple)) else None)

    def item_multiset(g):
        from collections import Counter
        c = Counter()
        for items in g.env.objects.values():
            c.update(items)
        for b in g.engine.bodies.values():
            c.update(b.inventory)
        return c

    initial_items = item_multiset(gm)
    for i, it in enumerate(its_list):
        evs = gm.resolve(it)
        for b in gm.engine.bodies.values():
            # hp floor is -10 by design (Body.apply_damage death's-door)
            if not (-10 <= b.hp <= b.max_hp):
                viol("hp_out_of_bounds", f"#{i} {b.agent_id} hp={b.hp}/{b.max_hp}")
            if valid_zones is not None and b.zone not in valid_zones:
                viol("body_in_unknown_zone", f"#{i} {b.agent_id} zone={b.zone}")
            if isinstance(b.hp, float) or isinstance(b.max_hp, float):
                viol("float_hp", f"#{i} {b.agent_id}")
        # dead agents must not produce successful actions
        body = gm.engine.bodies.get(it["agent"])
        if body is not None and body.condition.value == "dead":
            for e in evs:
                if any(k in e for k in ("attack_hit", "moved", "item_taken",
                                        "door_opened", "authority_exercised")):
                    viol("dead_agent_acted", f"#{i} {it['agent']} {e}")
        # lore facts must stay discrete: scalars or lists of scalars
        for k, v in gm.engine.its.lore_facts.items():
            ok = isinstance(v, (str, int, bool, type(None))) or (
                isinstance(v, list) and all(
                    isinstance(x, (str, int, bool)) for x in v))
            if not ok:
                viol("non_discrete_lore_fact", f"#{i} {k}={type(v).__name__}")
    final_items = item_multiset(gm)
    report("invariants_20k_chaos", not violations,
           f"(agents ended: " + ", ".join(
               f"{a}:{b.hp}hp/{b.condition.value}"
               for a, b in gm.engine.bodies.items()) + ")"
           if not violations else "")
    for name, items in violations.items():
        print(f"        {name}: {len(items)}x  e.g. {items[0]}")
    report("item_multiset_conserved", initial_items == final_items,
           "" if initial_items == final_items else
           f"delta={dict((initial_items - final_items) | (final_items - initial_items))}")


# ------------------------------------------- E. full-stack orchestrator soak
def fullstack_section():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    "orch_pkg"))
    from tavern_orchestrator.orchestrator import TavernOrchestrator
    from tavern_orchestrator.interfaces import TRAVELER_AGENT_ID

    class LESink:  # LivingEngine surface: (agent_id, events)
        def __init__(self):
            self.n = 0
        def receive_outcome_events(self, agent_id, events):
            self.n += len(events)

    class PlayerS:  # PlayerSink surface: (events)
        def __init__(self):
            self.n = 0
        def receive_outcome_events(self, events):
            self.n += len(events)

    gm = fresh_gm()
    le, player = LESink(), PlayerS()
    orch = TavernOrchestrator(living_engine=le, gm=gm, player=player)
    its_list = deterministic_intentions(31337, 10_000)
    errors = 0
    first_err = ""
    t0 = time.time()
    for i, it in enumerate(its_list):
        it = dict(it)
        try:
            if i % 3 == 0:
                it["agent"] = TRAVELER_AGENT_ID
                orch.route_player_intention(it)
            else:
                if it["agent"] == TRAVELER_AGENT_ID:
                    it["agent"] = "bard"
                orch.route_npc_intentions([it])
        except Exception as ex:
            errors += 1
            first_err = first_err or f"{type(ex).__name__}: {str(ex)[:80]}"
    dt = time.time() - t0
    report("fullstack_10k_mixed_routes", errors == 0,
           f"({dt:.1f}s, routing_log={len(orch.routing_log)}, "
           f"player_events={player.n}, le_events={le.n})"
           if errors == 0 else f"{errors} errors; first: {first_err}")


# ---------------------------------------------------------------- D. soak
def soak_section():
    gm = fresh_gm()
    its_list = deterministic_intentions(4242, 5_000)
    tracemalloc.start()
    t0 = time.time()
    N = 100_000
    for i in range(N):
        gm.resolve(dict(its_list[i % len(its_list)]))
    dt = time.time() - t0
    cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    log_len = len(gm.engine.event_log)
    rate = N / dt
    report("soak_100k_completed", True,
           f"({dt:.1f}s, {rate:,.0f} resolves/s, event_log={log_len:,} events, "
           f"peak_mem={peak/1e6:.0f}MB)")
    # unbounded log growth is a finding, not a failure — flag if >= N
    if log_len >= N:
        print(f"        NOTE: event_log grows without bound "
              f"({log_len:,} entries after {N:,} resolves) — long sessions "
              f"will exhaust memory; no truncation/rotation exists.")


if __name__ == "__main__":
    print("=== A. malformed-intention fuzz ===")
    fuzz_section()
    print("=== B. determinism under load ===")
    determinism_section()
    print("=== C. invariants under chaos ===")
    invariants_section()
    print("=== D. soak ===")
    soak_section()
    print("=== E. full-stack orchestrator soak ===")
    fullstack_section()
    print("=" * 50)
    print(f"{'STRESS GREEN' if not FAIL else f'{len(FAIL)} FAILURES'}")
    sys.exit(1 if FAIL else 0)
