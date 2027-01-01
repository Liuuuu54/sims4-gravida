"""How fast her needs drop, with stand-ins for the game."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

GAME = ('services', 'sims', 'sims.occult', 'sims.occult.occult_enums', 'sims4', 'sims4.resources', 'statistics',
        'statistics.base_statistic', 'gravida.moods', 'gravida.needs')
with mock.patch.dict(sys.modules, {name: mock.MagicMock() for name in GAME}):
    from gravida import drains
sys.modules.pop('gravida.drains', None)

from gravida.ledger import Fetus, Ledger  # noqa: E402

IDS = {'bladder': 1, 'energy': 2, 'hunger': 3, 'fun': 4, 'hygiene': 5, 'thirst': 6, 'fury': 7, 'appetite': 8,
       'vampire energy': 9}
GAMES = {'bladder': 3, 'energy': 1.5, 'hunger': 1.5, 'fun': 0.6, 'hygiene': 0.6}
KINDS = SimpleNamespace(VAMPIRE=1, WEREWOLF=2, MERMAID=4, FAIRY=8)


class Stat:
    base_decay_rate = 0.1  # 6 an hour

    def __init__(self, factor):
        self.factors, self.portions = [factor], []

    def add_decay_rate_modifier(self, factor):
        self.factors.append(factor)

    def remove_decay_rate_modifier(self, factor):
        self.factors.remove(factor)

    def add_statistic_multiplier(self, portion):
        self.portions.append(portion)

    def remove_statistic_multiplier(self, portion):
        self.portions.remove(portion)

    def get_decay_rate_modifier(self):
        found = 1
        for factor in self.factors:
            found *= factor
        return found


class DrainTests(unittest.TestCase):
    def setUp(self):
        drains.forget_all()
        self.changes, self.stats = [], {need: Stat(GAMES.get(need, 1)) for need in ('bladder', 'energy', 'hunger', 'fun', 'hygiene')}
        modifier = SimpleNamespace(decay_modifiers={mock.Mock(guid64=IDS[need]): factor for need, factor in GAMES.items()})
        self.buff = SimpleNamespace(guid64=12563, effect_modification=SimpleNamespace(_game_effect_modifiers=(modifier, object())))
        self.mother = SimpleNamespace(sim_id=1, occult_types=0, Buffs=[self.buff])
        for patch in (mock.patch.object(drains, 'OccultType', KINDS), mock.patch.object(drains, 'TRIMESTERS', (12563,)),
                      mock.patch.object(drains, 'LATE', (12563,)),
                      mock.patch.object(drains, 'needs', NEEDS=IDS, find=lambda _, need: self.stats.get(need),
                                        change=lambda _, need, amount: self.changes.append((need, amount)))):
            patch.start()
            self.addCleanup(patch.stop)

    def rate(self, need):
        return round(self.stats[need].get_decay_rate_modifier(), 2)

    def ledger(self, y=0.0, back=0.0, count=1):
        return Ledger([Fetus(1, 0, 1, False, age=0.9, natural=1.0, place=(0, y), back=back) for _ in range(count)])

    def test_less_than_the_game_and_all_of_it_at_worst(self):
        drains.update(self.mother, self.ledger())
        self.assertEqual([self.rate(n) for n in ('bladder', 'energy', 'hunger', 'fun', 'hygiene')], [1.4, 1.1, 1.2, 0.6, 1.0])
        drains.update(self.mother, self.ledger(back=0.9, count=3))
        self.assertEqual([self.rate(n) for n in ('bladder', 'energy', 'hunger', 'fun')], [2.5, 1.5, 1.5, 1.0])

    def test_nothing_stays_behind(self):
        for y in (0, 0.9, -0.9):
            drains.update(self.mother, self.ledger(y))
        drains.update(self.mother, self.ledger(), in_labor=True)
        for need, stat in self.stats.items():
            self.assertEqual((stat.factors, stat.portions), ([GAMES[need]], []))
        drains.update(self.mother, None)
        self.mother.Buffs = []
        drains.update(self.mother, self.ledger(0.9))
        self.assertEqual(self.stats['hunger'].portions, [])

    def test_a_meal_fills_her_less_under_pressure(self):
        drains.update(self.mother, self.ledger(0.9))
        self.assertEqual([p.multiplier for p in self.stats['hunger'].portions], [0.6])

    def test_only_the_larger_drain_counts(self):
        drains.update(self.mother, self.ledger())  # hunger takes 1.2 an hour more
        self.assertEqual({k: round(v, 2) for k, v in drains.settle(self.mother, {'hunger': -5, 'energy': 3, 'luck': -2}).items()},
                         {'hunger': -3.8, 'energy': 3, 'luck': -2})
        self.assertEqual(drains.settle(self.mother, {'hunger': -1})['hunger'], 0)

    def test_occult_mothers(self):
        self.mother.occult_types = KINDS.MERMAID
        drains.update(self.mother, self.ledger())
        self.assertEqual(self.rate('hygiene'), 0.8)
        self.mother.occult_types = KINDS.FAIRY
        drains.update(self.mother, self.ledger(-0.9))
        self.assertEqual(self.rate('fun'), 0.6)
        drains.an_hour(self.mother, self.ledger(-0.9))
        self.assertEqual(self.changes, [('appetite', drains.APPETITE)])

    def test_a_vampire_pays_with_what_she_has(self):
        self.mother.occult_types = KINDS.VAMPIRE
        self.stats = {'thirst': Stat(1), 'vampire energy': Stat(1)}
        drains.update(self.mother, self.ledger())
        self.assertEqual(self.rate('thirst'), 1.2)
        drains.an_hour(self.mother, self.ledger(back=0.9))
        self.assertEqual(self.changes, [('vampire energy', drains.PRESSED_ENERGY)])
        self.changes.clear()
        drains.an_hour(self.mother, self.ledger(-0.9))
        self.assertEqual(self.changes, [('energy', drains.PRESSED_BLADDER)])

    def test_a_werewolf_minds_after_a_while(self):
        self.mother.occult_types, ledger = KINDS.WEREWOLF, self.ledger(-0.9)
        for _ in range(4):
            drains.an_hour(self.mother, ledger)
        self.assertEqual(self.changes, [('fury', drains.FURY)] * 2)

    def test_a_kick_on_the_bladder(self):
        drains.kicked(self.mother, self.ledger(0.9).living)
        self.assertEqual(self.changes, [])
        drains.kicked(self.mother, self.ledger(-0.9).living)
        self.assertEqual([need for need, _ in self.changes], ['bladder'])


if __name__ == '__main__':
    unittest.main()
