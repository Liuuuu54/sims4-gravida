import os
import random
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path[:0] = [os.path.join(ROOT, 'src')]

from gravida import position, womb
from gravida.ledger import Fetus, Ledger
from gravida.stir_data import leaning


def baby(place=(0.0, 0.0), back=0.0, age=0.9, who='sunny', natural=1.0, skip=0):
    seed = [s for s in range(999) if leaning(Fetus(1, 0, s, False)) == who][skip]
    return Fetus(1, 0, seed, False, age=age, natural=natural, place=place, back=back)


LOW, HIGH, BEHIND = baby((0, -0.9)), baby((0, 0.9)), baby(back=0.9)


class PressureTests(unittest.TestCase):
    def test_where_it_lies_decides(self):
        self.assertEqual([position.presses_on(f) for f in (LOW, HIGH, BEHIND, baby())],
                         ['bladder', 'stomach', 'back', None])
        self.assertIsNone(position.presses_on(baby((0, -0.9), age=0.2)))

    def test_only_one_mood_at_a_time(self):
        self.assertEqual([position.mood(each) for each in ([baby()], [LOW], [LOW, LOW], [LOW, HIGH])],
                         [None, 'press_bladder', 'press_bladder', 'press_many'])

    def test_never_worse_than_the_game(self):
        for living in ([LOW], [BEHIND], [LOW, HIGH, BEHIND], [baby(natural=1.12)] * 6):
            self.assertTrue(all(0 < share <= 1 for share in position.shares(living).values()))

    def test_more_and_bigger_babies_cost_more(self):
        one, two, three = (position.shares([baby()] * count) for count in (1, 2, 3))
        for need in position.SHARES:
            self.assertTrue(one[need] < two[need] < three[need])
        self.assertLess(position.shares([baby(natural=0.92)])['hunger'], one['hunger'])
        self.assertGreater(position.shares([baby(natural=1.1)])['hunger'], one['hunger'])

    def test_pressure_costs_what_it_presses_on(self):
        free = position.shares([baby()])
        self.assertGreater(position.shares([LOW])['bladder'], free['bladder'])
        self.assertEqual(position.shares([LOW])['energy'], free['energy'])
        self.assertGreater(position.shares([BEHIND])['energy'], free['energy'])


class NudgeTests(unittest.TestCase):
    def test_it_always_helps_and_lasts(self):
        rng = random.Random(1)
        for place, back in (((0.2, -0.9), 0), ((0.2, 0.9), 0), ((0.2, 0), 0.9)):
            fetus = baby(place, back)
            while not position.nudge([fetus], rng):
                self.assertIsNotNone(position.presses_on(fetus))
            hours = fetus.rests
            for _ in range(hours):
                for _ in range(3):
                    womb.stir([fetus], (), rng)
                    self.assertIsNone(position.presses_on(fetus))
                position.an_hour_later([fetus])
            self.assertEqual(fetus.rests, 0)

    def test_only_those_that_press_are_moved(self):
        low, fine = baby((0, -0.9)), baby((0.6, 0.1), skip=1)
        rng = random.Random(2)
        while not position.nudge([low, fine], rng):
            pass
        self.assertEqual((fine.place, fine.rests), ((0.6, 0.1), 0))

    def test_big_ones_and_many_are_harder(self):
        self.assertGreater(position.gives_way(baby(), 1), position.gives_way(baby(natural=1.1), 1))
        self.assertGreater(position.gives_way(baby(), 1), position.gives_way(baby(), 3))
        self.assertGreaterEqual(position.gives_way(baby(natural=1.1), 6), position.LEAST)

    def test_feeling_a_baby_is_no_way_to_move_it(self):
        fetus = baby((0, -0.9))
        womb.answer([fetus])
        self.assertEqual(position.presses_on(fetus), 'bladder')


class SavingTests(unittest.TestCase):
    def test_the_position_is_saved(self):
        fetus = baby((0.31, -0.52), 0.7)
        fetus.rests = 4
        found = Ledger.from_numbers(Ledger([fetus]).to_numbers()).fetuses[0]
        self.assertEqual((found.place, found.back, found.rests), ((0.31, -0.52), 0.7, 4))

    def test_older_saves(self):
        data = Ledger([baby()]).to_data()
        for name in ('place', 'back', 'rests'):
            del data[0][name]
        found = Ledger.from_data(data).fetuses[0]
        self.assertIsNone(found.place)
        self.assertEqual(found.back, Fetus(1, 0, found.seed, False).back)
        self.assertEqual(womb.place(found), found.place)


class BalanceTests(unittest.TestCase):
    def test_one_baby_is_often_no_trouble(self):
        rng = random.Random(4)
        for age, least, most in ((0.6, 0.3, 0.55), (0.85, 0.3, 0.6), (0.98, 0.4, 0.75)):
            pressing = 0
            for skip in range(60):
                fetus = Fetus(1, 0, skip, False, age=age, natural=1.0)
                womb.place(fetus)
                for _ in range(60):
                    womb.stir([fetus], (), rng)
                    pressing += position.presses_on(fetus) is not None
            self.assertTrue(least < pressing / 3600 < most, (age, pressing / 3600))


if __name__ == '__main__':
    unittest.main()
