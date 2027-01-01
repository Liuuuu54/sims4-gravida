import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gravida.ledger import BEST, LARGEST, MAX_FETUSES, SMALLEST, WORST, Fetus, Ledger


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
        for fetus in ledger.fetuses:
            fetus.care(-0.05)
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
        self.assertEqual((tough.condition, fragile.condition), (BEST, WORST))
        self.assertTrue(SMALLEST <= fragile.size < tough.size <= LARGEST)

    def test_small_babies_can_be_harmed_as_much_as_big_ones(self):
        small, big = (Fetus(1, 0, 1, False, natural=n, resilience=1) for n in (0.96, 1.05))
        for fetus in (small, big):
            fetus.care(-0.12)
        self.assertAlmostEqual(small.condition, big.condition)
        self.assertEqual(small.size, SMALLEST)

    def test_saves_from_before_the_condition(self):
        old = {'father_id': 1, 'conceived_at': 0, 'seed': 1, 'is_male': False,
               'natural': 1.0, 'size': 0.95}
        self.assertAlmostEqual(Ledger.from_data([old]).fetuses[0].condition, -0.05)

    def test_a_lost_baby_stays_on_record_only(self):
        ledger = pregnancy(0.5, 0.4)
        ledger.fetuses[0].lost = True
        ledger = Ledger.from_data(ledger.to_data())
        ledger.grow_to(0.6)
        self.assertAlmostEqual(ledger.oldest_age, 0.6)
        self.assertAlmostEqual(ledger.oldest_living_age, 0.5)
        self.assertAlmostEqual(ledger.belly(), 0.5)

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


class GameSyncTests(unittest.TestCase):
    def test_known_babies_keep_their_care(self):
        ledger = Ledger()
        ledger.sync_first([(11, True), (22, False)], father_id=1, conceived_at=0)
        ledger.fetuses[1].care(0.05)
        size = ledger.fetuses[1].size
        ledger.add(5, 2, 33, True)
        ledger.sync_first([(11, False), (22, False), (22, False)], 1, 0)
        self.assertEqual([f.seed for f in ledger.fetuses], [11, 22, 22, 33])
        self.assertEqual(ledger.fetuses[1].size, size)
        self.assertFalse(ledger.fetuses[0].is_male)
        self.assertEqual([f.extra for f in ledger.fetuses], [False, False, False, True])

    def test_sex_settles_after_the_first_trimester(self):
        ledger = Ledger()
        ledger.sync_first([(1, True)], 1, 0)
        ledger.sync_first([(1, False)], 1, 0)
        self.assertFalse(ledger.fetuses[0].is_male)
        self.assertEqual(ledger.unsettled(), [])
        ledger.grow_to(0.4)
        for fetus in ledger.unsettled():
            fetus.sex_settled = True
        ledger.sync_first([(1, True)], 1, 0)
        self.assertFalse(ledger.fetuses[0].is_male)
        self.assertEqual(ledger.unsettled(), [])

    def test_another_mod_rerolls_the_seed(self):
        ledger = Ledger()
        ledger.sync_first([(1, True)], 1, 0, game_seed=50)
        self.assertTrue(ledger.is_outdated(60))
        self.assertIsNone(ledger.seed_to_restore(60))  # early: follow the new one
        ledger.fetuses[0].sex_settled = True
        self.assertEqual(ledger.seed_to_restore(60), 50)
        self.assertIsNone(ledger.seed_to_restore(50))

    def test_identical_twins_inherit_the_same(self):
        ledger = Ledger()
        ledger.sync_first([(1, True)], 1, 0)
        twins = ledger.add(5, 2, 9, True, identical=2)
        self.assertEqual(ledger.inherit(ledger.fetuses[0], [7]), [7])
        self.assertEqual(ledger.inherit(twins[0], [8]), [8])
        self.assertEqual(ledger.inherit(twins[1], [7]), [8])
        self.assertEqual(ledger.inherit(twins[0], [6]), [8])  # never rolled again

    def test_a_full_household_forgets_nobody(self):
        ledger = Ledger()
        ledger.sync_first([(1, True), (2, False)], 1, 0, game_seed=50)
        self.assertEqual(ledger.sync_first([], 1, 0, game_seed=50, is_full=True), [])
        self.assertEqual([f.seed for f in ledger.fetuses], [1, 2])
        ledger.sync_first([(2, False)], 1, 0, game_seed=50, is_full=True)
        self.assertEqual({f.seed for f in ledger.fetuses}, {1, 2})
        ledger.sync_first([(3, True)], 1, 0, game_seed=60, is_full=True)  # a reroll
        self.assertEqual([f.seed for f in ledger.fetuses], [3])

    def test_grow_to_keeps_the_gap(self):
        ledger = Ledger()
        ledger.sync_first([(1, True)], 1, 0)
        ledger.grow_to(0.3)
        ledger.add(30, 2, 2, True)
        ledger.grow_to(0.8)
        ledger.grow_to(0.5)  # never goes back
        self.assertAlmostEqual(ledger.fetuses[0].age, 0.8)
        self.assertAlmostEqual(ledger.fetuses[1].age, 0.5)

    def test_a_ghostly_parent_marks_only_that_conception(self):
        ledger = Ledger()
        ledger.sync_first([(1, True)], 1, 0, haunted=True)
        ledger.add(5, 2, 9, True)
        ledger.sync_first([(1, True)], 1, 0)  # alive again
        ledger.sync_first([(3, True)], 1, 0)  # a reroll
        self.assertEqual([f.haunted for f in ledger.fetuses], [True, False])
        saved = Ledger.from_numbers(ledger.to_numbers())
        self.assertEqual([f.haunted for f in saved.fetuses], [True, False])
        older = ledger.to_data()
        del older[0]['haunted']
        self.assertFalse(Ledger.from_data(older).fetuses[0].haunted)

    def test_the_pace_is_saved(self):
        for hurries in (False, True):
            ledger = Ledger([Fetus(1, 0, 1, False), Fetus(1, 0, 2, False)])
            ledger.hurries = hurries
            self.assertIs(Ledger.from_numbers(ledger.to_numbers()).hurries, hurries)

    def test_numbers_survive_saving(self):
        ledger = Ledger()
        ledger.sync_first([(2 ** 32 - 1, True)], 2 ** 63 + 5, 12.25)
        ledger.add(20, 2 ** 60, 7, False, occult=5)
        numbers = ledger.to_numbers()
        self.assertTrue(all(0 <= n < 2 ** 64 for n in numbers))
        self.assertEqual(Ledger.from_numbers(numbers).to_data(), ledger.to_data())
        self.assertIsNone(Ledger.from_numbers([]))
        self.assertIsNone(Ledger.from_numbers([5, 6]))
        self.assertIsNone(Ledger.from_numbers(numbers[:-2]))


if __name__ == '__main__':
    unittest.main()
