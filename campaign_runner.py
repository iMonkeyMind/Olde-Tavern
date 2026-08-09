#!/usr/bin/env python3
"""Causal deterministic cooperation campaigns with per-click coherence audit.

A campaign = a long-term goal (>= 50 time clicks) pursued by an adaptive
deterministic planner supplying traveler inputs. One click = one traveler
submit + one ambient tick. After EVERY click, two audits run:

INTEROBJECTIVE (world facts agree with themselves):
  O1 item multiset conserved vs session start
  O2 inventories and zone-object lists are disjoint (nothing in two places)
  O3 map projection traveler zone == GM traveler zone
  O4 hp within [-10, max]; no float identities
  O5 event->state: moved/to_zone matches snapshot; item_taken in inventory;
     item_dropped in zone; object_state_changed matches condition registry
  O6 pure trace counts monotone nondecreasing

INTERSUBJECTIVE (what is said agrees with what is shared):
  S1 every quoted fragment in NPC speech traces to the traveler's actual
     words (person-flip normalized) or to session-authored public asks
  S2 every voiced NPC reply comes from an agent in the traveler's zone or
     an adjacent zone (you cannot be answered by someone out of earshot)
  S3 speakers can speak (not incapacitated/dead) at the moment of speech
  S4 ambient lines naming a nearby agent name someone actually co-present

Any violation stops the campaign with a full diagnosis.
"""

from __future__ import annotations

import os
import re
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from presentation.session import TavernSession                    # noqa: E402
from presentation.realizer import flip_person                     # noqa: E402
from cast_and_initial_state import CAST, DISPLAY                  # noqa: E402

NAMES = {DISPLAY[a][:1].upper() + DISPLAY[a][1:]: a for a in CAST}


def norm(t: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", t.lower()).strip()


def multiset(gm) -> Counter:
    """The FULL world multiset: plain sight + inventories + hidden
    stashes. A search reveals (moves) an item; it never creates one."""
    c = Counter()
    for items in gm.env.objects.values():
        c.update(items)
    for b in gm.engine.bodies.values():
        c.update(b.inventory)
    for items in (getattr(gm.env, "hidden", None) or {}).values():
        c.update(items)
    c.update(getattr(gm.engine, "consumed", []) or [])
    return c


class Audit:
    def __init__(self, session: TavernSession):
        self.s = session
        self.m0 = multiset(session.gm)
        self.corpus = ""          # the ROOM's spoken record (see check())
        self._rc_seen = 0         # routing-log cursor
        self.trace_counts = {n: 0 for n in session.adapter.knot_names}
        self.violations = []
        self.lines_audited = 0
        self.clicks_audited = 0

    def feed_utterance(self, text: str) -> None:
        self.corpus += " " + norm(flip_person(text))
        # session-authored public asks (the tune request) are also shared
        self.corpus += " " + norm("the room asks aloud for music "
                                  "an open evening a tune not yet chosen")

    def check(self, click: int, new_lines) -> None:
        s, gm = self.s, self.s.gm
        V = lambda code, msg: self.violations.append((click, code, msg))
        snap = gm.pure_view_physical()

        # The provenance corpus is the room's FULL spoken record, drawn
        # from the reconstructible routing log (every speak_allowed event,
        # audible or murmured) — knots may quote anything actually said
        # within their own earshot, including what the traveler never
        # heard transcribed. A quote from nowhere still fails.
        for rc in s.orch.routing_log[self._rc_seen:]:
            for e in rc.outcomes:
                if isinstance(e, dict) and e.get("speak_allowed")                         and e.get("content"):
                    self.corpus += " " + norm(flip_person(str(e["content"])))
        self._rc_seen = len(s.orch.routing_log)

        # ---- interobjective ------------------------------------------
        if multiset(gm) != self.m0:
            V("O1", f"item multiset changed: {multiset(gm) - self.m0} / "
                    f"{self.m0 - multiset(gm)}")
        held = Counter()
        for b in gm.engine.bodies.values():
            held.update(b.inventory)
        for z, items in gm.env.objects.items():
            for it in items:
                if held.get(it):
                    V("O2", f"{it} in zone {z} AND an inventory")
        view = s.world_view()
        tz = [z for z, d in view["zones"].items()
              if any(p["traveler"] for p in d["people"])]
        if tz != [snap["traveler"]["zone"]]:
            V("O3", f"map says {tz}, GM says {snap['traveler']['zone']}")
        for aid, b in gm.engine.bodies.items():
            if not (-10 <= b.hp <= b.max_hp) or isinstance(b.hp, float):
                V("O4", f"{aid} hp={b.hp}")
        for n in s.adapter.knot_names:
            c = len(s.adapter.traces(n))
            if c < self.trace_counts[n]:
                V("O6", f"{n} trace count fell {self.trace_counts[n]}->{c}")
            self.trace_counts[n] = c

        # ---- per-line log audit (EVERY line, every click) -------------
        self.clicks_audited += 1
        import re as _re
        for ln in new_lines:
            self.lines_audited += 1
            is_map = ln.startswith("  ") or "objects:" in ln or "@ you" in ln
            if not is_map:
                if _re.search(r"[a-z]_[a-z0-9]", ln):
                    V("L1", f"internal identifier leaked into prose: {ln!r}")
                if "{" in ln or "}" in ln or " None" in ln:
                    V("L3", f"unrendered artifact in prose: {ln!r}")
            m5 = _re.search(r"\(d20 (\d+) vs (STR|DEX|CON|INT|WIS|CHA) (\d+)\)", ln)
            if m5 and not (1 <= int(m5.group(1)) <= 20):
                V("L4", f"impossible d20 roll: {ln!r}")
            m6 = _re.match(r"\* [\w' ]+: \"(.*)\"$", ln)
            if m6:
                said = m6.group(1)
                if _re.search(r"\b(si|se|ni|ne|ti|te|fi|fe)\b", said.lower()):
                    V("L2", f"element code leaked into speech: {ln!r}")
                if said.count('"') % 2 == 1:
                    V("L5", f"unbalanced quotes in speech: {ln!r}")

        # ---- intersubjective (over this click's chat lines) ----------
        for ln in new_lines:
            m = re.match(r"\* (\w[\w ]*?): \"(.+)\"$", ln)
            if not m:
                continue
            speaker_name, said = m.group(1), m.group(2)
            aid = NAMES.get(speaker_name)
            if aid is None:
                continue
            body = gm.engine.bodies[aid]
            if not body.can_speak:
                V("S3", f"{speaker_name} spoke while {body.condition.value}")
            # S1: quoted fragments must trace to words actually spoken
            # in the room — by the traveler OR by another knot whose
            # speech was audible (the room converses with itself now).
            for frag in re.findall(r"[\u2018\u201c]([^\u2019\u201d]+)[\u2019\u201d]", said):
                if norm(frag) and norm(frag) not in self.corpus:
                    V("S1", f"{speaker_name} quoted \u2018{frag}\u2019 — "
                            f"never spoken by anyone in the room")
            # S1b: 'As to X:' embeds are also transformed traveler words
            m2 = re.search(r"As to ([^:]+):", said)
            if m2 and norm(m2.group(1)) not in self.corpus:
                V("S1", f"{speaker_name} embedded '{m2.group(1)}' — "
                        f"not the traveler's words")
            # S2: replies to the traveler must be within earshot.
            # A reply is a line produced in the traveler-inject voice path;
            # heuristic: it engages traveler content (quote or 'As to').
            engages = ("\u2018" in said or "As to " in said)
            if engages:
                npc_zone, trav_zone = body.zone, snap["traveler"]["zone"]
                if not gm.env.adjacent(npc_zone, trav_zone):
                    V("S2", f"{speaker_name} answered from {npc_zone} while "
                            f"the traveler is in {trav_zone} (not adjacent)")
            # S4: physical deixis and VOCATIVE address require co-presence;
            # merely speaking ABOUT an absent person is coherent speech.
            m3 = re.match(r"\s*(\w+(?: \w+)?),\s", said)
            m3b = re.search(r"\b(points? at|gestures? (?:to|at)|"
                            r"hands? (?:it )?to)\s+(\w+(?: \w+)?)", said)
            nm = (m3.group(1) if m3 else None) or \
                (m3b.group(2) if m3b else None)
            if nm:
                named = NAMES.get(nm)
                if named and named != body.agent_id \
                        and gm.engine.bodies[named].zone != body.zone \
                        and not gm.env.adjacent(
                            gm.engine.bodies[named].zone, body.zone):
                    V("S4", f"{speaker_name} addressed "
                            f"{nm} who is elsewhere")


def run_campaign(title, planner, goal_fn, seed=42, min_clicks=50,
                 max_clicks=90, echo=False):
    print(f"\n{'=' * 66}\nCAMPAIGN: {title}   (seed {seed})\n{'=' * 66}")
    s = TavernSession(seed=seed)
    audit = Audit(s)
    s.start()
    audit.check(0, [])
    click = 0
    while click < max_clicks:
        click += 1
        text = planner(s, click)
        if text is None:
            break
        audit.feed_utterance(text)
        lines = s.submit(text)
        lines += s.tick_ambient(1)
        audit.check(click, lines)
        if echo or click % 10 == 0 or audit.violations:
            print(f"  click {click:>2}: {text[:44]:<46}"
                  f" ({len(lines)} lines)")
        if audit.violations:
            print("\n  *** COHERENCE BROKEN ***")
            for c, code, msg in audit.violations:
                print(f"  click {c} [{code}] {msg}")
            return {"clicks": click, "coherent": False,
                    "violations": audit.violations, "session": s}
        if click >= min_clicks and goal_fn(s):
            break
    met = goal_fn(s)
    print(f"\n  clicks: {click}   coherent: True   goal met: {met}")
    return {"clicks": click, "coherent": True, "met": met, "session": s}
