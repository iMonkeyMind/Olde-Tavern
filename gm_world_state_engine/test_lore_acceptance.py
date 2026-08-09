"""Lore-as-fact registry acceptance tests (Lore handoff §4 Phase 4, §5).

Accepted only when:
  1. All facts discrete, key-addressable, living only in GM World State ITS.
  2. No continuous narrative or personality identity stored.
  3. No NPC intentions generated from facts.
  4. Lore-facts constrain resolution; changes appear as reconstructible events.
  5. Existing §7 and ITS acceptance tests still pass (run alongside).
"""

import unittest

from gm_world_state_engine import build_tavern_slice
from gm_world_state_engine.its import (
    FACT_BOOTH_RESERVED_FOR, FACT_WEAPONS_POLICY, FACT_SERVICE_POLICY,
    FACT_LAST_CALL_ACTIVE, FACT_LAST_FIGHT_TURN, FACT_WILL_NOT_SERVE,
    RULE_NO_FIGHTING_COMMON_ROOM,
)


class TestRegistryForm(unittest.TestCase):
    """Lore §2 — allowed forms only; discrete and key-addressable."""

    def test_seed_facts_present_and_discrete(self):
        gm = build_tavern_slice(seed=1)
        facts = gm.its.lore_facts
        self.assertEqual(facts[FACT_BOOTH_RESERVED_FOR], "tense_stranger")
        self.assertEqual(facts[FACT_LAST_CALL_ACTIVE], False)
        for key, value in facts.items():
            self.assertIsInstance(key, str)
            self.assertIsInstance(value, (str, int, bool, float, list, dict,
                                          type(None)))

    def test_no_narrative_prose_in_registry(self):
        # Lore §2.2 — heuristic guard: no multi-sentence free-form paragraphs.
        gm = build_tavern_slice(seed=1)
        for value in gm.its.lore_facts.values():
            if isinstance(value, str):
                self.assertLess(len(value), 80)
                self.assertNotIn(". ", value)  # not prose sentences

    def test_facts_generate_no_intentions_or_events_at_rest(self):
        gm = build_tavern_slice(seed=1)
        self.assertEqual(gm.event_log, [])


class TestLoreConstraints(unittest.TestCase):
    """Lore §3.1 — facts can block otherwise-legal actions, and license acts."""

    def test_weapons_policy_blocks_otherwise_legal_attack(self):
        gm = build_tavern_slice(seed=2)
        # strip the house rule so ONLY the lore-fact stands in the way
        gm.its.house_rules.discard(RULE_NO_FIGHTING_COMMON_ROOM)
        gm.bodies["tense_stranger"].zone = "common_room"
        gm.bodies["traveler"].zone = "common_room"
        ev = gm.resolve({"agent": "tense_stranger", "intend": "attack",
                         "target": "traveler", "weapon": "sword"})[0]
        self.assertTrue(ev.get("action_blocked"))
        self.assertEqual(ev["reason"], "lore_fact")
        self.assertEqual(ev["fact_key"], FACT_WEAPONS_POLICY)
        # fists are not drawn weapons: the same attack resolves physically
        ev2 = gm.resolve({"agent": "tense_stranger", "intend": "attack",
                          "target": "traveler", "weapon": "fist"})[0]
        self.assertTrue(ev2.get("hit") or ev2.get("miss"))

    def test_service_policy_blocks_barred_agent_taking_drink(self):
        gm = build_tavern_slice(seed=2)
        gm.resolve({"agent": "barkeeper", "intend": "authority_act",
                    "act": "bar", "target": "traveler"})
        gm.bodies["traveler"].zone = "bar"  # already inside when barred
        ev = gm.resolve({"agent": "traveler", "intend": "take",
                         "item": "mug", "from": "bar"})[0]
        self.assertTrue(ev.get("action_blocked"))
        self.assertEqual(ev["reason"], "lore_fact")
        self.assertEqual(ev["fact_key"], FACT_SERVICE_POLICY)

    def test_last_call_blocks_drinks_for_everyone(self):
        gm = build_tavern_slice(seed=2)
        gm.its.lore_facts[FACT_LAST_CALL_ACTIVE] = True
        gm.bodies["traveler"].zone = "bar"
        ev = gm.resolve({"agent": "traveler", "intend": "take",
                         "item": "bottle", "from": "bar"})[0]
        self.assertTrue(ev.get("action_blocked"))
        self.assertEqual(ev["fact_key"], FACT_LAST_CALL_ACTIVE)
        # non-drink items unaffected
        ev2 = gm.resolve({"agent": "traveler", "intend": "take",
                          "item": "coins", "from": "bar"})[0]
        self.assertNotEqual(ev2.get("fact_key"), FACT_LAST_CALL_ACTIVE)

    def test_reservation_fact_licenses_reserved_agent(self):
        # Lore §3.1 second branch: a fact can LICENSE an act. The stranger
        # holds no key and no authority, yet the reservation admits them.
        gm = build_tavern_slice(seed=2)
        s = gm.bodies["tense_stranger"]
        s.zone = "common_room"
        self.assertNotIn("key", s.inventory)
        ev = gm.resolve({"agent": "tense_stranger", "intend": "move",
                         "to_zone": "private_booth"})[0]
        self.assertTrue(ev.get("moved"))
        # a keyless, unreserved agent is still blocked by ownership
        gm.bodies["regular_1"].zone = "common_room"
        ev2 = gm.resolve({"agent": "regular_1", "intend": "move",
                          "to_zone": "private_booth"})[0]
        self.assertTrue(ev2.get("action_blocked"))


class TestLoreUpdates(unittest.TestCase):
    """Lore §3.2-3.3 — successful events set / update / clear facts, each
    change a discrete logged event."""

    def _first_hit(self, gm, attacker, target, weapon):
        gm.bodies[attacker].zone = "bar"
        gm.bodies[target].zone = "bar"
        for _ in range(40):
            evs = gm.resolve({"agent": attacker, "intend": "attack",
                              "target": target, "weapon": weapon})
            if any(e.get("hit") for e in evs):
                return evs
        self.fail("no hit landed in 40 swings")

    def test_fight_sets_last_fight_turn(self):
        gm = build_tavern_slice(seed=4)
        self.assertNotIn(FACT_LAST_FIGHT_TURN, gm.its.lore_facts)
        evs = self._first_hit(gm, "tense_stranger", "traveler", "sword")
        set_ev = [e for e in evs if e.get("lore_fact_set")][0]
        self.assertEqual(set_ev["key"], FACT_LAST_FIGHT_TURN)
        self.assertEqual(gm.its.fact(FACT_LAST_FIGHT_TURN), set_ev["value"])
        self.assertIsInstance(set_ev["value"], int)  # discrete turn index
        # a later hit UPDATES the same fact
        evs2 = self._first_hit(gm, "traveler", "tense_stranger", "dagger")
        upd = [e for e in evs2 if e.get("lore_fact_updated")]
        self.assertTrue(upd)
        self.assertEqual(upd[0]["key"], FACT_LAST_FIGHT_TURN)
        self.assertGreater(upd[0]["new"], upd[0]["old"])

    def test_bar_act_updates_will_not_serve_and_clears_reservation(self):
        gm = build_tavern_slice(seed=4)
        events = gm.resolve({"agent": "barkeeper", "intend": "authority_act",
                             "act": "bar", "target": "tense_stranger"})
        set_ev = [e for e in events if e.get("lore_fact_set")][0]
        self.assertEqual(set_ev["key"], FACT_WILL_NOT_SERVE)
        self.assertEqual(set_ev["value"], ["tense_stranger"])
        cleared = [e for e in events if e.get("lore_fact_cleared")][0]
        self.assertEqual(cleared["key"], FACT_BOOTH_RESERVED_FOR)
        self.assertNotIn(FACT_BOOTH_RESERVED_FOR, gm.its.lore_facts)
        # reservation gone: the (now-barred) stranger inside loses booth access
        gm.bodies["tense_stranger"].zone = "common_room"
        ev = gm.resolve({"agent": "tense_stranger", "intend": "move",
                         "to_zone": "private_booth"})[0]
        self.assertTrue(ev.get("action_blocked"))

    def test_death_of_reserved_agent_clears_reservation(self):
        gm = build_tavern_slice(seed=4)
        gm.bodies["tense_stranger"].hp = 1  # next hit is lethal
        evs = self._first_hit(gm, "traveler", "tense_stranger", "dagger")
        self.assertTrue(any(e.get("dead") for e in evs))
        self.assertTrue(any(e.get("lore_fact_cleared")
                            and e["key"] == FACT_BOOTH_RESERVED_FOR
                            for e in evs))


class TestLoreReconstructible(unittest.TestCase):
    """Lore §5.4 — same seed ⇒ identical fact state AND identical event log."""

    SCRIPT = [
        {"agent": "barkeeper", "intend": "authority_act", "act": "bar",
         "target": "traveler"},
        {"agent": "tense_stranger", "intend": "move", "to_zone": "common_room"},
        {"agent": "tense_stranger", "intend": "move", "to_zone": "bar"},
        {"agent": "tense_stranger", "intend": "attack", "target": "barkeeper",
         "weapon": "sword"},
        {"agent": "tense_stranger", "intend": "attack", "target": "barkeeper",
         "weapon": "sword"},
        {"agent": "barkeeper", "intend": "authority_act", "act": "lock_door",
         "door": "front_door"},
    ]

    def _run(self, seed):
        gm = build_tavern_slice(seed=seed)
        for it in self.SCRIPT:
            gm.resolve(it)
        return gm.event_log, dict(gm.its.lore_facts)

    def test_replay_identical_events_and_facts(self):
        log_a, facts_a = self._run(77)
        log_b, facts_b = self._run(77)
        self.assertEqual(log_a, log_b)
        self.assertEqual(facts_a, facts_b)

    def test_all_lore_events_plain_discrete(self):
        log, _ = self._run(77)
        for ev in log:
            for v in ev.values():
                self.assertIsInstance(v, (str, int, bool, list, type(None)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
