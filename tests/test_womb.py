import os
import random
import sys
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path[:0] = [os.path.join(ROOT, 'src')]

from gravida import position, settings, womb
from gravida.gesture_data import OWN, reaction
from gravida.stir_data import OCCULT_STIRS
from gravida.ledger import Fetus


def baby(seed=1, x=None, y=0.0, age=0.9):
    fetus = Fetus(1, 0, seed, False, age=age, natural=1.0)
    if x is not None:
        fetus.place = (x, y)
    return fetus


def shape(*living, age=0.9, tight=0, strength=0.6, is_female=True):
    return womb.sliders(living, age, tight, strength, is_female)


class PlaceTests(unittest.TestCase):
    def test_the_same_after_loading(self):
        self.assertEqual(womb.place(baby(7)), womb.place(baby(7)))
        self.assertNotEqual(womb.place(baby(7)), womb.place(baby(8)))

    def test_twins_from_one_seed_do_not_share_a_place(self):
        living = [baby(7), baby(7), baby(7)]
        womb.make_room(living)
        self.assertEqual(len({womb.place(f) for f in living}), 3)

    def test_every_movement_has_a_gesture_and_stays_inside(self):
        rng, seen = random.Random(1), set()
        living = [baby(seed) for seed in range(3)]
        for _ in range(2000):
            seen.add(womb.stir(rng.sample(living, rng.choice((1, 1, 1, 2, 3))), (), rng))
            for fetus in living:
                self.assertTrue(all(abs(v) <= 0.95 for v in womb.place(fetus)))
        self.assertEqual(len(seen), 7 + 6 + 2 + 2 + 2 + 1 + 1 + 2)
        for stir in seen:
            self.assertLessEqual({reaction(stir, rng) for _ in range(20)}, set(OWN))

    def test_occult_babies_have_a_movement_of_their_own(self):
        rng = random.Random(3)
        for name, stir in OCCULT_STIRS.items():
            seen = [womb.stir([baby(1)], (), rng, [name]) for _ in range(500)]
            self.assertTrue(0.1 < seen.count(stir) / 500 < 0.3)
            self.assertEqual(set(seen) & set(OCCULT_STIRS.values()), {stir})
            self.assertEqual(reaction(stir, rng), stir)
        self.assertFalse({womb.stir([baby(1)], (), rng) for _ in range(500)} & set(OCCULT_STIRS.values()))

    def test_a_roll_goes_the_way_it_is_shown(self):
        for start, shown in ((0.7, 'turn_lr'), (-0.7, 'turn_rl')):
            fetus = baby(x=start)
            with mock.patch.object(womb, 'kind_of_stir', return_value='turn'):
                self.assertEqual(womb.stir([fetus]), shown)
            self.assertLess(fetus.place[0] * start, 0)

    def test_touching(self):
        left, right = baby(x=0.8), baby(x=-0.5)
        womb.answer([left, right])
        self.assertGreater(left.place[0], 0.8)
        self.assertEqual(right.place, (-0.5, 0.0))
        position.nudge([left], random.Random(1))
        self.assertLess(abs(left.place[0]), 0.6)
        self.assertLessEqual(left.place[1], 0)


class SliderTests(unittest.TestCase):
    def test_nothing_early_or_when_turned_off(self):
        self.assertEqual(shape(baby(x=0.9), age=0.05), {})
        self.assertEqual(set(shape(baby(x=0.9), age=0.2)), {womb.ROOT['F']})
        self.assertEqual(set(shape(baby(x=0.9), strength=0.0)), {womb.FULL['F'], womb.ROOT['F']})
        self.assertEqual(shape(), {})

    def test_the_bulge_is_where_the_baby_is(self):
        found = shape(baby(x=0.9))
        self.assertEqual(max(womb.BULGES, key=lambda key: found.get(womb.BULGES[key], 0)), 'ML')

    def test_high_low_wide_and_hard(self):
        high, low = womb.SHAPE['High'], womb.SHAPE['Low']
        self.assertIn(high, shape(baby(x=0, y=0.8)))
        self.assertIn(low, shape(baby(x=0, y=-0.8)))
        self.assertNotIn(womb.SHAPE['Wide'], shape(baby(x=0)))
        self.assertIn(womb.SHAPE['Wide'], shape(baby(x=0.8), baby(x=-0.8)))
        self.assertNotIn(womb.SHAPE['Tight'], shape(baby(x=0)))
        self.assertIn(womb.SHAPE['Tight'], shape(baby(x=0), tight=1))

    def test_clothes_follow_the_body_of_their_wearer(self):
        for is_female, sex in ((True, 'F'), (False, 'M')):
            found = shape(baby(x=0, y=0.8), is_female=is_female)
            self.assertEqual(found[womb.SHAPE_CLOTHES['High', sex]], found[womb.SHAPE['High']])
            self.assertTrue(set(found) & set(womb.SHAPE_CLOTHES.values())
                            <= {womb.SHAPE_CLOTHES[name, sex] for name in womb.SHAPES})

    def test_the_belly_sinks_late(self):
        low = womb.SHAPE['Low']
        amounts = [shape(baby(x=0, age=age), age=age).get(low, 0) for age in (0.5, 0.85, 0.95, 1.0)]
        self.assertEqual(amounts[:2], [0, 0])
        self.assertTrue(0 < amounts[2] < amounts[3] <= womb.SAG)

    def test_it_grows_out_of_the_pelvis(self):
        sizes = [i / 100 for i in range(146)]
        for now, then in zip(sizes, sizes[1:]):  # a little every hour, and never back
            self.assertTrue(0 <= womb.shown(then) - womb.shown(now) < 0.03)
            self.assertLessEqual(womb.rootedness(0.5, now), womb.rootedness(0.5, then))
        self.assertLess(womb.shown(0.3), 0.08)
        self.assertGreater(womb.rootedness(0.3, 0.3), 2 * womb.shown(0.3))
        self.assertEqual([womb.shown(size) for size in (0, 0.9, 1.0)], [0, 0.9 * womb.SMALLER[0], womb.SMALLER[0]])
        late = [womb.shown(*each) for each in ((1.0, 1), (1.15, 2), (1.3, 3), (1.45, 4))]
        self.assertEqual(late, sorted(late))
        self.assertLess(womb.rootedness(0.9, 0.9), womb.rootedness(1.0, 1.0))

    def test_it_reaches_the_ribs_late_and_sooner_with_twins(self):
        self.assertEqual(womb.fullness(0.4, 0.4), 0)
        self.assertEqual(womb.fullness(0.9, 0.9), 1)
        self.assertLess(womb.fullness(1.0, 1.0), 1)
        self.assertLess(womb.fullness(0.7, 0.7), womb.fullness(0.7, 0.8))

    def test_several_babies_push_it_ahead(self):
        self.assertEqual([womb.aheadness(count, 0.9) for count in (1, 2, 3, 5)], [0, 0.5, 1, 1])
        self.assertEqual(womb.aheadness(3, 0.3), 0)
        self.assertIn(womb.AHEAD['M'], shape(baby(x=0.8), baby(x=-0.8), is_female=False, strength=0))

    def test_it_never_jumps_and_always_arrives(self):
        now, goal = shape(baby(x=0.8)), shape(baby(x=-0.8, y=-0.5), tight=2)
        for _ in range(50):
            following = womb.ease(now, goal)
            self.assertTrue(all(abs(following.get(key, 0) - now.get(key, 0)) <= womb.STEP + 1e-9
                                for key in set(now) | set(following)))
            now = following
        self.assertEqual(now, goal)
        self.assertEqual(womb.ease({1: 0.05}, {}), {})

    def test_never_a_spike(self):
        crowd = [baby(seed, x=0.8 * (-1) ** seed, y=0.7) for seed in range(6)]
        found = shape(*crowd, age=1.1, tight=3, strength=1.0)
        self.assertTrue(set(found) <= set(womb.SLIDERS))
        broad = set(womb.ROOT.values()) | set(womb.AHEAD.values())  # wide and flat, so they may be complete
        self.assertLessEqual(max(v for k, v in found.items() if k not in broad), womb.MOST_SHAPE)


class SettingTests(unittest.TestCase):
    def test_only_sensible_values(self):
        fits = settings._fits
        self.assertTrue(fits(True, False) and fits(1, 0.6) and fits(0, 0.6) and fits(0.3, 0.6))
        self.assertFalse(fits(1, True) or fits(True, 0.6) or fits(5, 0.6) or fits('1', 0.6))


if __name__ == '__main__':
    unittest.main()
