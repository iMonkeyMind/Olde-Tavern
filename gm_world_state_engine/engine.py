"""GM World State Engine — Phases 3 & 4: intention receiver and outcome emitter.

The ONLY contract with the Living Engine and the Player (handoff §4):

  input : formal intentions  {agent, intend, ...}
  output: discrete outcome events (dicts) — nothing else flows back

This engine NEVER generates intentions, never interprets personality, and
never writes continuous narrative into anything. It resolves physical
actions against current world state only. (Handoff §1, §7, §8.)
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .body import Body, Condition
from .environment import Environment
from . import mechanics
from .mechanics import Dice
from .its import (
    ITSState, Standing, AlertLevel, ALERT_ORDER, AUTHORITY_ACTS,
    ROLE_ROOM_AUTHORITY, RULE_NO_FIGHTING_COMMON_ROOM,
    RULE_PRIVATE_BOOTH_REQUIRES_KEY, RULE_NO_WEAPONS_DRAWN,
    FACT_BOOTH_RESERVED_FOR, FACT_WEAPONS_POLICY, FACT_SERVICE_POLICY,
    FACT_LAST_CALL_ACTIVE, FACT_LAST_FIGHT_TURN, FACT_WILL_NOT_SERVE,
    WEAPONS_POLICY_NO_DRAWN_COMMON, SERVICE_POLICY_REFUSE_BARRED,
    DRINK_ITEMS,
)


def _ident(value):
    """Identifier fields (agent, target, door, item source, act, weapon)
    must be strings. Anything else — including unhashable dicts/lists —
    safely reads as None so lookups miss instead of raising."""
    return value if isinstance(value, str) else None


class GMWorldStateEngine:
    def __init__(self, environment: Environment, seed: Optional[int] = None,
                 its: Optional[ITSState] = None):
        self.env = environment
        self.dice = Dice(seed)
        self.bodies: Dict[str, Body] = {}
        self.event_log: List[Dict] = []  # every discrete event ever emitted
        self.turn_order: List[str] = []
        self.its = its if its is not None else ITSState()
        self.turn = 0  # discrete turn index (one resolve() = one turn)

    # -- roster ---------------------------------------------------------------

    def register_body(self, body: Body) -> None:
        """Register a physical body. Intentions for it live elsewhere:
        Living Engine (NPCs) or Player (Traveler)."""
        self.bodies[body.agent_id] = body

    # -- Phase 4: outcome emitter --------------------------------------------

    def _emit(self, event: Dict) -> Dict:
        self.event_log.append(event)
        return event

    # -- Phase 3: intention receiver -----------------------------------------

    def resolve(self, intention: Dict) -> List[Dict]:
        """Resolve one formal intention. Returns discrete outcome events only.

        Recognized intentions (handoff §4.1):
          {agent, intend: "attack", target, weapon?}
          {agent, intend: "move", to_zone}
          {agent, intend: "take", item, from?}         # from = zone|agent id
          {agent, intend: "open_door" | "force_door", door}
          {agent, intend: "speak", content}
          {agent, intend: "task", ability}
          {agent, intend: "save", category}            # GM-invoked hazards
        """
        if not isinstance(intention, dict):
            self.turn += 1
            return [self._emit({"invalid": True, "agent": None,
                                "reason": "malformed_intention"})]
        agent_id = _ident(intention.get("agent"))
        self.turn += 1
        body = self.bodies.get(agent_id)
        if body is None:
            return [self._emit({"invalid": True, "agent": agent_id,
                                "reason": "unknown_agent"})]
        kind = _ident(intention.get("intend"))
        handler = {
            "attack": self._intend_attack,
            "move": self._intend_move,
            "take": self._intend_take,
            "open_door": self._intend_open_door,
            "force_door": self._intend_force_door,
            "speak": self._intend_speak,
            "task": self._intend_task,
            "save": self._intend_save,
            "authority_act": self._intend_authority_act,
            "recover": self._intend_recover,
            "follow": self._intend_follow,
            "give": self._intend_give,
            "examine": self._intend_examine,
            "search": self._intend_search,
            "close_door": self._intend_close_door,
            "rest": self._intend_rest,
            "consume": self._intend_consume,
            "assist": self._intend_assist,
            "unfollow": self._intend_unfollow,
            "drop": self._intend_drop,
            "throw": self._intend_throw,
            "interact": self._intend_interact,
        }.get(kind)
        if handler is None:
            return [self._emit({"invalid": True, "agent": agent_id,
                                "reason": f"unknown_intention:{kind}"})]
        return handler(body, intention)

    # -- individual resolvers -------------------------------------------------

    def _blocked_actor(self, body: Body) -> Optional[Dict]:
        if not body.can_act:
            return {"action_blocked": True, "agent": body.agent_id,
                    "reason": body.condition.value}
        return None

    # -- ITS constraint gates (ITS handoff §3.1, Phase 2) ---------------------
    # Checked BEFORE physical resolution. Emit action_blocked and stop.

    def _its_gate_attack(self, body: Body, weapon: Optional[str]) -> Optional[Dict]:
        if (self.its.rule_active(RULE_NO_FIGHTING_COMMON_ROOM)
                and body.zone == "common_room"):
            return {"action_blocked": True, "agent": body.agent_id,
                    "reason": "house_rule",
                    "rule": RULE_NO_FIGHTING_COMMON_ROOM}
        wpn = weapon if weapon in mechanics.WEAPON_DAMAGE else "fist"
        lethal_drawn = mechanics.WEAPON_DAMAGE[wpn][2]
        if self.its.rule_active(RULE_NO_WEAPONS_DRAWN) and lethal_drawn:
            return {"action_blocked": True, "agent": body.agent_id,
                    "reason": "house_rule",
                    "rule": RULE_NO_WEAPONS_DRAWN}
        # lore-fact constraint (Lore §3.1): weapons policy
        if (self.its.fact(FACT_WEAPONS_POLICY) == WEAPONS_POLICY_NO_DRAWN_COMMON
                and body.zone == "common_room" and lethal_drawn):
            return {"action_blocked": True, "agent": body.agent_id,
                    "reason": "lore_fact", "fact_key": FACT_WEAPONS_POLICY,
                    "value": WEAPONS_POLICY_NO_DRAWN_COMMON}
        return None

    def _its_gate_move(self, body: Body, dest: str) -> Optional[Dict]:
        # barred agents may not enter the establishment (ITS §3.1)
        if (self.its.standing_of(body.agent_id) == Standing.BARRED
                and dest not in ("door_exterior", "common_room")):
            # SOFT-STANDING fix: the barred may stand in the common room
            # under the house's eye (amends stay reachable); the bar,
            # booth, and hearth comforts stay closed to them.
            return {"action_blocked": True, "agent": body.agent_id,
                    "reason": "standing", "standing": Standing.BARRED.value}
        # restricted zone: private booth requires key, ownership, or authority.
        # A reservation lore-fact LICENSES the reserved agent (Lore §3.1):
        # they enter without key; the ownership gate still applies to others.
        if (dest == "private_booth"
                and self.its.rule_active(RULE_PRIVATE_BOOTH_REQUIRES_KEY)):
            if self.its.fact(FACT_BOOTH_RESERVED_FOR) == body.agent_id:
                return None  # fact licenses the act
            owner = self.its.owner_of("private_booth")
            allowed = (
                body.agent_id == owner
                or self.its.has_role(body.agent_id, ROLE_ROOM_AUTHORITY)
                or "key" in body.inventory
            )
            if not allowed:
                return {"action_blocked": True, "agent": body.agent_id,
                        "reason": "ownership", "zone": dest}
        return None

    def _its_gate_take(self, body: Body, item: str, source: str) -> Optional[Dict]:
        # lore-fact constraints on bar service (Lore §3.1)
        if source == "bar" and (item in DRINK_ITEMS or
                                any(str(item).startswith(p)
                                    for p in DRINK_ITEMS + ("ale",))):
            if (self.its.fact(FACT_SERVICE_POLICY) == SERVICE_POLICY_REFUSE_BARRED
                    and self.its.standing_of(body.agent_id) == Standing.BARRED):
                return {"action_blocked": True, "agent": body.agent_id,
                        "reason": "lore_fact",
                        "fact_key": FACT_SERVICE_POLICY, "item": item}
            if self.its.fact(FACT_LAST_CALL_ACTIVE) is True:
                return {"action_blocked": True, "agent": body.agent_id,
                        "reason": "lore_fact",
                        "fact_key": FACT_LAST_CALL_ACTIVE, "item": item}
        owner = self.its.owner_of(item)
        if owner is None or owner == body.agent_id:
            return None
        # taking another agent's lawful property is blocked while the owner
        # can still assert it; if the owner cannot act, the physical take may
        # proceed and the ownership map records the seizure (ITS §3.2).
        owner_body = self.bodies.get(owner)
        if owner_body is not None and owner_body.can_act:
            return {"action_blocked": True, "agent": body.agent_id,
                    "reason": "ownership", "item": item, "owner": owner}
        return None

    # -- ITS updates (ITS handoff §3.2, Phase 3) ------------------------------
    # Applied AFTER successful physical/authority events. Discrete only.

    def _its_set_alert(self, level: AlertLevel) -> List[Dict]:
        if level == self.its.alert:
            return []
        old = self.its.alert
        self.its.alert = level
        return [self._emit({"alert_changed": True, "old": old.value,
                            "new": level.value})]

    def _its_raise_alert(self, floor: AlertLevel) -> List[Dict]:
        if ALERT_ORDER.index(self.its.alert) >= ALERT_ORDER.index(floor):
            return []
        return self._its_set_alert(floor)

    def _its_set_standing(self, agent_id: str, new: Standing) -> List[Dict]:
        old = self.its.standing_of(agent_id)
        if old == new:
            return []
        self.its.standing[agent_id] = new
        return [self._emit({"standing_changed": True, "agent": agent_id,
                            "old": old.value, "new": new.value})]

    def _its_set_owner(self, thing: str, new_owner: Optional[str]) -> List[Dict]:
        old = self.its.owner_of(thing)
        if old == new_owner:
            return []
        if new_owner is None:
            self.its.ownership.pop(thing, None)
        else:
            self.its.ownership[thing] = new_owner
        return [self._emit({"ownership_changed": True, "object": thing,
                            "old_owner": old, "new_owner": new_owner})]

    # -- lore-fact updates (Lore handoff §3.2, Phase 3) -----------------------
    # Discrete records only. Every change is a logged event.

    def _lore_set(self, key: str, value) -> List[Dict]:
        if key in self.its.lore_facts:
            old = self.its.lore_facts[key]
            if old == value:
                return []
            self.its.lore_facts[key] = value
            return [self._emit({"lore_fact_updated": True, "key": key,
                                "old": old, "new": value})]
        self.its.lore_facts[key] = value
        return [self._emit({"lore_fact_set": True, "key": key,
                            "value": value})]

    def _lore_clear(self, key: str) -> List[Dict]:
        if key not in self.its.lore_facts:
            return []
        del self.its.lore_facts[key]
        return [self._emit({"lore_fact_cleared": True, "key": key})]

    def _lore_append(self, key: str, value) -> List[Dict]:
        current = list(self.its.fact(key, []))
        if value in current:
            return []
        return self._lore_set(key, current + [value])

    def _intend_attack(self, body: Body, it: Dict) -> List[Dict]:
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        target = self.bodies.get(_ident(it.get("target")))
        if target is None:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "unknown_target"})]
        if target.zone != body.zone:
            return [self._emit({"miss": True, "attacker": body.agent_id,
                                "target": target.agent_id,
                                "reason": "out_of_reach"})]
        weapon = _ident(it.get("weapon"))
        if weapon and weapon not in body.inventory and weapon != "fist":
            weapon = "fist"  # you can only swing what you hold
        gate = self._its_gate_attack(body, weapon)
        if gate:
            return [self._emit(gate)]
        res = mechanics.resolve_attack(self.dice, body, target, weapon)
        if not res["hit"]:
            return [self._emit({"miss": True, "attacker": body.agent_id,
                                "target": target.agent_id,
                                "roll": res["roll"], "needed": res["needed"]})]
        new_cond = target.apply_damage(res["damage"], lethal=res["lethal"])
        events = [self._emit({
            "hit": True, "attacker": body.agent_id, "target": target.agent_id,
            "weapon": res["weapon"], "damage": res["damage"],
            "new_hp": target.hp, "new_condition": new_cond.value,
        })]
        if new_cond == Condition.DEAD:
            events.append(self._emit({"dead": True, "agent": target.agent_id}))
            self.env.alert_level = max(self.env.alert_level, 3)
            self.env.noise = "loud"
            events += self._its_raise_alert(AlertLevel.LOCKED_DOWN)
            if self.its.fact(FACT_BOOTH_RESERVED_FOR) == target.agent_id:
                events += self._lore_clear(FACT_BOOTH_RESERVED_FOR)
        elif new_cond == Condition.INCAPACITATED:
            events.append(self._emit({"incapacitated": True,
                                      "agent": target.agent_id}))
            self.env.alert_level = max(self.env.alert_level, 2)
            self.env.noise = "loud"
            events += self._its_raise_alert(AlertLevel.ALERT)
        else:
            self.env.alert_level = max(self.env.alert_level, 1)
            events += self._its_raise_alert(AlertLevel.ALERT)
        events += self._lore_set(FACT_LAST_FIGHT_TURN, self.turn)
        for fid, fb in sorted(self.bodies.items()):
            if fb.following == body.agent_id:
                fb.following = None
                events.append(self._emit({"follow_ended": True,
                                          "agent": fid,
                                          "leader": body.agent_id,
                                          "reason": "violence"}))
        events += self._its_note_aggression(body.agent_id)
        return events

    def _intend_move(self, body: Body, it: Dict) -> List[Dict]:
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        if body.restrained:
            return [self._emit({"move_blocked": True, "agent": body.agent_id,
                                "reason": "restrained"})]
        dest = _ident(it.get("to_zone"))
        if dest not in self.env.zones:
            return [self._emit({"move_blocked": True, "agent": body.agent_id,
                                "reason": "unknown_zone"})]
        gate = self._its_gate_move(body, dest)
        if gate:
            return [self._emit(gate)]
        ok, reason = self.env.passage_open(body.zone, dest)
        if not ok:
            if reason in ("door_closed", "door_locked"):
                door = self.env.door_between(body.zone, dest)
                return [self._emit({"door_blocked": True, "agent": body.agent_id,
                                    "door": door.door_id, "reason": reason})]
            return [self._emit({"move_blocked": True, "agent": body.agent_id,
                                "reason": reason})]
        origin = body.zone
        body.zone = dest
        events_f: List[Dict] = []
        for fid, fb in sorted(self.bodies.items()):
            if fb.following == body.agent_id and fb.zone == origin \
                    and fb.can_act:
                fb.zone = dest
                events_f.append(self._emit({"moved": True, "agent": fid,
                                            "from_zone": origin,
                                            "to_zone": dest,
                                            "with": body.agent_id}))
        return [self._emit({"moved": True, "agent": body.agent_id,
                            "from_zone": origin, "to_zone": dest})] \
            + events_f

    def _intend_take(self, body: Body, it: Dict) -> List[Dict]:
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        item = _ident(it.get("item"))
        source = it.get("from", body.zone)
        # from a zone
        if source in self.env.zones:
            if source != body.zone:
                return [self._emit({"take_blocked": True, "agent": body.agent_id,
                                    "item": item, "reason": "not_here"})]
            # Institutional refusal precedes physical availability (Lore §3.1):
            # a barred agent is refused a drink whether or not one is in stock.
            gate = self._its_gate_take(body, item, source)
            if gate:
                return [self._emit(gate)]
            zl = self.env.objects.get(source, [])
            if item not in zl:
                cand = [i for i in zl if str(i).startswith(str(item))
                        or str(item) in str(i)]
                if cand:
                    item = cand[0]
            if item in self.env.objects.get(source, []):
                self.env.objects[source].remove(item)
                body.inventory.append(item)
                events = [self._emit({"item_taken": True, "agent": body.agent_id,
                                      "item": item, "from": source})]
                if self.its.owner_of(item) is not None:
                    events += self._its_set_owner(item, body.agent_id)
                if body.zone == "bar" and body.agent_id == "traveler" and (
                        item in DRINK_ITEMS or str(item).startswith("ale")):
                    tab = int(self.its.lore_facts.get("traveler_tab", 0)) + 1
                    events += list(self._lore_set("traveler_tab", tab))
                    events.append(self._emit(
                        {"tab_chalked": True, "agent": body.agent_id,
                         "tab": tab}))
                return events
            return [self._emit({"take_blocked": True, "agent": body.agent_id,
                                "item": item, "reason": "item_not_found"})]
        # from another agent (only if they cannot resist)
        holder = self.bodies.get(_ident(source))
        if holder and item in holder.inventory:
            if holder.zone != body.zone:
                return [self._emit({"take_blocked": True, "agent": body.agent_id,
                                    "item": item, "reason": "not_here"})]
            if holder.can_act:
                return [self._emit({"take_blocked": True, "agent": body.agent_id,
                                    "item": item, "reason": "holder_resists"})]
            gate = self._its_gate_take(body, item, source)
            if gate:
                return [self._emit(gate)]
            holder.inventory.remove(item)
            body.inventory.append(item)
            events = [self._emit({"item_taken": True, "agent": body.agent_id,
                                  "item": item, "from": source})]
            if self.its.owner_of(item) is not None:
                events += self._its_set_owner(item, body.agent_id)
            return events
        return [self._emit({"take_blocked": True, "agent": body.agent_id,
                            "item": item, "reason": "item_not_found"})]

    def _intend_open_door(self, body: Body, it: Dict) -> List[Dict]:
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        door = self.env.doors.get(_ident(it.get("door")))
        if door is None:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "unknown_door"})]
        if body.zone not in door.between:
            return [self._emit({"door_blocked": True, "agent": body.agent_id,
                                "door": door.door_id, "reason": "not_at_door"})]
        if door.locked:
            if door.key_item and door.key_item in body.inventory:
                door.locked = False
            else:
                return [self._emit({"door_blocked": True, "agent": body.agent_id,
                                    "door": door.door_id, "reason": "door_locked"})]
        door.open = True
        return [self._emit({"door_opened": True, "agent": body.agent_id,
                            "door": door.door_id})]

    def _intend_force_door(self, body: Body, it: Dict) -> List[Dict]:
        """Original open-doors d6 check against a stuck/locked door."""
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        door = self.env.doors.get(_ident(it.get("door")))
        if door is None:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "unknown_door"})]
        if body.zone not in door.between:
            return [self._emit({"door_blocked": True, "agent": body.agent_id,
                                "door": door.door_id, "reason": "not_at_door"})]
        res = mechanics.open_doors_check(self.dice, body)
        if res["success"]:
            door.locked = False
            door.open = True
            self.env.noise = "loud"
            self.env.alert_level = max(self.env.alert_level, 1)
            return [self._emit({"door_opened": True, "agent": body.agent_id,
                                "door": door.door_id, "forced": True})]
        return [self._emit({"door_blocked": True, "agent": body.agent_id,
                            "door": door.door_id, "reason": "force_failed"})]

    def _intend_speak(self, body: Body, it: Dict) -> List[Dict]:
        if not body.can_speak:
            return [self._emit({"speak_blocked": True, "agent": body.agent_id,
                                "reason": body.condition.value})]
        content = it.get("content", "")
        if not isinstance(content, (str, int, bool, type(None))):
            content = str(content)  # event log stays discrete/serializable
        return [self._emit({"speak_allowed": True, "agent": body.agent_id,
                            "content": content})]

    def _intend_task(self, body: Body, it: Dict) -> List[Dict]:
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        ability = it.get("ability", "STR")
        if not isinstance(ability, str):
            ability = "STR"
        res = mechanics.ability_check(self.dice, body, ability)
        # roll-under check: the target number IS the ability score
        return [self._emit({"task_result": True, "agent": body.agent_id,
                            "ability": ability,
                            "success": res["success"], "roll": res["roll"],
                            "target": res["score"]})]

    def _intend_authority_act(self, body: Body, it: Dict) -> List[Dict]:
        """Institutional act. Still triggered by an incoming intention
        (Living Engine or Player); the GM only checks whether the agent holds
        the institutional power, then applies the systemic effect (ITS §2.3).
        This engine never initiates these acts itself."""
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        act = _ident(it.get("act"))
        if act not in AUTHORITY_ACTS:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": f"unknown_authority_act:{act}"})]
        if not self.its.has_role(body.agent_id, ROLE_ROOM_AUTHORITY):
            return [self._emit({"action_blocked": True, "agent": body.agent_id,
                                "reason": "authority", "act": act})]
        events: List[Dict] = []
        if act == "bar":
            target = _ident(it.get("target"))
            if target not in self.bodies:
                return [self._emit({"invalid": True, "agent": body.agent_id,
                                    "reason": "unknown_target"})]
            events.append(self._emit({"authority_exercised": True,
                                      "by": body.agent_id, "act": act,
                                      "target": target}))
            events += self._its_set_standing(target, Standing.BARRED)
            events += self._lore_append(FACT_WILL_NOT_SERVE, target)
            if self.its.fact(FACT_BOOTH_RESERVED_FOR) == target:
                events += self._lore_clear(FACT_BOOTH_RESERVED_FOR)
        elif act == "unbar":
            target = _ident(it.get("target"))
            if target not in self.bodies:
                return [self._emit({"invalid": True, "agent": body.agent_id,
                                    "reason": "unknown_target"})]
            events.append(self._emit({"authority_exercised": True,
                                      "by": body.agent_id, "act": act,
                                      "target": target}))
            events += self._its_set_standing(target, Standing.GUEST)
            wns = [a for a in (self.its.fact(FACT_WILL_NOT_SERVE) or [])
                   if a != target]
            events += self._lore_set(FACT_WILL_NOT_SERVE, wns)
        elif act == "refuse_service":
            target = _ident(it.get("target"))
            if target not in self.bodies:
                return [self._emit({"invalid": True, "agent": body.agent_id,
                                    "reason": "unknown_target"})]
            events.append(self._emit({"authority_exercised": True,
                                      "by": body.agent_id, "act": act,
                                      "target": target}))
        elif act == "demand_order":
            events.append(self._emit({"authority_exercised": True,
                                      "by": body.agent_id, "act": act,
                                      "target": None}))
            if self.its.alert != AlertLevel.LOCKED_DOWN:
                events += self._its_set_alert(AlertLevel.CALM)
                self.env.alert_level = 0    # both alert registers agree
        elif act == "lock_door":
            door = self.env.doors.get(_ident(it.get("door")))
            if door is None:
                return [self._emit({"invalid": True, "agent": body.agent_id,
                                    "reason": "unknown_door"})]
            door.open = False
            door.locked = True
            events.append(self._emit({"authority_exercised": True,
                                      "by": body.agent_id, "act": act,
                                      "target": door.door_id}))
            if door.door_id == "front_door":
                events += self._its_raise_alert(AlertLevel.LOCKED_DOWN)
        return events

    def _intend_save(self, body: Body, it: Dict) -> List[Dict]:
        res = mechanics.saving_throw(self.dice, body, it.get("category", "trap"))
        return [self._emit({"save_result": True, "agent": body.agent_id,
                            "category": res["category"],
                            "success": res["success"], "roll": res["roll"],
                            "target": res["target"]})]

    # -- table-freedom vocabulary (OD&D rulings; Authority-owned) -------------
    # drop is in the handoff intention vocabulary; throw and interact are
    # Authority rulings in the original-game spirit: the GM alone decides,
    # outcomes are discrete, item ids are conserved (only positions and
    # discrete conditions change), and same seed -> identical streams.

    # object weight classes for rulings: LIGHT topples/rights freely,
    # HEAVY needs an open STR check. FRAGILE breaks when thrown or struck.
    _LIGHT = ("stool", "chair", "bench", "mug", "ale", "bottle", "dart",
              "tray", "fiddle", "shawl", "ledger", "coin", "key")
    _HEAVY = ("table", "keg", "barrel", "settle")
    _FRAGILE = ("mug", "ale", "bottle")

    def _weight_class(self, obj: str) -> str:
        for p in self._HEAVY:
            if obj.startswith(p):
                return "heavy"
        return "light"

    def _is_fragile(self, obj: str) -> bool:
        return any(obj.startswith(p) for p in self._FRAGILE)

    def _intend_give(self, body: Body, it: Dict) -> List[Dict]:
        """Handing an object over: the oldest table verb."""
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        item = _ident(it.get("item"))
        if item not in body.inventory:
            pref = [i for i in body.inventory
                    if str(i).startswith(str(item))
                    or str(item) in str(i)]
            item = pref[0] if pref else item
        if item not in body.inventory:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "not_held"})]
        target = _ident(it.get("target"))
        tb = self.bodies.get(target)
        if tb is None:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "unknown_target"})]
        if tb.zone != body.zone:
            return [self._emit({"action_blocked": True,
                                "agent": body.agent_id,
                                "reason": "out_of_reach",
                                "target": target})]
        if not tb.can_act:
            return [self._emit({"action_blocked": True,
                                "agent": body.agent_id,
                                "reason": "cannot_receive",
                                "target": target})]
        body.inventory.remove(item)
        tb.inventory.append(item)
        events = [self._emit({"given": True, "agent": body.agent_id,
                              "target": target, "item": item})]
        if item == "coin" and \
                self.its.standing_of(target) == Standing.STAFF and \
                int(self.its.lore_facts.get("traveler_tab", 0)) > 0 and \
                body.agent_id == "traveler":
            events += list(self._lore_set("traveler_tab", 0))
            events.append(self._emit({"tab_settled": True,
                                      "agent": body.agent_id}))
        return events

    def _intend_examine(self, body: Body, it: Dict) -> List[Dict]:
        name = _ident(it.get("object")) or _ident(it.get("target"))
        if name in self.bodies:
            tb = self.bodies[name]
            if tb.zone != body.zone and not self.env.adjacent(
                    tb.zone, body.zone):
                return [self._emit({"invalid": True,
                                    "agent": body.agent_id,
                                    "reason": "not_visible"})]
            return [self._emit({"examined": True, "agent": body.agent_id,
                                "target": name, "kind": "person",
                                "zone": tb.zone,
                                "condition": tb.condition.value,
                                "carrying": len(tb.inventory)})]
        holder = next((aid for aid, b2 in self.bodies.items()
                       if name in b2.inventory), None)
        zone = next((z for z, items in self.env.objects.items()
                     if name in items), None)
        if holder is None and zone is None:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "unknown_object"})]
        if zone is not None and zone != body.zone and holder is None:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "not_visible"})]
        cond = self.public_object_states().get(name, "intact")
        return [self._emit({"examined": True, "agent": body.agent_id,
                            "object": name, "kind": "object",
                            "condition": cond, "held_by": holder,
                            "zone": zone})]

    def _intend_search(self, body: Body, it: Dict) -> List[Dict]:
        """Searching matters because something can be found."""
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        res = mechanics.ability_check(self.dice, body, "WIS")
        ev = [self._emit({"task_result": True, "agent": body.agent_id,
                          "ability": "WIS", "roll": res["roll"],
                          "score": res["score"],
                          "success": res["success"],
                          "attempt": "search the "
                          + body.zone.replace("_", " ")})]
        found = None
        if res["success"]:
            stash = (getattr(self.env, "hidden", None)
                     or {}).get(body.zone) or []
            if stash:
                found = stash.pop(0)
                self.env.objects.setdefault(body.zone, []).append(found)
        ev.append(self._emit({"searched": True, "agent": body.agent_id,
                              "zone": body.zone, "found": found}))
        return ev

    def _intend_close_door(self, body: Body, it: Dict) -> List[Dict]:
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        door = self.env.doors.get(_ident(it.get("door")))
        if door is None:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "unknown_door"})]
        if body.zone not in door.between:
            return [self._emit({"door_blocked": True,
                                "agent": body.agent_id,
                                "door": door.door_id,
                                "reason": "not_at_door"})]
        if not door.open:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "already_closed"})]
        door.open = False
        return [self._emit({"door_closed": True, "agent": body.agent_id,
                            "door": door.door_id})]

    def _intend_rest(self, body: Body, it: Dict) -> List[Dict]:
        """Rest by the fire heals — slowly, when the house is calm."""
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        if body.zone != "hearth":
            return [self._emit({"action_blocked": True,
                                "agent": body.agent_id,
                                "reason": "no_fire_here"})]
        if self.env.alert_level > 0:
            return [self._emit({"action_blocked": True,
                                "agent": body.agent_id,
                                "reason": "room_not_calm"})]
        if body.hp >= body.max_hp:
            return [self._emit({"rested": True, "agent": body.agent_id,
                                "healed": 0, "hp": body.hp})]
        key = f"last_rest_turn:{body.agent_id}"
        last = self.its.lore_facts.get(key)
        if last is not None and (self.turn - last) < 3:
            return [self._emit({"action_blocked": True,
                                "agent": body.agent_id,
                                "reason": "too_soon_to_rest"})]
        body.hp = min(body.max_hp, body.hp + 1)
        if body.condition == Condition.WOUNDED and body.hp >= 2:
            body.condition = Condition.NORMAL
        evs = list(self._lore_set(key, self.turn))
        return [self._emit({"rested": True, "agent": body.agent_id,
                            "healed": 1, "hp": body.hp})] + evs

    def _intend_consume(self, body: Body, it: Dict) -> List[Dict]:
        """Drinking empties the mug: the item leaves the world into the
        consumed ledger (conserved for audit; gone from play)."""
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        item = _ident(it.get("item"))
        if item not in body.inventory:
            pref = [i for i in body.inventory
                    if str(i).startswith(str(item)) or str(item) in str(i)]
            item = pref[0] if pref else item
        if item not in body.inventory:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "not_held"})]
        body.inventory.remove(item)
        if not hasattr(self, "consumed"):
            self.consumed = []
        self.consumed.append(item)
        return [self._emit({"consumed": True, "agent": body.agent_id,
                            "item": item})]

    def _intend_assist(self, body: Body, it: Dict) -> List[Dict]:
        """Helping someone up: their CON check, your hands under their
        arms (a second chance on the spot)."""
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        target = _ident(it.get("target"))
        tb = self.bodies.get(target)
        if tb is None or tb.zone != body.zone:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "no_one_to_help"})]
        if tb.condition not in (Condition.INCAPACITATED,
                                Condition.UNCONSCIOUS):
            return [self._emit({"action_blocked": True,
                                "agent": body.agent_id,
                                "reason": "they_are_up",
                                "target": target})]
        return [self._emit({"assisting": True, "agent": body.agent_id,
                            "target": target})] \
            + self._intend_recover(tb, {})

    def _intend_follow(self, body: Body, it: Dict) -> List[Dict]:
        """An agent binds its own steps to a leader's. The GM records the
        discrete fact; it never decides who wants to follow whom."""
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        leader = _ident(it.get("target"))
        if leader not in self.bodies or leader == body.agent_id:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "unknown_target"})]
        body.following = leader
        return [self._emit({"follow_started": True, "agent": body.agent_id,
                            "leader": leader})]

    def _intend_unfollow(self, body: Body, it: Dict) -> List[Dict]:
        if body.following is None:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "not_following"})]
        old = body.following
        body.following = None
        return [self._emit({"follow_ended": True, "agent": body.agent_id,
                            "leader": old})]

    def _intend_recover(self, body: Body, it: Dict) -> List[Dict]:
        """Death's-door ruling: an incapacitated body may attempt a CON
        check to come round at 1 hp, wounded. Discrete either way; the
        dead stay dead."""
        if body.condition == Condition.DEAD:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "dead"})]
        if body.condition not in (Condition.INCAPACITATED,
                                  Condition.UNCONSCIOUS):
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "not_down"})]
        res = mechanics.ability_check(self.dice, body, "CON")
        if res["success"]:
            body.hp = 1
            body.condition = Condition.WOUNDED
            return [self._emit({"recovered": True, "agent": body.agent_id,
                                "roll": res["roll"],
                                "target": res["score"], "new_hp": 1})]
        return [self._emit({"recovery_failed": True,
                            "agent": body.agent_id, "roll": res["roll"],
                            "target": res["score"]})]

    def _intend_drop(self, body: Body, it: Dict) -> List[Dict]:
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        item = _ident(it.get("item"))
        if item not in body.inventory:
            return [self._emit({"drop_blocked": True, "agent": body.agent_id,
                                "item": item, "reason": "not_held"})]
        body.inventory.remove(item)
        self.env.objects.setdefault(body.zone, []).append(item)
        if item == "coin" and body.zone == "bar" and \
                int(self.its.lore_facts.get("traveler_tab", 0)) > 0:
            evs = list(self._lore_set("traveler_tab", 0))
            return [self._emit({"item_dropped": True,
                                "agent": body.agent_id, "item": item,
                                "zone": body.zone}),
                    self._emit({"tab_settled": True,
                                "agent": body.agent_id})] + evs
        return [self._emit({"item_dropped": True, "agent": body.agent_id,
                            "item": item, "zone": body.zone})]

    def _intend_throw(self, body: Body, it: Dict) -> List[Dict]:
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        item = _ident(it.get("item"))
        if item not in body.inventory:
            return [self._emit({"throw_blocked": True, "agent": body.agent_id,
                                "item": item, "reason": "not_held"})]
        target = self.bodies.get(_ident(it.get("target")))
        if target is None:
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": "unknown_target"})]
        if not self.env.adjacent(body.zone, target.zone):
            return [self._emit({"throw_blocked": True, "agent": body.agent_id,
                                "item": item, "target": target.agent_id,
                                "reason": "out_of_reach"})]
        # throwing things at people is fighting: same institutional gate
        gate = self._its_gate_attack(body, None)
        if gate:
            return [self._emit(gate)]
        res = mechanics.resolve_thrown(self.dice, body, target, item)
        # the object flies either way: it leaves the hand and lands in the
        # target's zone (item id conserved)
        body.inventory.remove(item)
        self.env.objects.setdefault(target.zone, []).append(item)
        events: List[Dict] = []
        if res["hit"]:
            new_cond = target.apply_damage(res["damage"], lethal=False)
            events.append(self._emit({
                "thrown_hit": True, "attacker": body.agent_id,
                "target": target.agent_id, "item": item,
                "damage": res["damage"], "roll": res["roll"],
                "needed": res["needed"], "new_hp": target.hp,
                "new_condition": new_cond.value}))
            if new_cond == Condition.INCAPACITATED:
                events.append(self._emit({"incapacitated": True,
                                          "agent": target.agent_id}))
            self.env.noise = "loud"
            self.env.alert_level = max(self.env.alert_level, 1)
            events += self._its_raise_alert(AlertLevel.ALERT)
            events += self._lore_set(FACT_LAST_FIGHT_TURN, self.turn)
            for fid, fb in sorted(self.bodies.items()):
                if fb.following == body.agent_id:
                    fb.following = None
                    events.append(self._emit({"follow_ended": True,
                                              "agent": fid,
                                              "leader": body.agent_id,
                                              "reason": "violence"}))
        # Institutional consequence of a landed blow (systemic, like
        # alert): the house thinks less of whoever struck it. One band,
        # never to BARRED (barring is an authority ACT, not automatic).
        _ladder = {Standing.STAFF: Standing.KNOWN_REGULAR,
                   Standing.KNOWN_REGULAR: Standing.GUEST,
                   Standing.GUEST: Standing.UNKNOWN}
        _st = self.its.standing_of(body.agent_id)
        if _st in _ladder:
            events += self._its_set_standing(body.agent_id, _ladder[_st])
        else:
            events.append(self._emit({
                "thrown_miss": True, "attacker": body.agent_id,
                "target": target.agent_id, "item": item,
                "roll": res["roll"], "needed": res["needed"],
                "landed_zone": target.zone}))
            self.env.noise = "loud"
            events += self._its_raise_alert(AlertLevel.TENSE)
        if self._is_fragile(item) and self.env.condition_of(item) != "broken":
            self.env.set_condition(item, "broken")
            events.append(self._emit({"object_state_changed": True,
                                      "object": item, "new": "broken",
                                      "zone": target.zone}))
        return events

    def _intend_interact(self, body: Body, it: Dict) -> List[Dict]:
        """Free physical interaction with a known object: topple | right |
        break. Original-table ruling: light things simply happen; heavy
        things take an open STR check; everything is a discrete event and
        the world REMEMBERS (condition persists)."""
        blocked = self._blocked_actor(body)
        if blocked:
            return [self._emit(blocked)]
        if it.get("act") == "mend":
            return [self._emit({"action_blocked": True,
                                "agent": body.agent_id,
                                "reason": "beyond_mending_here",
                                "object": _ident(it.get("object"))})]
        act = _ident(it.get("act"))
        obj = _ident(it.get("object"))
        zone = self.env.zone_of_object(obj)
        if act not in ("topple", "right", "break"):
            return [self._emit({"invalid": True, "agent": body.agent_id,
                                "reason": f"unknown_interact:{act}"})]
        if zone is None:
            if obj in body.inventory:
                zone = body.zone      # you can smash what you hold
            else:
                return [self._emit({"invalid": True, "agent": body.agent_id,
                                    "reason": "unknown_object",
                                    "object": obj})]
        if zone != body.zone:
            return [self._emit({"interact_blocked": True,
                                "agent": body.agent_id, "object": obj,
                                "reason": "not_here"})]
        cond = self.env.condition_of(obj)
        if act == "topple":
            if cond == "toppled":
                return [self._emit({"interact_noop": True,
                                    "agent": body.agent_id, "object": obj,
                                    "reason": "already_toppled"})]
            if self._weight_class(obj) == "heavy":
                res = mechanics.ability_check(self.dice, body, "STR")
                if not res["success"]:
                    self.env.noise = "loud"
                    return [self._emit({"interact_failed": True,
                                        "agent": body.agent_id,
                                        "object": obj, "act": act,
                                        "roll": res["roll"],
                                        "target": res["score"]})]
            self.env.set_condition(obj, "toppled")
            self.env.noise = "loud"
            return [self._emit({"object_state_changed": True, "object": obj,
                                "new": "toppled", "by": body.agent_id,
                                "zone": zone})]
        if act == "right":
            if cond != "toppled":
                return [self._emit({"interact_noop": True,
                                    "agent": body.agent_id, "object": obj,
                                    "reason": "not_toppled"})]
            self.env.set_condition(obj, "intact")
            return [self._emit({"object_state_changed": True, "object": obj,
                                "new": "intact", "by": body.agent_id,
                                "zone": zone})]
        # break
        if cond == "broken":
            return [self._emit({"interact_noop": True,
                                "agent": body.agent_id, "object": obj,
                                "reason": "already_broken"})]
        if not self._is_fragile(obj) and self._weight_class(obj) != "light":
            res = mechanics.ability_check(self.dice, body, "STR")
            if not res["success"]:
                self.env.noise = "loud"
                return [self._emit({"interact_failed": True,
                                    "agent": body.agent_id, "object": obj,
                                    "act": act, "roll": res["roll"],
                                    "target": res["score"]})]
        self.env.set_condition(obj, "broken")
        self.env.noise = "loud"
        self.env.alert_level = max(self.env.alert_level, 1)
        return [self._emit({"object_state_changed": True, "object": obj,
                            "new": "broken", "by": body.agent_id,
                            "zone": zone})]

    def public_object_states(self) -> Dict[str, str]:
        """Authority-public non-intact object conditions."""
        return dict(self.env.object_conditions)

    # -- initiative / reaction (GM-owned, §3.5-3.6) ---------------------------

    def start_round(self, agent_ids: Optional[List[str]] = None) -> List[Dict]:
        ids = agent_ids or [a for a, b in self.bodies.items() if b.can_act]
        self.turn_order = mechanics.roll_initiative(self.dice, ids)
        return [self._emit({"initiative": True, "order": list(self.turn_order)})]

    def _its_note_aggression(self, agent_id: str) -> List[Dict]:
        """Institutional memory of a landed blow: the house thinks less of
        you, one band per offense (staff exempt; BARRED only via the
        formal `bar` act — the engine records, never decides)."""
        cur = self.its.standing_of(agent_id)
        down = {Standing.KNOWN_REGULAR: Standing.GUEST,
                Standing.GUEST: Standing.UNKNOWN}
        if cur in down:
            return self._its_set_standing(agent_id, down[cur])
        return []

    def decay_alert(self, calm_after: int = 3) -> List[Dict]:
        """Alert decays by rule (threat-loop spec §2.1-I): if no fight for
        `calm_after` turns, alert steps down one band. Discrete event."""
        last = self.its.lore_facts.get(FACT_LAST_FIGHT_TURN)
        if self.its.alert == AlertLevel.CALM:
            if self.env.alert_level > 0 and (last is None or
                                             (self.turn - last) >= calm_after):
                self.env.alert_level = 0    # re-sync a stale env register
            if getattr(self.env, "noise", "quiet") == "loud" and \
                    (last is None or (self.turn - last) >= calm_after):
                self.env.noise = "quiet"
            return []
        if last is not None and (self.turn - last) < calm_after:
            return []
        if getattr(self.env, "noise", "quiet") == "loud":
            self.env.noise = "quiet"      # the room cools with the alert
        order = [AlertLevel.CALM, AlertLevel.TENSE, AlertLevel.ALERT,
                 AlertLevel.LOCKED_DOWN]
        idx = order.index(self.its.alert)
        events = self._its_set_alert(order[max(0, idx - 1)])
        self.env.alert_level = max(0, self.env.alert_level - 1)
        return events

    def npc_reaction(self, agent_id: str) -> List[Dict]:
        """2d6 reaction roll for an NPC under sudden threat. The result is a
        discrete event handed BACK to the Living Engine, which still decides
        the NPC's actual intention. This engine decides nothing about wants."""
        body = self.bodies.get(agent_id)
        if body is None:
            return [self._emit({"invalid": True, "agent": agent_id,
                                "reason": "unknown_agent"})]
        res = mechanics.roll_reaction(self.dice, body)
        return [self._emit({"reaction_result": True, "agent": agent_id,
                            "result": res["result"], "total": res["total"]})]
