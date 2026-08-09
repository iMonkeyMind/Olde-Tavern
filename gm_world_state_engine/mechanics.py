"""Thin original-D&D resolution — GM World State Engine Phase 2.

OD&D / Basic lineage only. No 5e skill list. Discrete rolls, discrete outcomes.
Residual-honest. Never invents continuous magnitudes or narrative.
"""

from __future__ import annotations

import random
from typing import Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .body import Body


# weapon_id -> (damage_die, number_of_dice, lethal_drawn)
# lethal_drawn = True means the weapon counts as "drawn lethal" for house rules
WEAPON_DAMAGE = {
    "fist":   (3, 1, False),
    "mug":    (4, 1, False),
    "bottle": (4, 1, True),
    "chair":  (6, 1, False),
    "dagger": (4, 1, True),
    "sword":  (8, 1, True),
    "club":   (6, 1, False),
}


class Dice:
    """Seeded RNG so same seed → identical resolution streams."""
    def __init__(self, seed: Optional[int] = None):
        self._rng = random.Random(seed)

    def d(self, sides: int) -> int:
        return self._rng.randint(1, sides)

    def roll(self, n: int, sides: int) -> int:
        return sum(self.d(sides) for _ in range(n))


def resolve_attack(dice: Dice, attacker: "Body", target: "Body",
                   weapon: Optional[str] = None) -> Dict:
    """d20 + melee/missile mod vs descending AC. Original D&D feel.

    Returns discrete result dict; never continuous magnitudes as identity.
    """
    wpn = weapon if weapon in WEAPON_DAMAGE else "fist"
    die, n_dice, lethal = WEAPON_DAMAGE[wpn]

    # Simple: STR mod for melee-ish, DEX for thrown/improvised reach
    mod = attacker.ability_mod("str")
    roll = dice.d(20) + mod
    # Descending AC: need to meet or beat (20 - AC) style simplification
    # Classic: lower AC is better. We treat "needed" as 20 - AC for clarity.
    needed = 20 - target.ac
    hit = roll >= needed

    result = {
        "hit": hit,
        "roll": roll,
        "needed": needed,
        "weapon": wpn,
        "lethal": lethal,
        "damage": 0,
    }
    if hit:
        result["damage"] = dice.roll(n_dice, die) + max(0, attacker.ability_mod("str"))
        result["damage"] = max(1, result["damage"])
    return result


def resolve_thrown(dice: Dice, attacker: "Body", target: "Body",
                   item: str) -> Dict:
    """Thrown improvised missile — original-D&D ruling. d20 + DEX mod vs
    descending AC; improvised damage d3 (mugs, bottles, darts, whatever is
    to hand). Discrete result only."""
    mod = attacker.ability_mod("dex")
    roll = dice.d(20) + mod
    needed = 20 - target.ac
    hit = roll >= needed
    result = {"hit": hit, "roll": roll, "needed": needed,
              "item": item, "lethal": False, "damage": 0}
    if hit:
        result["damage"] = max(1, dice.d(3))
    return result


def open_doors_check(dice: Dice, body: "Body") -> Dict:
    """Original open-doors style (STR)."""
    roll = dice.d(6)
    # Classic: open doors on 1-2 (or better with high STR). Simplified.
    target = 2 + max(0, body.ability_mod("str"))
    success = roll <= target
    return {"success": success, "roll": roll, "target": target}


def ability_check(dice: Dice, body: "Body", ability: str = "STR") -> Dict:
    """Simple ability check: roll d20 under or equal to the score (old-school)."""
    score = body.ability(ability)
    roll = dice.d(20)
    success = roll <= score
    return {"success": success, "roll": roll, "score": score, "ability": ability}


def saving_throw(dice: Dice, body: "Body", category: str = "trap") -> Dict:
    """Minimal save set for tavern hazards. Original categories simplified.

    Categories used: death, wands, paralysis, breath, spells, trap, fire, shove.
    Target numbers are rough Basic equivalents for a low-level character.
    """
    if not isinstance(category, str):
        category = "trap"  # non-string categories fall back to the default
    # Base targets (lower is harder). CON/DEX/WIS can help.
    bases = {
        "death": 12, "wands": 13, "paralysis": 14, "breath": 15,
        "spells": 16, "trap": 14, "fire": 15, "shove": 13,
    }
    target = bases.get(category, 14)
    # Small ability help
    if category in ("death", "paralysis"):
        target -= body.ability_mod("con")
    elif category in ("trap", "shove", "breath"):
        target -= body.ability_mod("dex")
    elif category == "spells":
        target -= body.ability_mod("wis")

    roll = dice.d(20)
    success = roll >= target
    return {
        "category": category,
        "success": success,
        "roll": roll,
        "target": target,
    }


def roll_initiative(dice: Dice, agent_ids: List[str]) -> List[str]:
    """Individual d6 initiative. Higher goes first. Stable within ties by id."""
    scored = [(dice.d(6), aid) for aid in agent_ids]
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [aid for _, aid in scored]


def roll_reaction(dice: Dice, body: "Body") -> Dict:
    """Original 2d6 reaction table. Discrete result only.

    The Living Engine still decides the actual intention; this only reports
    the systemic reaction roll result.
    """
    total = dice.d(6) + dice.d(6)
    # Classic bands
    if total <= 2:
        result = "hostile_attack"
    elif total <= 5:
        result = "hostile"
    elif total <= 8:
        result = "uncertain"
    elif total <= 11:
        result = "friendly"
    else:
        result = "enthusiastic"
    return {"result": result, "total": total}
