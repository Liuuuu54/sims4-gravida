import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gravida.ledger import LARGEST, MAX_FETUSES, SMALLEST, Fetus, Ledger


def pregnancy(*ages, size=1.0):
    return Ledger(Fetus(1, 0, i, False, age=age, size=size) for i, age in enumerate(ages))


class ConceptionTests(unittest.TestCase):
    def test_kinds(self):
        ledger = Ledger()
        self.assertEqual(ledger.conception_kind(0), 'first')
        ledger.add(0, father_id=1, seed=1, is_male=False)
        self.assertEqual(ledger.conception_kind(24), 'superfecundation')
        self.assertEqual(ledger.conception_kind(25), 'superfetation')

    def test_superfetation_only_in_the_first_trimester(self):
        self.assertEqual(pregnancy(0.33).conception_kind(30), 'superfetation')
        late = pregnancy(0.34)
        self.assertIsNone(late.conception_kind(30))
        self.assertEqual(late.chance(30), 0)
        self.assertEqual(late.add(30, 2, 2, True), [])

    def test_two_fathers_at_two_times(self):
        ledger = Ledger()
        ledger.add(0, father_id=1, seed=1, is_male=False)
        ledger.grow(0.1)
        same_day = ledger.add(10, father_id=2, seed=2, is_male=True)[0]
        self.assertEqual(same_day.age, ledger.fetuses[0].age)
        ledger.grow(0.1)
        later = ledger.add(40, father_id=3, seed=3, is_male=True)[0]
        self.assertEqual(later.age, 0)
        self.assertEqual([f.father_id for f in ledger.fetuses], [1, 2, 3])

    def test_chance_falls_and_babies_are_capped(self):
        ledger = Ledger()
        ledger.add(0, 1, 1, False)
        first = ledger.chance(1)
        ledger.add(1, 2, 2, False)
        self.assertLess(ledger.chance(2), first)
        self.assertEqual(len(ledger.add(2, 3, 3, False, identical=9)), MAX_FETUSES - 2)
        self.assertIsNone(ledger.conception_kind(3))


class GrowthTests(unittest.TestCase):
    def test_identical_twins_stay_alike_and_others_differ(self):
        ledger = Ledger()
        ledger.add(0, 1, 5, True, identical=2, occult='WEREWOLF')
        ledger.add(1, 2, 6, False)
        ledger.care(-0.05)
        ledger.grow(0.5)
        first, second, other = ledger.to_data()
        self.assertEqual(first, second)
        self.assertNotEqual(first['resilience'], other['resilience'])

    def test_harm_differs_but_size_stays_in_range(self):
        tough = Fetus(1, 0, 1, False, size=1.0, resilience=0.6)
        fragile = Fetus(1, 0, 1, False, size=1.0, resilience=1.4)
        for fetus in (tough, fragile):
            fetus.care(-0.05)
        self.assertGreater(tough.size, fragile.size)
        tough.care(9)
        fragile.care(-9)
        self.assertEqual((tough.size, fragile.size), (LARGEST, SMALLEST))

    def test_a_late_fetus_is_premature_at_birth(self):
        ledger = pregnancy(0.3, 0.0)
        ledger.grow(0.7)
        self.assertEqual([f.is_premature for f in ledger.fetuses], [False, True])

    def test_belly_matches_the_plan(self):
        for ages, size, expected in [
                ((), 1, 0), ((1,), 1, 1.0), ((1, 1), 1, 1.15), ((1, 1, 1), 1, 1.3),
                ((1,) * 6, 1, 1.3), ((1, 1, 1), 1.12, 1.45), ((0.8, 0.3), 1, 0.845),
                ((0.8, 0.8), 1, 0.92)]:
            with self.subTest(ages=ages, size=size):
                self.assertAlmostEqual(pregnancy(*ages, size=size).belly(), expected)

    def test_saving_round_trip(self):
        ledger = Ledger()
        ledger.add(0, 2 ** 63, 5, True, identical=2, occult='VAMPIRE', origin='WOOHOO')
        ledger.grow(0.123)
        data = json.loads(json.dumps(ledger.to_data()))
        data[0]['from_the_future'] = 1
        self.assertEqual(Ledger.from_data(data).to_data(), ledger.to_data())


if __name__ == '__main__':
    unittest.main()
