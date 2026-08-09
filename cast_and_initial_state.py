"""Named cast + starting Authority facts — Charming Tavern (build docx §5).

Presentation-adjacent configuration ONLY. This module:
  * registers the named cast as GM bodies (Authority state),
  * sets ITS standing / ownership / roles / lore-facts for the named cast,
  * spawns each NPC as a Living Knot on one of the 16 locked rotations.

It invents no pure operators, no mechanics, and no continuous magnitudes.
Pure Stage-1 freezes absolute: knots are spawned only through the locked
Router registry surface. Optional Fi surface enrichment is passed only as
non-load-bearing surface (never read by pure rules).
"""

from __future__ import annotations

import os
import sys
from typing import Dict, Optional

ROOT = os.path.dirname(os.path.abspath(__file__))
for p in (ROOT, os.path.join(ROOT, "tavern_slice")):
    if p not in sys.path:
        sys.path.insert(0, p)

from real_gm_adapter import RealGM                                # noqa: E402
from gm_world_state_engine.body import make_body                  # noqa: E402
from gm_world_state_engine.its import (                           # noqa: E402
    Standing, AlertLevel,
    ROLE_ROOM_AUTHORITY,
    FACT_BOOTH_RESERVED_FOR, FACT_WEAPONS_POLICY, FACT_SERVICE_POLICY,
    FACT_LAST_CALL_ACTIVE, WEAPONS_POLICY_NO_DRAWN_COMMON,
    SERVICE_POLICY_REFUSE_BARRED,
)

TRAVELER = "traveler"

# --------------------------------------------------------------------------
# Named cast (docx §5.2) with locked Model A rotations chosen for social
# coverage. Rotations come only from the definitive 16 stacks.
# --------------------------------------------------------------------------
CAST: Dict[str, Dict] = {
    "merrick": dict(display="Merrick", role="innkeeper", tim="lse",
                    zone="bar", hp=10, ac=8, str_=12,
                    inventory=["key", "mug"], standing=Standing.STAFF),
    "lila":    dict(display="Lila", role="barmaid", tim="ese",
                    zone="common_room", hp=7, ac=9, dex=12,
                    inventory=["tray"], standing=Standing.STAFF),
    "tomas":   dict(display="Tomas", role="retired soldier", tim="lsi",
                    zone="common_room", hp=9, ac=7, str_=14,
                    inventory=["dagger"], standing=Standing.GUEST),
    "brin":    dict(display="Brin", role="wandering fiddler", tim="iee",
                    zone="hearth", hp=6, ac=9, dex=13,
                    inventory=["fiddle"], standing=Standing.GUEST,
                    surface={"kappa": 0.7, "style_pole": "positivist"}),
    "old_nan": dict(display="Old Nan", role="widow by the hearth", tim="eii",
                    zone="hearth", hp=5, ac=9,
                    inventory=["shawl"], standing=Standing.GUEST,
                    surface={"kappa": 0.4, "style_pole": "positivist"}),
    "garrick": dict(display="Garrick", role="merchant", tim="lie",
                    zone="private_booth", hp=8, ac=8,
                    inventory=["coins", "ledger"], standing=Standing.GUEST),
    # Complementary local pair (dual rotations); they talk mostly to each
    # other until the traveler earns notice.
    "wat":     dict(display="Wat", role="local", tim="ile",
                    zone="common_room", hp=7, ac=9, inventory=["mug"],
                    standing=Standing.KNOWN_REGULAR),
    "pell":    dict(display="Pell", role="local", tim="sei",
                    zone="common_room", hp=7, ac=9, inventory=[],
                    standing=Standing.KNOWN_REGULAR),
}

DISPLAY = {aid: c["display"] for aid, c in CAST.items()}
DISPLAY[TRAVELER] = "you"


def build_gm(seed: Optional[int] = 42) -> RealGM:
    """Real GM populated with the named cast. Discrete Authority facts only."""
    gm = RealGM(seed=seed)

    for aid, c in CAST.items():
        gm.engine.register_body(make_body(
            aid, hp=c["hp"], ac=c["ac"],
            str_=c.get("str_", 10), dex=c.get("dex", 10),
            zone=c["zone"], inventory=list(c["inventory"])))
    gm.engine.register_body(make_body(
        TRAVELER, hp=8, ac=8, zone="door_exterior", inventory=["coin"]))

    # ITS — standing, roles, ownership for the named cast.
    its = gm.its
    its.standing = {aid: c["standing"] for aid, c in CAST.items()}
    its.standing[TRAVELER] = Standing.UNKNOWN
    its.authority_roles = {"merrick": {ROLE_ROOM_AUTHORITY}}
    its.ownership = {
        "key": "merrick", "spare_key": "merrick", "private_booth": "merrick",
        "mug": "merrick", "tray": "lila", "coins": "garrick",
        "ledger": "garrick", "dagger": "tomas", "fiddle": "brin",
        "shawl": "old_nan",
    }
    its.alert = AlertLevel.CALM
    its.lore_facts = {
        FACT_BOOTH_RESERVED_FOR: "garrick",
        FACT_WEAPONS_POLICY: WEAPONS_POLICY_NO_DRAWN_COMMON,
        FACT_SERVICE_POLICY: SERVICE_POLICY_REFUSE_BARRED,
        FACT_LAST_CALL_ACTIVE: False,
    }

    # Environment objects — mild scarcity: a few ales at the bar, loose
    # furniture in the common room, darts by the board.
    gm.env.objects.setdefault("bar", [])
    gm.env.objects["bar"] += ["ale_1", "ale_2", "ale_3"]
    gm.env.objects.setdefault("common_room", [])
    for it in ("chair_1", "chair_2", "dart_1", "stool_1", "stool_2",
               "table_1", "table_2", "bench_1", "keg_1"):
        if it not in gm.env.objects["common_room"]:
            gm.env.objects["common_room"].append(it)

    # Roster is complete; RealGM must not overwrite it with the generic one.
    gm._roster_built = True
    # Gygax layer: what searching can find (revealed into plain sight
    # by a successful WIS search; conserved like every other object)
    gm.env.hidden = {"hearth": ["lost_ring"],
                     "private_booth": ["torn_note"]}
    return gm


def spawn_knots(adapter) -> None:
    """Spawn each named NPC as a Living Knot on its locked rotation, via the
    locked Router registry only. Traveler gets NO kernel (pure external
    Authority input, docx §3.6)."""
    for aid, c in CAST.items():
        adapter.register_knot(aid, c["tim"], c.get("surface"))
