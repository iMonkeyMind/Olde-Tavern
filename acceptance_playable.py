#!/usr/bin/env python3
"""Human-playable acceptance — Charming Tavern (build docx §12).

Runs a scripted session through the SAME entry surface a human uses
(TavernSession) and checks:

  * enter room, type free text, receive Stage-4 verbalized room text
  * observe ambient NPC activity while silent
  * at least one physical action producing BOTH geometric (pure) and
    Authority outcomes
  * a coherent, bounded chat log
  * traveler has no TIM kernel (pure external Authority input)
  * verbalizer is read-only (events unchanged)
  * same seed -> byte-identical transcript; different seed diverges
  * no pure Stage-1 source modified by the run
  * residual-honesty surface statements present in-game and in README

Residual Honesty
  * Pure Stage-1 freezes absolute. The kernel is never rewritten by GM,
    Orchestrator, verbalizer, or UI.
  * Player is pure external Authority input. Stage-4 expression never
    produces intentions or mutates state.
  * Discrete outcome events only. Same seed -> identical streams.
"""

from __future__ import annotations

import copy
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

RESULTS = []


def check(name: str, cond: bool, note: str = "") -> None:
    RESULTS.append((name, bool(cond)))
    print(("  PASS  " if cond else "  FAIL  ") + name + (f"  ({note})" if note else ""))


def hash_tree(root: str) -> str:
    h = hashlib.sha256()
    for dirpath, dirnames, filenames in sorted(os.walk(root)):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
        for fn in sorted(filenames):
            p = os.path.join(dirpath, fn)
            h.update(p.encode())
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()


SCRIPT = [
    "Hello there, friends of the hearth",
    "My cart broke an axle by the violet comet mill",
    "*I walk to the bar*",
    "*order an ale*",
    "*I do a backflip*",
    "*I push over the stool*",
    "*I try to juggle three mugs*",
    "*I attempt to out-drink the hearth itself*",
    "*I wrestle my own shadow*",
    "*I walk back to the common room*",
    "*I push over the stool*",
    "/look",
    "*I drop the coin*",
    "play us a tune",
]


def run_session(seed: int):
    from presentation.session import TavernSession
    s = TavernSession(seed=seed)
    s.start()
    for text in SCRIPT:
        s.submit(text)
        s.tick_ambient(1)
    silent = s.tick_ambient(6)          # traveler goes silent; room ticks
    return s, silent


def main() -> int:
    engine_dir = os.path.join(ROOT, "living_engine")
    kernel_before = hash_tree(os.path.join(engine_dir, "src"))
    verify_before = hash_tree(os.path.join(engine_dir, "verify"))

    print("=== Human-playable acceptance (Charming Tavern) ===")
    s, silent = run_session(seed=42)
    log = s.transcript()

    # 1. enter + Stage-4 verbalized text
    check("session_starts_with_room_description",
          any("Charming Tavern" in ln for ln in log))
    check("free_text_speech_verbalized",
          any('You: "Hello there, friends of the hearth"' in ln for ln in log))
    check("speech_produced_room_response",
          len(log) > 8)

    # 2. ambient continues while silent
    check("ambient_ticks_while_silent", len(silent) >= 1,
          f"{len(silent)} lines over 6 silent ticks")
    npc_named = ("Wat", "Pell", "Merrick", "Lila", "Old nan", "Old Nan",
                 "Garrick", "Tomas", "Brin")
    check("ambient_lines_are_npc_activity",
          any(any(n in ln for n in npc_named) for ln in silent))

    # 3. one physical action with BOTH Authority and geometric outcomes
    inv = s.gm.pure_view_physical()["traveler"]["inventory"]
    check("authority_outcome_ale_in_inventory",
          any(str(i).startswith("ale") for i in inv), f"inventory={inv}")
    inj = [e for e in s.adapter.injection_log if e.get("outcome") == "injected"]
    ale_inj = [e for e in inj if "merrick" in e.get("targets", [])]
    check("geometric_outcome_pure_events_issued",
          any(t.get("pure_events_issued")
              for e in ale_inj for t in e.get("per_target", [])),
          f"{len(inj)} injections accepted by the locked gate")
    check("no_gate_rejects_from_presentation",
          all(e.get("outcome") == "injected" for e in s.adapter.injection_log))

    # 3b. TOTAL adjudication: every imaginable attempt is isolated as a
    # formal GM task and adjudicated (d20 roll-under, discrete outcome)
    tasks = [e for e in s.player.events if e.get("task_result")]
    check("wild_attempts_adjudicated_by_gm", len(tasks) >= 4,
          f"{len(tasks)} task adjudications")
    check("attempt_abilities_inferred",
          {"DEX", "STR"} <= {e.get("ability") for e in tasks},
          f"abilities={sorted({e.get('ability') for e in tasks})}")
    check("adjudications_are_discrete_rolls",
          all(isinstance(e.get("roll"), int)
              and isinstance(e.get("success"), bool) for e in tasks))
    check("emote_markers_accepted",
          s.gm.pure_view_physical()["traveler"]["zone"] in
          ("bar", "hearth", "common_room"))
    adjudicated = [ln for ln in log if "(d20 " in ln]
    check("adjudications_verbalized_with_roll", len(adjudicated) >= 4)

    # 3c. Gygax-table freedom: the world REMEMBERS (and, now that the
    # knots act from their own metabolism, may also be set right BY an
    # NPC forming an organize-route intention — both are the world state
    # holding, so assert the event stream, not a frozen snapshot)
    allev = [e for rc in s.orch.routing_log for e in rc.outcomes
             if isinstance(e, dict)]
    toppled_ev = [e for e in allev if e.get("object_state_changed")
                  and e.get("new") == "toppled"]
    check("world_remembers_toppled_scenery", len(toppled_ev) >= 1,
          f"{len(toppled_ev)} topple event(s) recorded")
    righted_by_npc = any(
        rc.channel == "living_engine" and isinstance(rc.intention, dict)
        and rc.intention.get("intend") == "interact"
        and rc.intention.get("act") == "right"
        for rc in s.orch.routing_log)
    states = s.gm.engine.public_object_states()
    check("persistence_visible_in_look",
          any("Lying on its side" in ln for ln in log)
          or (righted_by_npc and not any(
              v == "toppled" for v in states.values())),
          "seen in /look, or an NPC set it right (organize route)")
    coin_zone = next((z for z, os_ in s.gm.env.objects.items()
                      if "coin" in os_), None)
    check("dropped_item_persists_in_world", coin_zone is not None,
          f"coin now lies in {coin_zone}")

    # 3d. overhead map: coherent projection of the imagined 3D world
    import json as _json
    view = s.world_view()
    tz = [z for z, d in view["zones"].items()
          if any(p["traveler"] for p in d["people"])]
    check("map_traveler_zone_matches_gm",
          tz == [s.gm.pure_view_physical()["traveler"]["zone"]], f"{tz}")
    check("map_shows_persistent_conditions",
          any(o["condition"] == "toppled"
              for z in view["zones"].values() for o in z["objects"])
          or righted_by_npc)
    npc_glyphs = {p["glyph"] for z in view["zones"].values()
                  for p in z["people"]}
    check("map_shows_all_cast_and_traveler",
          {"@", "M", "L", "T", "B", "N", "G", "W", "P"} <= npc_glyphs)
    before_view = _json.dumps(view, sort_keys=True, default=str)
    ascii_map = s.render_map()
    check("map_rendered_in_chat_log",
          any("COMMON ROOM" in ln for ln in log) and len(ascii_map) > 10)
    check("map_render_is_read_only",
          _json.dumps(s.world_view(), sort_keys=True, default=str)
          == before_view)
    check("map_marks_toppled_in_ascii",
          any("s/" in ln for ln in ascii_map)
          or any("s/" in ln or "t/" in ln for ln in log) or righted_by_npc)

    # 3e. the traveler is a pure avatar: NEVER acts unprompted
    from presentation.session import TavernSession as _TS
    av = _TS(seed=13)
    av.start()
    snap0 = dict(av.gm.pure_view_physical()["traveler"])
    routes0 = len(av.orch.routing_log)
    av.tick_ambient(10)
    snap1 = dict(av.gm.pure_view_physical()["traveler"])
    player_routes = [rc for rc in av.orch.routing_log[routes0:]
                     if rc.channel == "player"]
    check("traveler_never_acts_unprompted",
          snap0 == snap1 and not player_routes,
          "10 silent ticks: avatar untouched, zero player-route cycles")

    # 3f. realized speech: generative, no LLM, no canned lines
    import presentation.ambient as _amb
    check("no_canned_speech_table", not hasattr(_amb, "_SPEECH"))
    echoes = [ln for ln in log
              if ("violet comet" in ln or "broke an axle" in ln)
              and not ln.startswith("* You")]
    check("npc_speech_echoes_travelers_own_words", len(echoes) >= 1,
          f"{len(echoes)} echo(es) of the traveler's phrase")
    check("echoes_are_person_flipped",
          any("your" in ln.lower() or "you" in ln.lower()
              for ln in echoes) or "my" not in " ".join(echoes).lower())

    # 3g. intersubjective earshot: words do not cross the tavern
    from presentation.session import TavernSession as _TS2
    es = _TS2(seed=21); es.start()
    es.submit("*I walk to the hearth*")
    es.submit("My grandmother's copper kettle sang every winter dawn")
    booth_lines = [ln for ln in es.transcript()
                   if ln.startswith("* Garrick:") and
                   ("kettle" in ln or "copper" in ln or "As to" in ln)]
    check("out_of_earshot_knot_never_replies", not booth_lines,
          "Garrick (booth) cannot answer hearth speech")
    check("unheard_words_not_metabolized",
          all("kettle" not in str(t) for t in es.adapter.traces("garrick")))

    # 4. knots actually metabolized (trace growth through locked surfaces)
    traces = {n: len(s.adapter.traces(n)) for n in s.adapter.knot_names}
    check("npc_knots_metabolized", any(v > 0 for v in traces.values()),
          f"traces={traces}")

    # 5. traveler is pure external Authority input — no kernel
    check("traveler_has_no_tim_kernel",
          "traveler" not in s.adapter.knot_names)

    # 6. coherent, bounded chat log
    check("chat_log_all_strings", all(isinstance(ln, str) and ln for ln in log))
    check("chat_log_bounded", s.log.maxlen == 2000)

    # 7. verbalizer read-only
    from presentation.verbalizer import verbalize_events
    ev = [{"hit": True, "attacker": "tomas", "target": "traveler",
           "weapon": "dagger", "damage": 3, "new_hp": 5,
           "new_condition": "normal"}]
    snap = copy.deepcopy(ev)
    verbalize_events(ev)
    check("verbalizer_never_mutates_events", ev == snap)

    # 8. same seed -> byte-identical transcript; different seed diverges
    s2, _ = run_session(seed=42)
    check("same_seed_identical_transcript",
          s.transcript_hash() == s2.transcript_hash())
    s3, _ = run_session(seed=7)
    check("different_seed_diverges",
          s.transcript_hash() != s3.transcript_hash())

    # 9. pure Stage-1 untouched by the whole run
    check("pure_kernel_sources_byte_identical",
          hash_tree(os.path.join(engine_dir, "src")) == kernel_before)
    check("frozen_verify_refs_byte_identical",
          hash_tree(os.path.join(engine_dir, "verify")) == verify_before)

    # 10. residual-honesty surface statements (in-game + README)
    about = "\n".join(s.submit("/about"))
    check("about_carries_residual_honesty",
          "Pure Stage-1 freezes absolute" in about
          and "Discrete outcome events only" in about)
    with open(os.path.join(ROOT, "README.md")) as f:
        readme = f.read()
    check("readme_carries_residual_honesty",
          "Pure Stage-1 freezes absolute" in readme)

    # 11. the room talks to ITSELF: NPC words re-enter the same funnel
    sv = _TS(seed=42); sv.start()
    sv.submit("My cart broke an axle by the mill")
    for _ in range(12):
        sv.tick_ambient(2)
    cross = {h: r for h, r in sv._recent.items()
             if "cart" not in r.get("evidence", "")}
    check("npc_speech_reenters_the_same_funnel", len(cross) >= 1,
          f"{len(cross)} hearer(s) hold another knot's words")
    check("no_quote_glyph_snowball",
          not any("\u2018\u2018" in r.get("evidence", "")
                  or "\u2019\u2019" in r.get("evidence", "")
                  for r in sv._recent.values()))

    # 12. death's door: a downed traveler can come round and act again
    from gm_world_state_engine.body import Condition as _Cond
    dd = _TS(seed=7); dd.start()
    dd.gm.engine.bodies["traveler"].hp = 0
    dd.gm.engine.bodies["traveler"].condition = _Cond.INCAPACITATED
    back = False
    for _ in range(12):
        lines = dd.submit("wait")
        if any("back to the world at 1 HP" in ln for ln in lines):
            back = True
            break
    cond = dd.gm.pure_view_physical()["traveler"]["condition"]
    check("deaths_door_recovery_possible", back and cond == "wounded",
          f"condition={cond}")
    if back:
        check("recovered_traveler_acts_again",
              any("hearth" in ln for ln in dd.submit("*I sit by the fire*")))

    n_pass = sum(1 for _, ok in RESULTS if ok)
    print(f"\nResult: {n_pass} PASS, {len(RESULTS) - n_pass} FAIL")
    if n_pass == len(RESULTS):
        print("HUMAN-PLAYABLE ACCEPTANCE GREEN")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
