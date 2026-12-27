import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gravida.care import change, conditions
from gravida.care_data import BUFFS, RATES, TRACKERS
from gravida.ledger import Fetus, Ledger

ALCOHOL, EATING = 10225413114014980059, 10966401506789345715
HOUR = 1 / 72


def live(found, hours, **fetus):
    ledger = Ledger([Fetus(1, 0, 1, False, size=1.0, **fetus)])
    for _ in range(hours):
        ledger.care(change(found, HOUR))
    return ledger.fetuses[0].size


class CareTests(unittest.TestCase):
    def test_every_kind_has_a_rate(self):
        self.assertLessEqual(set(BUFFS) | {t[1] for t in TRACKERS}, set(RATES))

    def test_buffs_are_recognised(self):
        self.assertEqual(conditions(['Buff_Object_Drink_Bartending_2_Foodie', 'x'], {}),
                         {'drinking': 1.0})
        self.assertEqual(conditions(['buff_Food_Cooking_3', 'buff_Food_Cooking_2_Foodie'], {}),
                         {'good meal': 1.0})
        self.assertEqual(conditions(['buff_Food_Cooking_1'], {}), {})

    def test_trackers_replace_buffs(self):
        drink = ['buff_Object_Drink_Bartending_2']
        self.assertEqual(conditions(drink, {ALCOHOL: 0}), {})
        self.assertEqual(conditions([], {ALCOHOL: 5}), {'drinking': 0.5})
        self.assertEqual(conditions([], {EATING: -150}), {'good meal': 1.0})
        self.assertEqual(conditions([], {EATING: 100}), {'poor diet': 1.0})

    def test_one_bad_evening_barely_matters(self):
        self.assertGreater(live({'drinking': 1}, 5, resilience=1.4), 0.975)

    def test_habits_add_up(self):
        self.assertAlmostEqual(live({'starving': 1, 'drinking': 1}, 72, resilience=1.0), 0.9)
        self.assertGreater(live({'good meal': 1, 'sleep': 0.4}, 72), 1.08)

    def test_tough_babies_lose_less(self):
        self.assertGreater(live({'drinking': 1}, 24, resilience=0.6),
                           live({'drinking': 1}, 24, resilience=1.4))

    def test_no_change_without_time(self):
        self.assertEqual(change({'drinking': 1}, 0), 0)
        self.assertEqual(change({'drinking': 1}, -1), 0)
        self.assertEqual(change({'drinking': 1}, 1), change({'drinking': 1}, 0.05))


if __name__ == '__main__':
    unittest.main()
