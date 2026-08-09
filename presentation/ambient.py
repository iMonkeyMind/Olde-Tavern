"""Ambient liveliness — Charming Tavern (build docx §7).

The room ticks whether or not the traveler is the center of attention.
Every tick is one of:

  * a mild pure geometric injection among the NPCs — an existing, valid
    Coordinate Packet through the locked Router (couple/world_fact-class
    content; no new operators, no continuous magnitudes as state), or
  * an Authority resource tick — a GM-legal NPC intention routed through
    the orchestrator (someone speaks, shifts seats, finishes a mug), or
  * an Authority pure tick — advance_cape/noop via the locked Authority
    sub-vocabulary.

Everything is drawn from random.Random(seed): discrete, seed-reproducible.
This module holds the RNG and a tick counter and NOTHING else.
"""

from __future__ import annotations

import random
from typing import Dict, List

from cast_and_initial_state import CAST, TRAVELER  # noqa: F401
from presentation.free_text_mapper import build_packet


_PACKET_FLAVORS = [
    # (speaker-ish subject, elements, route seed text)
    ("the fire settles and the room warms", ["si"]),
    ("two locals trade the day's small news", ["fe", "ne"]),
    ("coin changes hands at the bar", ["te"]),
    ("someone recalls an old story half-aloud", ["ni"]),
    ("a chair is planted more firmly by the wall", ["se"]),
]


class AmbientTicker:
    """Seeded generator of discrete ambient steps. Executes nothing itself;
    the session runs each step through the locked surfaces."""

    def __init__(self, seed: int):
        self.rng = random.Random(("ambient", seed).__repr__())
        self.tick_count = 0

    def next_steps(self) -> List[Dict]:
        """Plan one ambient tick: a list of step dicts.
        step kinds: gm_intention | packet | authority_pure"""
        self.tick_count += 1
        roll = self.rng.random()
        npcs = sorted(CAST)

        if roll < 0.45:  # the knots act from their own metabolism
            return [{"kind": "native", "cap": 1}]

        if roll < 0.60:  # a second knot may act in the same beat
            return [{"kind": "native", "cap": 2}]

        if roll < 0.90:  # mild pure geometric injection among the NPCs
            subject, elements = self.rng.choice(_PACKET_FLAVORS)
            pkt = build_packet(subject, elements)
            pkt["social_request_flag"] = False        # ambient, not a request
            pkt["confidence"] = "low"
            targets = self.rng.sample(npcs, k=min(2, len(npcs)))
            return [{"kind": "packet", "packet": pkt,
                     "opts": {"targeting": "explicit", "targets": targets,
                              "demand": "mild"}}]

        # Authority pure tick: one knot metabolizes a beat (locked sub-vocab)
        who = self.rng.choice(npcs)
        return [{"kind": "authority_pure", "agent": who,
                 "event": "advance_cape",
                 "note": "the evening turns over another quiet minute"}]
