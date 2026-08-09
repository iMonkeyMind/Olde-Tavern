"""Session — chat log + player session ownership (build docx §10).

Owns: the chat log (bounded), the player sink, and references to the four
locked layers. Owns NO pure state and NO GM state. Every effect flows
through a locked surface:

  free text  -> mapper Plan -> orchestrator.route_player_intention (GM)
                            -> Router.inject (pure, gated)
  ambient    -> orchestrator.route_npc_intentions / Router.inject /
                WorldLoop.authority (Authority sub-vocabulary)
  verbalizer -> read-only over the resulting discrete events

Pure Stage-1 freezes absolute. The traveler has no kernel. The chat log
stores copies of strings only and is bounded (no unbounded growth).
"""

from __future__ import annotations

import copy
import hashlib
import os
import sys
from collections import deque
from typing import Dict, List, Optional, Sequence

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "tavern_slice"),
          os.path.join(ROOT, "orch_pkg")):
    if p not in sys.path:
        sys.path.insert(0, p)

os.environ.setdefault("LIVING_ENGINE_DIR",
                      os.path.join(ROOT, "living_engine"))

from adapters import WorldLoop, load_engine_modules                      # noqa: E402
from threat_adapter import ThreatAwareAdapter                            # noqa: E402
from tavern_orchestrator import TavernOrchestrator, TRAVELER_AGENT_ID    # noqa: E402

import cast_and_initial_state as cast                                    # noqa: E402
from presentation.free_text_mapper import map_utterance, Plan            # noqa: E402
from presentation.combat_stimulus import (                                # noqa: E402
    is_combat_class, agents_concerned, aggressor_of)
from presentation.ambient import AmbientTicker                           # noqa: E402
from presentation import verbalizer as v4
from presentation import tavern_map                                      # noqa: E402
from presentation import realizer                                        # noqa: E402
from presentation.stage4_backend import make_backend                     # noqa: E402                                # noqa: E402

ABOUT = """Charming Tavern — Living Worlds playable vertical slice.

Residual Honesty
  * Pure Stage-1 freezes absolute. The kernel is never rewritten by GM,
    Orchestrator, verbalizer, or UI.
  * Player is pure external Authority input. Stage-4 expression never
    produces intentions or mutates state.
  * Discrete outcome events only. Same seed -> identical streams.
"""

HELP = """Plain text is SPEECH; *between asterisks* is ACTION.
  Speak: Hello there / Play us a tune, Brin / I am sorry, Merrick
  Act:   *I sit by the fire*  *order an ale*  *I attack Tomas*
  Both:  Round's on me! *I raise the mug*
Commands: /look /map /help /about /wait /quit"""


class _PlayerSink:
    """Orchestrator PlayerSink: receives the traveler's outcome events."""

    def __init__(self):
        self.events: List[Dict] = []

    def receive_outcome_events(self, events: Sequence[Dict]) -> None:
        self.events.extend(copy.deepcopy(dict(e)) for e in events)


class TavernSession:
    """One playable session. Deterministic given (seed, input sequence)."""

    def __init__(self, seed: int = 42, log_maxlen: int = 2000,
                 stage4: str = "templates"):
        self.seed = seed
        self.le, self.rr = load_engine_modules()
        self.gm = cast.build_gm(seed=seed)
        self.adapter = ThreatAwareAdapter(self.le, self.rr)
        cast.spawn_knots(self.adapter)
        self.player = _PlayerSink()
        self.orch = TavernOrchestrator(living_engine=self.adapter,
                                       gm=self.gm, player=self.player)
        self.world = WorldLoop(self.adapter, self.orch)
        self.stage4 = make_backend(stage4)
        self.ambient = AmbientTicker(seed)
        self.log: deque = deque(maxlen=log_maxlen)  # bounded chat log
        # presentation-side memory (outside pure Stage-1, docx §3.6):
        # the evidence spans THIS layer authored into packets, per target
        self._recent: Dict[str, Dict] = {}
        self._seq = 0
        self._round_open = False
        self._fight_this_turn = False
        self._native_drained = set()
        self.derivations = []   # full engine lineage of every NPC act
        # retention registers (adapter-tier; the kernel stays frozen).
        # Working register: per-NPC bounded FIFO of heard evidence.
        # Long-term register: consolidation gated by the LOCKED kernel's
        # own landing judgment (valued function, bandwidth) — the same
        # judgment that shapes reactions decides what is retained.
        self._wm = {}
        self._ltm = {}
        self.WM_CAP, self.WM_TTL, self.LTM_CAP = 4, 30, 12

    # ------------------------------------------------------------ log ----

    def say(self, line: str, who: str = "*") -> None:
        entry = f"{who} {line}" if who != "*" else f"* {line}"
        if self.log and self.log[-1] == entry:
            return  # drop exact consecutive duplicates (deterministic)
        self.log.append(entry)

    def transcript(self) -> List[str]:
        return list(self.log)

    def transcript_hash(self) -> str:
        return hashlib.sha256("\n".join(self.log).encode()).hexdigest()

    # ---------------------------------------------------------- moves ----

    def start(self) -> List[str]:
        """Traveler enters; opening description."""
        before = len(self.log)
        events = self.world.step_traveler_physical(
            {"agent": TRAVELER_AGENT_ID, "intend": "move",
             "to_zone": "common_room"})
        for line in v4.verbalize_events(events):
            self.say(line)
        for line in self._describe():
            self.say(line)
        for ln in self.render_map():
            self.say(ln, who=" ")
        self.say("(type /help for how to play — /map redraws the plan)")
        return list(self.log)[before:]

    def world_view(self) -> Dict:
        """Authority-public projection for any map renderer (read-only)."""
        return tavern_map.world_view(self.gm)

    def render_map(self) -> List[str]:
        return tavern_map.render_ascii(self.world_view())

    def _describe(self) -> List[str]:
        snap = dict(self.gm.pure_view_physical())
        snap["__object_states__"] = self.gm.engine.public_object_states()
        return v4.describe_room(snap, dict(self.gm.its.lore_facts))

    def _traveler_zone(self) -> str:
        return self.gm.pure_view_physical()[TRAVELER_AGENT_ID]["zone"]

    def _resolve_held(self, item: str) -> str:
        inv = self.gm.pure_view_physical()[TRAVELER_AGENT_ID]["inventory"]
        if item in inv:
            return item
        for o in inv:
            if str(o).startswith(item):
                return o
        return item

    def _resolve_object(self, obj: str, zone: str) -> str:
        """Authority-public lookup for scenery: match by id or noun prefix
        in the traveler's zone, else anywhere (GM still gates reach)."""
        pools = [self.gm.env.objects.get(zone, [])]
        pools.append([o for z, os_ in self.gm.env.objects.items()
                      for o in os_ if z != zone])
        for pool in pools:
            if obj in pool:
                return obj
            for o in pool:
                if str(o).startswith(obj):
                    return o
        return obj

    def _resolve_item(self, item: str, zone: str) -> str:
        """Authority-public lookup: first matching item present in zone."""
        objs = self.gm.env.objects.get(zone, [])
        if item in objs:
            return item
        for o in objs:
            if str(o).startswith(item):
                return o
        return item

    def _remember(self, aid, evidence, speaker, polarity, landing,
                  force_salience=None):
        """Working register push + salience-gated consolidation."""
        if not evidence:
            return
        now = self.gm.engine.turn
        wm = self._wm.setdefault(aid, [])
        wm[:] = [e for e in wm if now - e["t"] <= self.WM_TTL]
        recur = next((e for e in wm if e["ev"] == evidence), None)
        if recur:
            recur["t"] = now
            recur["n"] = recur.get("n", 1) + 1
        else:
            wm.append({"ev": evidence, "who": speaker,
                       "pol": polarity, "t": now, "n": 1})
            if len(wm) > self.WM_CAP:
                wm.pop(0)
        landing = landing or {}
        valued = bool(landing.get("valued"))
        bw = int(landing.get("bandwidth") or 0)
        aroused = self.gm.env.alert_level > 0
        sal = force_salience if force_salience is not None else \
            (bw + (2 if valued else 0) + (1 if aroused else 0))
        commit = (force_salience is not None
                  or (valued and bw >= 2)
                  or (recur is not None)
                  or aroused)
        if not commit:
            return
        lt = self._ltm.setdefault(aid, [])
        gist = evidence[:80]
        old = next((e for e in lt if e["gist"] == gist), None)
        if old:
            old["rec"] += 1
            old["sal"] = max(old["sal"], sal)
            return
        lt.append({"gist": gist, "who": speaker, "t": now,
                   "sal": max(1, sal), "rec": 1,
                   "val": bool(landing.get("valued"))})
        if len(lt) > self.LTM_CAP:
            lt.remove(min(lt, key=lambda e: (e["sal"], e["t"])))

    def _recall(self, aid, evidence):
        """Deterministic retrieval: strongest-overlap gist, if related."""
        lt = self._ltm.get(aid) or []
        if not lt or not evidence:
            return None
        cur = {w for w in str(evidence).lower().split() if len(w) > 3}
        best, score = None, 0
        for e in lt:
            ov = len(cur & {w for w in e["gist"].lower().split()
                            if len(w) > 3})
            if ov > score or (ov == score and best and
                              e["sal"] > best["sal"]):
                best, score = e, ov
        return best if score >= 2 else None

    def _voice(self, name: str):
        """(lead, creative) elements of a knot's locked rotation."""
        tim = cast.CAST[name]["tim"]
        return self.le.EGO[tim]

    def _earshot(self) -> set:
        """Authority-public: who can hear the traveler right now — same
        zone or one open passage away. Words do not cross the tavern."""
        snap = self.gm.pure_view_physical()
        tz = snap[TRAVELER_AGENT_ID]["zone"]
        return {a for a in cast.CAST
                if self.gm.env.adjacent(snap[a]["zone"], tz)}

    def _inject(self, packet: Dict, opts: Dict,
                voice: bool = True, remember: bool = True) -> None:
        """Pure injection via the locked gate; then realize the targeted
        knots' replies — expression rendered+validated by the locked
        engine, surfaced as speech via the realizer (text only, echoing
        the traveler's own evidence spans; no LLM, no canned lines)."""
        if voice:
            # Traveler speech carries only as far as sound does. Use the
            # LOCKED selection function to pick candidates, then keep only
            # those in earshot; inject explicitly. Unheard = unmetabolized.
            candidates = self.rr.select_targets(
                opts, self.adapter._router.agents, packet)
            heard = [n for n, _ in candidates if n in self._earshot()]
            if not heard:
                return          # the words find no one; honestly nothing
            opts = dict(opts)
            opts["targeting"] = "explicit"
            opts["targets"] = heard
        verdict, payload = self.world.step_traveler_utterance(packet, **opts)
        if verdict != "ok":
            return  # discrete reject, logged by the router; no room line
        spans = []
        for pr in packet.get("active_primitives", []):
            ev = pr.get("evidence", "")
            if ev and ev not in spans:
                spans.append(ev)
        evidence = " ".join(spans)
        signs = packet.get("conductivity", {}).get("residual_signs", [])
        landmap = {}
        if self.adapter.injection_log:
            for pt in self.adapter.injection_log[-1].get("per_target", []):
                lands = pt.get("landings") or [{}]
                landmap[pt.get("target")] = dict(lands[0].get("access")
                                                 or {})
        for name in payload.get("targets", []):
            env = self.adapter.envelope(name)
            expr = self.le.render({"reply_to_route": packet["route"],
                                   "polarity": packet["polarity"]}, env)
            if self.le.validate(expr, env) != "ok":
                continue
            self._seq += 1
            if remember:
                self._recent[name] = {"evidence": evidence,
                                      "polarity": packet["polarity"]}
                self._remember(name, evidence, "traveler",
                               packet["polarity"], landmap.get(name))
            if not voice:
                continue
            lead, creative = self._voice(name)
            hit = self._recall(name, evidence)
            ev_use = hit["gist"] if hit and hit["gist"] != evidence \
                else evidence
            line = self.stage4.speak_reply({
                "agent_id": name, "display": cast.DISPLAY[name],
                "lead": lead, "creative": creative,
                "polarity": packet["polarity"], "evidence": ev_use,
                "marks": list(expr.get("residual_marks", signs)),
                "demand": opts.get("demand", "mild"),
                "surface": cast.CAST[name].get("surface"),
                "seq": self._seq})
            self.say(f"{cast.DISPLAY[name][:1].upper()}"
                     f"{cast.DISPLAY[name][1:]}: \"{line}\"")

    def _do_speech(self, content: str) -> None:
        """Words spoken alongside an emote: said, routed, funneled."""
        from presentation.free_text_mapper import read_speech
        self.say(f'You: "{content}"')
        self.world.step_traveler_physical(
            {"agent": TRAVELER_AGENT_ID, "intend": "speak",
             "content": content[:200]})
        pkt = read_speech(content)
        if pkt is not None:
            self._inject(pkt, {"targeting": "content_driven",
                               "demand": "mild"})

    def submit(self, text: str) -> List[str]:
        """One traveler turn. Returns the new chat lines."""
        before = len(self.log)
        self._fight_this_turn = False
        # death's door: a downed traveler can only try to come round
        down = self.gm.pure_view_physical()[TRAVELER_AGENT_ID][
            "condition"] in ("incapacitated", "unconscious")
        if down:
            plan0 = map_utterance(text)
            if plan0.kind in ("quit", "help", "about", "map"):
                plan = plan0
            else:
                self.say("The boards are cold against your cheek; the room "
                         "moves above you. All you can do is try to come "
                         "round.")
                events = self.world.step_traveler_physical(
                    {"agent": TRAVELER_AGENT_ID, "intend": "recover"})
                for line in v4.verbalize_events(events):
                    self.say(line)
                return list(self.log)[before:]
        plan: Plan = map_utterance(text)

        if plan.kind == "quit":
            self.say("You settle your tab in glances and step back into the night.")
        elif plan.kind == "help":
            for ln in HELP.strip().splitlines():
                self.say(ln)
        elif plan.kind == "about":
            for ln in ABOUT.strip().splitlines():
                self.say(ln)
        elif plan.kind == "map":
            for ln in self.render_map():
                self.say(ln, who=" ")
        elif plan.kind == "describe":
            for ln in self._describe():
                self.say(ln)
        elif plan.kind == "wait":
            self.say("You let the room happen around you.")
        elif plan.kind == "social":
            self.say(f'You: "{plan.text}"')
            self.say("A few heads tilt your way; the talk resumes around you.")
        elif plan.kind == "listen":
            ev = self.world.step_traveler_physical(
                {"agent": TRAVELER_AGENT_ID, "intend": "task",
                 "attempt": "listen at the edge of earshot",
                 "ability": "WIS"})
            for line in v4.verbalize_events(ev):
                self.say(line)
            if any(e.get("success") for e in ev
                   if isinstance(e, dict) and e.get("task_result")):
                snap = self.gm.pure_view_physical()
                tz = snap[TRAVELER_AGENT_ID]["zone"]
                heard = None
                for rc in reversed(self.orch.routing_log):
                    for e2 in rc.outcomes:
                        if isinstance(e2, dict) and e2.get("speak_allowed") \
                                and e2.get("content") \
                                and e2.get("agent") in cast.CAST:
                            az = snap.get(e2["agent"], {}).get("zone")
                            if az and az != tz and \
                                    self.gm.env.adjacent(az, tz):
                                heard = (e2["agent"], e2["content"])
                                break
                    if heard:
                        break
                if heard:
                    self.say(f"Straining, you catch "
                             f"{cast.DISPLAY[heard[0]][:1].upper()}"
                             f"{cast.DISPLAY[heard[0]][1:]}'s voice: "
                             f"\"{heard[1][:90]}\"")
                else:
                    self.say("Only the fire and the boards settling.")
        elif plan.kind == "request":
            target = plan.intentions[0]["target"]
            self.say(f'You: "{plan.text.strip("*").strip()}"')
            if target not in self._earshot():
                self.say(f"{cast.DISPLAY[target][:1].upper()}"
                         f"{cast.DISPLAY[target][1:]} is not near enough "
                         f"to hear you.")
            else:
                from presentation.free_text_mapper import read_speech
                pkt = read_speech(plan.text.strip("*")) or \
                    build_request_packet(plan.text)
                verdict, _ = self.adapter.inject_packet(
                    pkt, targeting="explicit", targets=[target],
                    demand="mild")
                landing = {}
                if verdict == "ok" and self.adapter.injection_log:
                    for pt in self.adapter.injection_log[-1].get(
                            "per_target", []):
                        if pt.get("target") == target:
                            landing = dict((pt.get("landings")
                                            or [{}])[0].get("access") or {})
                self._recent[target] = {"evidence": plan.text.strip("*"),
                                        "polarity": "expenditure"}
                self._remember(target, plan.text.strip("*"), "traveler",
                               "expenditure", landing)
                rev = list(self.orch.npc_reaction(target))
                for line in v4.verbalize_events(rev):
                    self.say(line)
                band = next((e.get("result") for e in rev
                             if e.get("reaction_result")), "uncertain")
                # trust-as-consent reads trust-as-record: an unamended
                # offense plus this target's OWN violence flashbulb
                # demotes the band — two steps if the violence landed on
                # a VALUED function of their stack, one if not. Amends
                # clears the offense ledger: forgiven but remembered.
                shift = 0
                vio = next((e for e in self._ltm.get(target, [])
                            if "violence" in e["gist"]), None)
                if vio and self.adapter._offenses.get(
                        TRAVELER_AGENT_ID, 0) > 0:
                    shift = 2 if vio.get("val") else 1
                if shift:
                    ladder = ["hostile", "unfriendly", "uncertain",
                              "friendly", "enthusiastic"]
                    if band in ladder:
                        band = ladder[max(0, ladder.index(band) - shift)]
                    self.derivations.append({
                        "agent": target, "src": "request",
                        "band": band, "grudge_shift": shift,
                        "landing": None, "valued": vio.get("val"),
                        "out": ["(band demoted by grudge)"]})
                it = dict(self.adapter.form_request_response(
                    target, TRAVELER_AGENT_ID, band, landing))
                it["_src"] = "request"
                self.derivations.append({
                    "agent": target, "src": "request", "band": band,
                    "landing": landing.get("name"),
                    "valued": landing.get("valued"),
                    "out": [it.get("intend")]})
                if it.get("intend") == "follow":
                    tz = self.gm.pure_view_physical()[
                        TRAVELER_AGENT_ID]["zone"]
                    nz = self.gm.pure_view_physical()[target]["zone"]
                    it["_src"] = "request"
                    batch = [it]
                    if nz != tz:
                        # falling in means closing the gap — one honest
                        # step through the normal move gates
                        batch.append({"agent": target, "intend": "move",
                                      "to_zone": tz, "_src": "request"})
                    for line in v4.verbalize_events(
                            list(self.orch.route_npc_intentions(batch))):
                        self.say(line)
                    return list(self.log)[before:]
                if it.get("intend") == "speak":
                    self._seq += 1
                    lead, creative = self._voice(target)
                    it.pop("speak_kind", None)
                    it["content"] = self.stage4.speak_reply({
                        "agent_id": target,
                        "display": cast.DISPLAY[target],
                        "lead": lead, "creative": creative,
                        "polarity": "expenditure",
                        "evidence": plan.text.strip("*"),
                        "marks": [], "demand": "mild",
                        "surface": cast.CAST[target].get("surface"),
                        "seq": self._seq})
                for line in v4.verbalize_events(
                        list(self.orch.route_npc_intentions([it]))):
                    self.say(line)
        elif plan.kind == "dismiss":
            target = plan.intentions[0]["target"]
            self.say(f'You: "{plan.text.strip("*").strip()}"')
            if target is None:
                crew = [n for n, b in sorted(
                    self.gm.engine.bodies.items())
                    if b.following == TRAVELER_AGENT_ID]
                if not crew:
                    self.say("No one was walking in your shadow anyway.")
                for n in crew:
                    for line in v4.verbalize_events(
                            list(self.orch.route_npc_intentions(
                                [{"agent": n, "intend": "unfollow", "_src": "release"}]))):
                        self.say(line)
                return list(self.log)[before:]
            if self.gm.engine.bodies[target].following == TRAVELER_AGENT_ID:
                for line in v4.verbalize_events(
                        list(self.orch.route_npc_intentions(
                            [{"agent": target, "intend": "unfollow", "_src": "release"}]))):
                    self.say(line)
            else:
                self.say(f"{cast.DISPLAY[target][:1].upper()}"
                         f"{cast.DISPLAY[target][1:]} was going nowhere "
                         f"with you anyway.")
        elif plan.kind == "amends":
            self.say(f'You: "{plan.text}"')
            authority = "merrick"
            view = self.gm.pure_view_physical()
            if authority not in self._earshot():
                self.say("Your words find no one who can lift the house's "
                         "judgment from here.")
            else:
                rev = list(self.orch.npc_reaction(authority))
                for line in v4.verbalize_events(rev):
                    self.say(line)
                band = next((e.get("result") for e in rev
                             if e.get("reaction_result")), "uncertain")
                paid = "coin" in self.gm.env.objects.get(
                    view[authority]["zone"], [])
                calm = self.gm.env.alert_level == 0
                barred = self.gm.its.standing_of(
                    TRAVELER_AGENT_ID).value == "barred"
                it = self.adapter.form_amends_intention(
                    authority, TRAVELER_AGENT_ID, band, paid, calm,
                    barred=barred)
                if it is not None:
                    it["_src"] = "amends"
                    for line in v4.verbalize_events(
                            list(self.orch.route_npc_intentions([it]))):
                        self.say(line)
                else:
                    lead, creative = self._voice(authority)
                    self._seq += 1
                    line = realizer.realize_threat(
                        authority, lead, creative, "warn", seq=self._seq)
                    self.say(f'{cast.DISPLAY[authority][:1].upper()}'
                             f'{cast.DISPLAY[authority][1:]}: "{line}"')
        elif plan.kind == "tune":
            # Authority decides whether Brin responds (2d6 reaction),
            # then pure activation only if accepted (docx §6).
            self.say(f'You: "{plan.text}"')
            events = self.orch.npc_reaction("brin")
            for line in v4.verbalize_events(events):
                self.say(line)
            result = next((e.get("result") for e in events
                           if e.get("reaction_result")), None)
            if result in ("friendly", "helpful", "favorable", "positive"):
                pkt = _brin_tune_packet()
                self._inject(pkt, {"targeting": "explicit",
                                   "targets": ["brin"], "demand": "mild"})
                self.say("Brin lifts the fiddle from its peg, and a reel "
                         "unwinds into the rafters. Feet start tapping.")
            else:
                self.say("Brin smiles, tightens a peg, and lets the room "
                         "wait a little longer for its tune.")
        elif plan.kind == "task":
            if plan.pre_speech:
                self._do_speech(plan.pre_speech)
            # ANY imaginable attempt: isolated as a formal GM task and
            # adjudicated by the GM alone (d20 roll-under, discrete).
            events = self.world.step_traveler_physical(
                {"agent": TRAVELER_AGENT_ID, "intend": "task",
                 "ability": plan.ability})
            task_ev = next((e for e in events if e.get("task_result")), None)
            if task_ev is not None:
                for line in v4.verbalize_task_attempt(plan.attempt, task_ev):
                    self.say(line)
                for line in v4.verbalize_events(
                        [e for e in events if not e.get("task_result")]):
                    self.say(line)
            else:
                for line in v4.verbalize_events(events):
                    self.say(line)
        elif plan.kind == "gm":
            if plan.pre_speech:
                self._do_speech(plan.pre_speech)
            zone = self._traveler_zone()
            for it in plan.intentions:
                it = dict(it)
                if it.get("intend") in ("drop", "throw"):
                    it["item"] = self._resolve_held(it["item"])
                if it.get("intend") == "interact":
                    it["object"] = self._resolve_object(it["object"], zone)
                if it.get("intend") == "take":
                    src = it.get("from")
                    if src in (None, "zone"):
                        it["from"] = zone
                    it["item"] = self._resolve_item(it["item"], it["from"])
                if it.get("intend") == "speak":
                    self.say(f'You: "{it.get("content", plan.text)}"')
                events = self.world.step_traveler_physical(it)
                for line in v4.verbalize_events(events):
                    self.say(line)
                if any(is_combat_class(e) for e in events):
                    self._threat_consequence_cycle(events)
            if plan.packet is not None and not any(
                    isinstance(e, dict) and (e.get("action_blocked")
                                             or e.get("invalid"))
                    for e in (events if plan.intentions else [])):
                self._inject(plan.packet, plan.packet_opts)

        return list(self.log)[before:]

    # ---- threat consequence cycle (gap spec §2.1 C-F, §4.2) ------------

    def _realize_threat_speech(self, aid: str, kind: str,
                               aggressor: str) -> str:
        """Stage-4 words speech AFTER the speak intention exists; stern
        threat registers, aggressor named from public event fact only."""
        self._seq += 1
        lead, creative = self._voice(aid)
        agg_name = cast.DISPLAY.get(aggressor, aggressor)
        agg_name = "" if agg_name == "you" else \
            agg_name[:1].upper() + agg_name[1:]
        return self.stage4.speak_reply({
            "agent_id": aid, "display": cast.DISPLAY[aid],
            "lead": lead, "creative": creative,
            "polarity": "expenditure",
            "evidence": f"violence in the room"
                        + (f", {agg_name} started it" if agg_name else ""),
            "register": "threat_warn" if kind == "warn" else "threat_peace",
            "aggressor_name": agg_name, "marks": [], "demand": "severe",
            "surface": cast.CAST[aid].get("surface"), "seq": self._seq})

    def _threat_consequence_cycle(self, events: List[Dict],
                                  depth: int = 0) -> None:
        gm, view = self.gm, self.gm.pure_view_physical()
        agg = aggressor_of(events) or "traveler"
        concerned = agents_concerned(events, view, gm.env.adjacent)
        if not concerned:
            return
        self._fight_this_turn = True
        if depth == 0 and agg == "traveler":
            self.adapter.count_offense(agg)
        hit = any(e.get("hit") or e.get("thrown_hit") for e in events
                  if isinstance(e, dict))
        fight_zone = view.get(agg, {}).get("zone", "common_room")
        # H: open a round once when a calm room turns violent
        if depth == 0 and hit and not self._round_open:
            self._round_open = True
            ids = [agg] + concerned
            for line in v4.verbalize_events(self.orch.start_round(ids)):
                self.say(line)
        # C: the blow enters each concerned kernel as a Coordinate Packet
        # through the LOCKED gate; the engine's own landing judgments
        # (element/position/access) become the stimulus record.
        # D: GM reaction rolls (systemic morale), handed back to knots.
        targets = {e.get("target") for e in events
                   if isinstance(e, dict) and e.get("target")}
        fact = v4.verbalize_events(
            [e for e in events if isinstance(e, dict)])[:1]
        fact = fact[0] if fact else "a blow lands in the room"
        self.adapter.apply_threat_packet(fact, list(concerned), agg,
                                         fight_zone, sorted(targets))
        for aid in concerned:
            rev = list(self.orch.npc_reaction(aid))
            self.adapter.receive_reaction(aid, rev)
            for line in v4.verbalize_events(rev):
                self.say(line)
        # E: formal intentions from the Living Engine adapter policy
        standings = {a: gm.its.standing_of(a).value
                     for a in list(cast.CAST) + [TRAVELER_AGENT_ID]}
        stim_snapshot = {a: dict(st) for a, st in
                         self.adapter._stimulus.items()}
        for a0f, st0f in sorted(stim_snapshot.items()):
            # every stimulated psyche keeps the night, weighted by how
            # the violence landed on THEIR OWN stack (victims included)
            self._remember(a0f, "violence broke out in the house",
                           "the room", "expenditure",
                           st0f.get("access") or {}, force_salience=7)
        intentions = self.adapter.form_threat_intentions(view, standings)
        for it0 in intentions:
            a0 = it0.get("agent")
            st0 = stim_snapshot.get(a0, {})
            self.derivations.append({
                "agent": a0, "src": "threat",
                "band": st0.get("band"),
                "landing": (st0.get("access") or {}).get("name"),
                "valued": (st0.get("access") or {}).get("valued"),
                "out": [it0.get("intend")]})
        self.adapter.clear_threat()
        if not intentions:
            return
        # F: fill speak content via Stage-4 (words AFTER intentions),
        #    route everything through the orchestrator, verbalize
        routed = []
        for it in intentions:
            it = dict(it)
            it["_src"] = "threat"
            if it.get("intend") == "speak":
                it["content"] = self._realize_threat_speech(
                    it["agent"], it.pop("speak_kind", "warn"), agg)
            routed.append(it)
        npc_events = list(self.orch.route_npc_intentions(routed))
        for line in v4.verbalize_events(npc_events):
            self.say(line)
        # one riposte depth: the room may answer the answer, then rest
        if depth < 1 and any(is_combat_class(e) for e in npc_events):
            self._threat_consequence_cycle(npc_events, depth=depth + 1)

    def _drain_native(self, cap: int = 1) -> None:
        """Generative liveliness: translate the knots' NATIVE route-verb
        intentions (from their real metabolism) into GM intentions via
        the conator. Each reply is drained once (per packet hash)."""
        from presentation import conator
        view = self.gm.pure_view_physical()
        states = self.gm.engine.public_object_states()
        zone_of = {o: z for z, os_ in self.gm.env.objects.items()
                   for o in os_}
        ctx = {"threat": False, "object_states": states,
               "zone_of": zone_of,
               "traveler_zone": view[TRAVELER_AGENT_ID]["zone"]}
        drained = 0
        for native in self.adapter.form_intentions():
            aid = native.get("agent")
            key = (aid, native.get("in_reply_to"))
            if key in self._native_drained:
                continue
            if view.get(aid, {}).get("condition") not in ("normal",
                                                          "wounded"):
                continue
            self._native_drained.add(key)
            outs = [dict(i) for i in conator.translate(native, view, ctx)]
            self.derivations.append({
                "agent": aid, "src": "native",
                "route": native.get("intend"),
                "polarity": native.get("polarity"),
                "in_reply_to": str(native.get("in_reply_to"))[:12],
                "out": [i.get("intend") for i in outs]})
            for it in outs:
                it["_src"] = "native"
                if it.get("intend") == "speak":
                    kind = it.pop("speak_kind", "reply")
                    if kind in ("warn", "peace"):
                        it["content"] = self._realize_threat_speech(
                            aid, kind, TRAVELER_AGENT_ID)
                    else:
                        self._seq += 1
                        lead, creative = self._voice(aid)
                        rec = self._recent.get(aid, {})
                        zone = view[aid]["zone"]
                        nearby = [cast.DISPLAY[x][:1].upper()
                                  + cast.DISPLAY[x][1:]
                                  for x, sn in view.items()
                                  if sn["zone"] == zone and x != aid
                                  and x in cast.CAST]
                        it["content"] = self.stage4.speak_ambient({
                            "agent_id": aid,
                            "display": cast.DISPLAY[aid],
                            "lead": lead, "creative": creative,
                            "polarity": native.get("polarity",
                                                   "expenditure"),
                            "zone_objects":
                                self.gm.env.objects.get(zone, []),
                            "nearby": nearby,
                            "recent_evidence": rec.get("evidence", ""),
                            "seq": self._seq,
                            "surface": cast.CAST[aid].get("surface")})
                events = self.orch.route_npc_intentions([it])
                if aid in self._earshot() or it.get("intend") != "speak":
                    for line in v4.verbalize_events(events):
                        self.say(line)
                else:
                    import hashlib as _h
                    zn = {"bar": "the long bar", "hearth": "the hearth",
                          "common_room": "the common room",
                          "private_booth": "behind the booth curtain",
                          "door_exterior": "the doorway"}
                    az = view[aid]["zone"]
                    pool = [f"From {zn.get(az, az)}, "
                            f"{cast.DISPLAY[aid][:1].upper()}"
                            f"{cast.DISPLAY[aid][1:]}'s voice, too low "
                            f"to make out.",
                            f"A murmur drifts over from {zn.get(az, az)}.",
                            f"Low talk from {zn.get(az, az)}."]
                    hh = _h.sha256(f"{aid}{self._seq}".encode()).digest()
                    self.say(pool[hh[0] % len(pool)])
                if it.get("intend") == "speak" and it.get("content") \
                        and any(e.get("speak_allowed") for e in events
                                if isinstance(e, dict)):
                    self._npc_speech_into_funnel(aid, it["content"], view)
            drained += 1
            if drained >= cap:
                break

    def _npc_speech_into_funnel(self, speaker: str, content: str,
                                view: Dict) -> None:
        """The room talks to ITSELF: a knot's spoken words go through the
        SAME funnel as the traveler's and land (locked gate judging) on
        whoever is in the speaker's earshot. Their replies arrive when
        their own native intentions drain on later ticks — turn-taking,
        not echo storms (each packet hash drains once)."""
        from presentation.free_text_mapper import read_speech
        pkt = read_speech(content)
        if pkt is None:
            return
        sz = view[speaker]["zone"]
        hearers = [a for a in cast.CAST
                   if a != speaker
                   and self.gm.env.adjacent(view[a]["zone"], sz)]
        if not hearers:
            return
        verdict, _ = self.adapter.inject_packet(
            pkt, targeting="explicit", targets=hearers, demand="mild")
        if verdict == "ok":
            for h in hearers:
                self._recent[h] = {"evidence": content,
                                   "polarity": pkt["polarity"]}
                self._remember(h, content, aid if "aid" in dir() else "someone", "expenditure", {})

    def tick_ambient(self, n: int = 1) -> List[str]:
        """n ambient ticks: the room continues without the traveler."""
        before = len(self.log)
        for _ in range(n):
            # I: alert decays by rule; when calm returns, the round closes
            for line in v4.verbalize_events(self.gm.engine.decay_alert()):
                self.say(line)
            if self.gm.env.alert_level == 0:
                self._round_open = False
            # §4.8: no cozy small-talk over an unresolved alert or in the
            # same breath as violence (a whiffed swing still silences a room)
            if self.gm.env.alert_level > 0 or self._fight_this_turn:
                continue
            for step in self.ambient.next_steps():
                if step["kind"] == "native":
                    self._drain_native(step.get("cap", 1))
                elif step["kind"] == "npc_speech":
                    who = step["agent"]
                    self._seq += 1
                    lead, creative = self._voice(who)
                    view = self.gm.pure_view_physical()
                    zone = view[who]["zone"]
                    nearby = [cast.DISPLAY[a][:1].upper() + cast.DISPLAY[a][1:]
                              for a, sn in view.items()
                              if sn["zone"] == zone and a != who
                              and a in cast.CAST]
                    rec = self._recent.get(who, {})
                    content = self.stage4.speak_ambient({
                        "agent_id": who, "display": cast.DISPLAY[who],
                        "lead": lead, "creative": creative,
                        "polarity": rec.get("polarity", "expenditure"),
                        "zone_objects": self.gm.env.objects.get(zone, []),
                        "nearby": nearby,
                        "recent_evidence": rec.get("evidence", ""),
                        "seq": self._seq,
                        "surface": cast.CAST[who].get("surface")})
                    events = self.orch.route_npc_intentions([
                        {"agent": who, "intend": "speak",
                         "content": content}])
                    if who in self._earshot():
                        for line in v4.verbalize_events(events):
                            self.say(line)
                    else:
                        # The speak event is real and discrete; but the
                        # traveler cannot transcribe words out of earshot.
                        import hashlib as _h
                        znames = {"bar": "the long bar",
                                  "hearth": "the hearth",
                                  "common_room": "the common room",
                                  "private_booth": "behind the booth curtain",
                                  "door_exterior": "the doorway"}
                        pool = [
                            f"From {znames.get(zone, zone)}, "
                            f"{cast.DISPLAY[who][:1].upper()}"
                            f"{cast.DISPLAY[who][1:]}'s voice, "
                            f"too low to make out.",
                            f"A murmur drifts over from "
                            f"{znames.get(zone, zone)}.",
                        ]
                        hsh = _h.sha256(f"{who}{self._seq}".encode()).digest()
                        self.say(pool[hsh[0] % len(pool)])
                elif step["kind"] == "gm_intention":
                    events = self.orch.route_npc_intentions([step["intention"]])
                    for line in v4.verbalize_events(events):
                        self.say(line)
                elif step["kind"] == "packet":
                    # mild pure injection among NPCs: metabolism, not a
                    # quote — nobody voices ambient stage directions
                    self._inject(step["packet"], step["opts"],
                                 voice=False, remember=False)
                elif step["kind"] == "authority_pure":
                    self.world.authority(step["agent"], step["event"],
                                         step["note"])
                    self.say(step["note"].capitalize() + ".")
        return list(self.log)[before:]


def build_request_packet(text: str) -> Dict:
    return {
        "input_summary": f"a spoken request: {text[:70]}",
        "active_primitives": [
            {"element": "fi", "evidence": text[:120],
             "probe_match": "what coupling exists between these"}],
        "origin": {"perspective": "we", "club": "nf"},
        "polarity": "expenditure", "route": "commune",
        "conductivity": {"status": "clean", "residual_signs": []},
        "packaged_form": "commune toward walking the road together",
        "social_request_flag": True, "confidence": "high",
    }


def _brin_tune_packet() -> Dict:
    return {
        "input_summary": "the room asks Brin for a tune",
        "active_primitives": [
            {"element": "fe",
             "evidence": "the room asks aloud for music",
             "probe_match": "what shared affect moves the room"},
            {"element": "ne",
             "evidence": "an open evening, a tune not yet chosen",
             "probe_match": "what this could presently become"}],
        "origin": {"perspective": "we", "club": "sf"},
        "polarity": "expenditure",
        "route": "commune",
        "conductivity": {"status": "clean", "residual_signs": []},
        "packaged_form": "commune through a shared reel by the hearth",
        "social_request_flag": True,
        "confidence": "high",
    }
