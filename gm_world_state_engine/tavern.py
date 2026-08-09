"""Minimal tavern slice builder — handoff Phase 5 (§5).

Assembles the starting tavern: environment + ITS + lore seed + roster,
wired into one GMWorldStateEngine. Same seed ⇒ same-seed-reconstructible
engine (handoff §6); the constructor emits no events.

The roster follows handoff §5.2 / ITS §4: the tense stranger carries the
sword the ITS ownership map already attributes to them, holds NO key (the
booth reservation lore-fact — not a key — is what licenses their entry),
and the traveler carries a dagger.
"""

from __future__ import annotations

from typing import Optional

from .body import make_body
from .environment import tavern_environment
from .its import tavern_its, Standing, ROLE_ROOM_AUTHORITY
from .engine import GMWorldStateEngine


def build_tavern_slice(seed: Optional[int] = None) -> GMWorldStateEngine:
    """Construct the playable tavern vertical slice.

    Returns the engine directly: `.resolve`, `.bodies`, `.its`,
    `.event_log`, `.start_round`, `.npc_reaction`.
    """
    env = tavern_environment()
    its = tavern_its()
    gm = GMWorldStateEngine(env, seed=seed, its=its)

    roster = [
        make_body("barkeeper", hp=10, ac=8, str_=12, zone="bar",
                  inventory=["key", "mug"]),
        make_body("bard", hp=6, ac=9, dex=13, zone="hearth",
                  inventory=["mug"]),
        make_body("tense_stranger", hp=8, ac=7, str_=14, zone="private_booth",
                  inventory=["sword", "coins"]),
        make_body("regular_1", hp=7, ac=9, zone="common_room",
                  inventory=[]),
        make_body("regular_2", hp=6, ac=9, zone="common_room",
                  inventory=[]),
        make_body("traveler", hp=12, ac=8, zone="door_exterior",
                  inventory=["coin", "dagger"]),
    ]
    for body in roster:
        gm.register_body(body)

    # Barkeeper's institutional position (idempotent with tavern_its seed).
    its.standing["barkeeper"] = Standing.STAFF
    its.authority_roles.setdefault("barkeeper", set()).add(ROLE_ROOM_AUTHORITY)
    return gm
