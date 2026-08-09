"""Tavern environment state — GM World State Engine Phase 1.

Zones, doors, objects. Residual-honest. Discrete only.
Aligned to the contracts expected by engine.py.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


DEFAULT_ZONES = (
    "common_room",
    "bar",
    "hearth",
    "private_booth",
    "door_exterior",
)


@dataclass
class Door:
    door_id: str
    from_zone: str
    to_zone: str
    open: bool = True
    locked: bool = False
    key_item: Optional[str] = None

    @property
    def between(self) -> Tuple[str, str]:
        return (self.from_zone, self.to_zone)


@dataclass
class Environment:
    """Tavern zone / object graph (handoff §2.2, §5).

    objects is zone_id -> list of item ids (matches engine take logic).
    """
    zones: List[str] = field(default_factory=lambda: list(DEFAULT_ZONES))
    doors: Dict[str, Door] = field(default_factory=dict)
    objects: Dict[str, List[str]] = field(default_factory=dict)  # zone -> [item_id]
    # discrete per-object condition; missing key means "intact". Ids are
    # NEVER created or destroyed by conditions (item multiset conserved).
    object_conditions: Dict[str, str] = field(default_factory=dict)
    noise: str = "quiet"
    light: str = "dim"
    alert_level: int = 0

    def condition_of(self, obj: str) -> str:
        return self.object_conditions.get(obj, "intact")

    def set_condition(self, obj: str, condition: str) -> None:
        if condition == "intact":
            self.object_conditions.pop(obj, None)
        else:
            self.object_conditions[obj] = condition

    def zone_of_object(self, obj: str) -> Optional[str]:
        for z, items in self.objects.items():
            if obj in items:
                return z
        return None

    def adjacent(self, zone_a: str, zone_b: str) -> bool:
        if zone_a == zone_b:
            return True
        for d in self.doors.values():
            if set(d.between) == {zone_a, zone_b}:
                return True
        return False

    def door_between(self, zone_a: str, zone_b: str) -> Optional[Door]:
        for d in self.doors.values():
            if set(d.between) == {zone_a, zone_b}:
                return d
        return None

    def passage_open(self, from_zone: str, to_zone: str) -> tuple:
        if from_zone == to_zone:
            return True, "already_there"
        d = self.door_between(from_zone, to_zone)
        if d is None:
            return False, "not_adjacent"
        if d.locked:
            return False, "door_locked"
        if not d.open:
            return False, "door_closed"
        return True, "ok"

    def can_move(self, from_zone: str, to_zone: str) -> tuple:
        return self.passage_open(from_zone, to_zone)


def tavern_environment() -> Environment:
    """Minimal starting tavern map for the vertical slice."""
    env = Environment()
    env.doors = {
        "front_door": Door("front_door", "common_room", "door_exterior",
                           open=True, locked=False),
        "booth_curtain": Door("booth_curtain", "common_room", "private_booth",
                              open=True, locked=False, key_item="key"),
        "bar_hatch": Door("bar_hatch", "common_room", "bar",
                          open=True, locked=False),
        "hearth_arch": Door("hearth_arch", "common_room", "hearth",
                            open=True, locked=False),
    }
    # zone -> item ids present there
    env.objects = {
        "common_room": ["chair_1"],
        "bar": ["mug_1", "mug_2", "bottle", "spare_key"],
        "hearth": ["hearth_fire"],
        "private_booth": [],
        "door_exterior": [],
    }
    return env
