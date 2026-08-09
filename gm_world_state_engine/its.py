"""GM World State Engine — ITS enrichment, Phase 1: institutional state.

ITS = the formal organization of the physical world: house rules, ownership,
authority roles, standing, institutional alert level (ITS handoff §2).

Discrete values only. No continuous reputation, no personality, no narrative.
Lives only inside the GM World State Engine. (ITS handoff §1, §6.)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, Set


class Standing(str, Enum):
    """Formal institutional status only (ITS §2.4)."""
    UNKNOWN = "unknown"
    GUEST = "guest"
    KNOWN_REGULAR = "known_regular"
    BARRED = "barred"
    STAFF = "staff"


class AlertLevel(str, Enum):
    """Systemic state of the room as an institution (ITS §2.5)."""
    CALM = "calm"
    TENSE = "tense"
    ALERT = "alert"
    LOCKED_DOWN = "locked_down"


ALERT_ORDER = [AlertLevel.CALM, AlertLevel.TENSE, AlertLevel.ALERT,
               AlertLevel.LOCKED_DOWN]

# Known house-rule ids (ITS §2.1). A rule is active iff present in the set.
RULE_NO_FIGHTING_COMMON_ROOM = "no_fighting_in_common_room"
RULE_PRIVATE_BOOTH_REQUIRES_KEY = "private_booth_requires_key"
RULE_NO_WEAPONS_DRAWN = "no_weapons_drawn"
RULE_LAST_CALL = "last_call"

# Authority role ids (ITS §2.3).
ROLE_ROOM_AUTHORITY = "room_authority"

# Institutional acts a room_authority may perform (ITS §2.3).
AUTHORITY_ACTS = ("bar", "unbar", "refuse_service", "demand_order", "lock_door")

# Lore-fact keys used by the tavern slice (Lore handoff §2.1, §6).
FACT_BOOTH_RESERVED_FOR = "private_booth_reserved_for"
FACT_WEAPONS_POLICY = "weapons_policy"
FACT_SERVICE_POLICY = "service_policy"
FACT_LAST_CALL_ACTIVE = "last_call_active"
FACT_LAST_FIGHT_TURN = "last_fight_turn"
FACT_WILL_NOT_SERVE = "barkeeper_will_not_serve"

# Discrete policy values these facts may take.
WEAPONS_POLICY_NO_DRAWN_COMMON = "no_drawn_weapons_in_common_room"
SERVICE_POLICY_REFUSE_BARRED = "barkeeper_refuses_barred"

# Items that count as bar service for the service/last-call policies.
DRINK_ITEMS = ("mug", "bottle")


@dataclass
class ITSState:
    house_rules: Set[str] = field(default_factory=set)
    # object_id or zone_id -> agent_id (ITS §2.2)
    ownership: Dict[str, str] = field(default_factory=dict)
    # agent_id -> set of role ids (ITS §2.3)
    authority_roles: Dict[str, Set[str]] = field(default_factory=dict)
    # agent_id -> Standing (ITS §2.4)
    standing: Dict[str, Standing] = field(default_factory=dict)
    alert: AlertLevel = AlertLevel.CALM
    # Lore-as-fact registry (Lore handoff §2): discrete, key-addressable
    # records only — string keys, scalar or simple list/map values.
    # NEVER free-form narrative, personality scores, or generated prose.
    lore_facts: Dict[str, object] = field(default_factory=dict)

    # -- queries (pure) -------------------------------------------------------

    def rule_active(self, rule: str) -> bool:
        return rule in self.house_rules

    def owner_of(self, thing: str) -> Optional[str]:
        return self.ownership.get(thing)

    def has_role(self, agent_id: str, role: str) -> bool:
        return role in self.authority_roles.get(agent_id, set())

    def standing_of(self, agent_id: str) -> Standing:
        return self.standing.get(agent_id, Standing.UNKNOWN)

    def fact(self, key: str, default=None):
        return self.lore_facts.get(key, default)


def tavern_its() -> ITSState:
    """Initial ITS state for the minimal tavern slice (ITS §4 Phase 1)."""
    its = ITSState()
    its.house_rules = {RULE_NO_FIGHTING_COMMON_ROOM,
                       RULE_PRIVATE_BOOTH_REQUIRES_KEY}
    its.ownership = {
        "key": "barkeeper",
        "spare_key": "barkeeper",  # bar-counter copy; distinct item id
        "private_booth": "barkeeper",
        "coins": "tense_stranger",
        "sword": "tense_stranger",
    }
    its.authority_roles = {"barkeeper": {ROLE_ROOM_AUTHORITY}}
    its.standing = {
        "barkeeper": Standing.STAFF,
        "regular_1": Standing.KNOWN_REGULAR,
        "regular_2": Standing.KNOWN_REGULAR,
        "tense_stranger": Standing.GUEST,
        "traveler": Standing.UNKNOWN,
    }
    its.alert = AlertLevel.CALM
    # Minimal seed facts (Lore handoff §6). Discrete operational records only.
    its.lore_facts = {
        FACT_BOOTH_RESERVED_FOR: "tense_stranger",
        FACT_WEAPONS_POLICY: WEAPONS_POLICY_NO_DRAWN_COMMON,
        FACT_SERVICE_POLICY: SERVICE_POLICY_REFUSE_BARRED,
        FACT_LAST_CALL_ACTIVE: False,
    }
    return its
