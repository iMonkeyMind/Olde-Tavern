"""Real GM adapter — residual-honest bridge from Phase 1 physical GM
to the orchestrator Protocol.

Owns bodies + environment + ITS + lore. Emits discrete outcome events only.
Never generates NPC intentions. Never writes pure Stage-1 state.
"""

from __future__ import annotations

import sys
import os
from typing import Any, Dict, List, Optional, Sequence

# Package roots
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from gm_world_state_engine.body import Body, Condition, make_body
from gm_world_state_engine.environment import tavern_environment, Environment
from gm_world_state_engine.its import tavern_its, ITSState, Standing, AlertLevel
from gm_world_state_engine.engine import GMWorldStateEngine


class RealGM:
    """Satisfies orchestrator GMWorldStateEngine Protocol with the real
    Phase 1 + ITS + lore engine. Same-seed reconstructible.
    """

    def __init__(self, seed: Optional[int] = 42):
        self.env = tavern_environment()
        self.its = tavern_its()
        self.engine = GMWorldStateEngine(self.env, seed=seed, its=self.its)
        self._seed = seed
        self._roster_built = False

    def build_default_roster(self) -> None:
        """Minimal playable tavern roster (handoff §5.2)."""
        if self._roster_built:
            return
        bodies = [
            make_body("barkeeper", hp=10, ac=8, str_=12, zone="bar",
                      inventory=["key", "mug"]),
            make_body("bard", hp=6, ac=9, dex=13, zone="hearth",
                      inventory=["mug"]),
            make_body("tense_stranger", hp=8, ac=7, str_=14, zone="private_booth",
                      inventory=["dagger"]),
            make_body("regular_1", hp=7, ac=9, zone="common_room",
                      inventory=[]),
            make_body("regular_2", hp=6, ac=9, zone="common_room",
                      inventory=[]),
            make_body("traveler", hp=8, ac=8, zone="door_exterior",
                      inventory=["coin"]),
        ]
        for b in bodies:
            self.engine.register_body(b)
        # staff standing for barkeeper (already set in tavern_its, but ensure)
        self.its.standing["barkeeper"] = Standing.STAFF
        self.its.authority_roles.setdefault("barkeeper", set()).add("room_authority")
        self._roster_built = True

    def resolve(self, intention: Dict[str, Any]) -> Sequence[Dict[str, Any]]:
        if not self._roster_built:
            self.build_default_roster()
        return list(self.engine.resolve(intention))

    def start_round(self, agent_ids=None, **kwargs) -> Sequence[Dict[str, Any]]:
        if not self._roster_built:
            self.build_default_roster()
        return list(self.engine.start_round(agent_ids))

    def npc_reaction(self, agent_id: str, *args, **kwargs) -> Sequence[Dict[str, Any]]:
        if not self._roster_built:
            self.build_default_roster()
        return list(self.engine.npc_reaction(agent_id))

    # Inspect helpers for acceptance / play
    def body(self, agent_id: str) -> Optional[Body]:
        return self.engine.bodies.get(agent_id)

    def pure_view_physical(self) -> Dict[str, Any]:
        """Discrete physical snapshot — never continuous magnitudes as identity."""
        return {
            aid: {
                "hp": b.hp,
                "max_hp": b.max_hp,
                "ac": b.ac,
                "condition": b.condition.value,
                "zone": b.zone,
                "inventory": list(b.inventory),
            }
            for aid, b in self.engine.bodies.items()
        }
