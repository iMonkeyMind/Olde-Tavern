"""Physical body state — GM World State Engine Phase 1.

Residual-honest. Lives only in the GM World State Engine.
Never writes into Living Engine pure state. Discrete fields only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Condition(Enum):
    NORMAL = "normal"
    WOUNDED = "wounded"
    INCAPACITATED = "incapacitated"
    DEAD = "dead"
    RESTRAINED = "restrained"
    UNCONSCIOUS = "unconscious"


@dataclass
class Body:
    """Per-agent physical body (handoff §2.1).

    HP / AC / abilities / condition / zone / inventory.
    Original D&D descending AC. Ability scores 3–18.
    """
    agent_id: str
    hp: int
    max_hp: int
    ac: int                          # descending (OD&D)
    str: int = 10
    int: int = 10
    wis: int = 10
    dex: int = 10
    con: int = 10
    cha: int = 10
    condition: Condition = Condition.NORMAL
    following: object = None  # discrete: leader agent_id or None
    zone: str = "common_room"
    inventory: List[str] = field(default_factory=list)

    @property
    def can_act(self) -> bool:
        return self.condition in (Condition.NORMAL, Condition.WOUNDED)

    @property
    def restrained(self) -> bool:
        return self.condition == Condition.RESTRAINED

    @property
    def can_speak(self) -> bool:
        return self.condition not in (Condition.DEAD, Condition.INCAPACITATED, Condition.UNCONSCIOUS)

    ABILITY_NAMES = ("str", "int", "wis", "dex", "con", "cha")

    def ability(self, name) -> int:
        """Score for a named ability. Unknown or non-string names read as 10
        (average) — never arbitrary attribute reflection."""
        if not isinstance(name, str):
            return 10
        key = name.strip().lower().rstrip("_")
        if key not in self.ABILITY_NAMES:
            return 10
        return getattr(self, key)

    def ability_mod(self, name: str) -> int:
        """Original D&D-style modifier from ability score."""
        score = self.ability(name)
        if score <= 3:
            return -3
        if score <= 5:
            return -2
        if score <= 8:
            return -1
        if score <= 12:
            return 0
        if score <= 15:
            return 1
        if score <= 17:
            return 2
        return 3

    def apply_damage(self, amount: int, lethal: bool = True) -> Condition:
        """Apply damage and update condition. Returns the new condition."""
        if self.condition == Condition.DEAD:
            return Condition.DEAD
        self.hp = max(self.hp - amount, -10 if lethal else 0)
        if self.hp <= 0 and lethal:
            self.condition = Condition.DEAD
        elif self.hp <= 0:
            self.condition = Condition.INCAPACITATED
        elif self.hp <= self.max_hp // 2:
            self.condition = Condition.WOUNDED
        else:
            if self.condition not in (Condition.RESTRAINED, Condition.UNCONSCIOUS):
                self.condition = Condition.NORMAL
        return self.condition

    def heal(self, amount: int) -> Condition:
        if self.condition == Condition.DEAD:
            return Condition.DEAD
        self.hp = min(self.hp + amount, self.max_hp)
        if self.hp > 0 and self.condition in (Condition.INCAPACITATED, Condition.UNCONSCIOUS):
            self.condition = Condition.WOUNDED if self.hp <= self.max_hp // 2 else Condition.NORMAL
        elif self.hp > self.max_hp // 2 and self.condition == Condition.WOUNDED:
            self.condition = Condition.NORMAL
        return self.condition


def make_body(agent_id: str, *, hp: int = 8, ac: int = 9,
              str_: int = 10, dex: int = 10, con: int = 10,
              zone: str = "common_room",
              inventory: Optional[List[str]] = None) -> Body:
    """Convenience constructor for the minimal tavern roster."""
    return Body(
        agent_id=agent_id,
        hp=hp, max_hp=hp, ac=ac,
        str=str_, dex=dex, con=con,
        zone=zone,
        inventory=list(inventory or []),
    )
