"""GM World State Engine — physical + ITS + lore substrate.

Residual-honest. Separate from Living Engine. Discrete outcomes only.
"""

from .body import Body, Condition, make_body
from .environment import Environment, Door, tavern_environment, DEFAULT_ZONES
from .tavern import build_tavern_slice
from .engine import GMWorldStateEngine
from .its import ITSState, tavern_its
from .mechanics import (
    Dice, WEAPON_DAMAGE,
    resolve_attack, open_doors_check, ability_check,
    saving_throw, roll_initiative, roll_reaction,
)

__all__ = [
    "build_tavern_slice", "GMWorldStateEngine", "ITSState", "tavern_its",
    "Body", "Condition", "make_body",
    "Environment", "Door", "tavern_environment", "DEFAULT_ZONES",
    "Dice", "WEAPON_DAMAGE",
    "resolve_attack", "open_doors_check", "ability_check",
    "saving_throw", "roll_initiative", "roll_reaction",
]
