import os
import random
import re
import struct
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path[:0] = [os.path.join(ROOT, 'src')]

from gravida.gesture_data import FEELINGS, GESTURES, LYING, OWN, TOUCHES, choices
from gravida.ledger import Fetus
from gravida.sensations import (contraction, contraction_harm, contraction_mood, moon_stirs,
                                movement, movement_chance, ran_too_far, still_felt)

HOUR = 1 / 72


def baby(age=0.5, condition=0.0, **details):
    return Fetus(1, 0, 1, False, age=age, natural=1.0, condition=condition, **details)


def live(start, end, found=(), hour=HOUR, runs=300):
    """Average number of times contractions begin, and hours they last."""
    rng, begun, hours = random.Random(1), 0, 0
    for _ in range(runs):
        strength, age = 0, start
        while age < end:
            before, strength = strength, contraction(strength, age, found, hour, rng.random())
            begun += strength > 0 and before == 0
            hours += strength > 0
            age += hour
    return begun / runs, hours / runs


class MovementTests(unittest.TestCase):
    def felt(self, start, end, condition=0.0, hour=HOUR, **details):
        total, age = 0, start
        while age < end:
            total += movement_chance(baby(age, condition), hour, **details)
            age += hour
        return total

    def test_nothing_in_the_first_trimester_or_after_a_loss(self):
        self.assertEqual(movement_chance(baby(0.32), HOUR), 0)
        self.assertEqual(movement_chance(baby(lost=True), HOUR), 0)

    def test_a_few_times_a_pregnancy_and_more_later_on(self):
        middle, late = self.felt(0.34, 2 / 3), self.felt(2 / 3, 0.97)
        self.assertTrue(1 < middle < 3 and 2 < late < 5, (middle, late))

    def test_longer_pregnancies_do_not_feel_more(self):
        self.assertAlmostEqual(self.felt(0.34, 0.97), self.felt(0.34, 0.97, hour=HOUR / 10),
                               delta=0.4)

    def test_care_makes_it_livelier_and_harm_quieter(self):
        chances = [movement_chance(baby(condition=c), HOUR) for c in (-0.1, 0, 0.1)]
        self.assertEqual(chances, sorted(chances))
        self.assertLess(chances[0] * 4, chances[1])

    def test_nights_and_the_right_moon(self):
        day = movement_chance(baby(), HOUR, ('WEREWOLF',), False, 'full moon')
        night = movement_chance(baby(), HOUR, ('WEREWOLF',), True, 'new moon')
        moon = movement_chance(baby(), HOUR, ('WEREWOLF',), True, 'full moon')
        self.assertTrue(day < night < moon)
        self.assertTrue(moon_stirs(['FAIRY'], 'third quarter'))
        self.assertFalse(moon_stirs([], 'full moon'))
        self.assertFalse(moon_stirs([], 'waxing gibbous'))
        self.assertLess(moon_stirs(['MERMAID'], 'waxing gibbous'), moon_stirs(['WEREWOLF'], 'full moon'))

    def test_moods(self):
        self.assertIsNone(movement([]))
        self.assertEqual(movement([baby()]), 'kicks')
        self.assertEqual(movement([baby(condition=0.05)]), 'kicks_strong')
        self.assertEqual(movement([baby(condition=-0.05)]), 'kicks_weak')
        self.assertEqual(movement([baby(), baby()]), 'kicks_many')


class ContractionTests(unittest.TestCase):
    def test_rare_at_first_and_common_later(self):
        self.assertEqual(live(0, 1 / 3)[0], 0)
        middle, late = live(0.34, 2 / 3)[0], live(2 / 3, 0.97)[0]
        self.assertTrue(0.15 < middle < 0.5 and 0.7 < late < 1.6, (middle, late))

    def test_mild_ones_pass_by_themselves(self):
        begun, hours = live(0.34, 2 / 3)
        self.assertAlmostEqual(begun, hours, delta=0.01)

    def test_strain_brings_them_on_and_rest_stops_them(self):
        self.assertGreater(live(0.7, 0.9, ['exhausted'])[1], 3 * live(0.7, 0.9)[1])
        for relief in ('sleep', 'rest', 'water'):
            self.assertEqual(contraction(3, 0.9, ['exhausted', relief], HOUR, 0.0), 0)

    def test_a_short_run_is_fine_and_a_long_one_wears_off(self):
        self.assertFalse(ran_too_far(40, 0.9))
        self.assertTrue(ran_too_far(60, 0.9))
        self.assertFalse(ran_too_far(60, 0.5))
        self.assertGreater(live(0.7, 0.9, ['running'])[1], 3 * live(0.7, 0.9)[1])
        self.assertEqual(still_felt(60, ()), 30)
        self.assertEqual(still_felt(60, ['rest']), 0)

    def test_pushing_on_makes_them_stronger_up_to_a_limit(self):
        for age, most in ((0.5, 2), (0.9, 3)):
            strength = 1
            for _ in range(5):
                strength = contraction(strength, age, ['heat'], HOUR, 1.0)
            self.assertEqual(strength, most)

    def test_only_the_strongest_do_harm_and_only_a_little(self):
        self.assertEqual(contraction_harm(2, 0.9, HOUR), 0)
        self.assertEqual(contraction_harm(3, 0.5, HOUR), 0)
        self.assertTrue(-0.02 < 12 * contraction_harm(3, 0.9, HOUR) < 0)

    def test_moods(self):
        self.assertEqual([contraction_mood(s) for s in range(4)],
                         [None, 'tight', 'tight_strong', 'tight_strong'])


class GestureTests(unittest.TestCase):
    def test_a_ghosts_baby_is_liveliest_in_the_small_hours(self):
        ghostly = Fetus(1, 0, 1, False, age=0.5, natural=1.0, haunted=True)
        plain = Fetus(1, 0, 1, False, age=0.5, natural=1.0)
        late, evening = (movement_chance(ghostly, 0.01, (), True, None, hour) for hour in (2, 22))
        self.assertGreater(late, evening)
        self.assertEqual(evening, movement_chance(plain, 0.01, (), True, None, 2))

    def test_every_feeling_works_without_packs(self):
        for feeling in FEELINGS:
            self.assertTrue(choices(feeling, 'stand', lambda pack: pack is None), feeling)
        for feeling in list(FEELINGS) + sorted(set(OWN) - {'contraction'}):
            self.assertTrue(choices(feeling, 'sit', lambda pack: pack is None), feeling)

    def test_every_gesture_is_used(self):
        named = {n for names in FEELINGS.values() for n in names}
        self.assertEqual(named | set(OWN) | {name + '_lying' for name in LYING}, set(GESTURES))
        self.assertLessEqual(set(TOUCHES.values()), set(OWN))

    def test_the_clips_are_swapped(self):
        try:
            import numpy  # noqa: F401
        except ImportError:
            self.skipTest('the package builder needs numpy')
        sys.path.insert(0, os.path.join(ROOT, 'tools', 'tuning'))
        from build_tuning import machine
        old = [b'@ClipController(clip=%s, loop_count=#1)\0' % n for n in (b'a_x', b'a_seated_x')]
        first, second = 8, 8 + len(old[0])
        padding = -second % 4
        second += padding
        model = struct.pack('<2I', first, second - 4) + old[0] + bytes(padding) + old[1]
        data = machine(model, 'new_x', 'new_seated_x')
        read = [re.match(rb'[^\0]+', data[i + struct.unpack_from('<I', data, i)[0]:]).group()
                for i in (0, 4)]
        self.assertEqual(read, [b'@ClipController(clip=new_x, loop_count=#1)',
                                b'@ClipController(clip=new_seated_x, loop_count=#1)'])

        # On a bed the machine is for another posture.
        texts = old + [b'sit\0', b'sit--FullBody\0', b'sit--UpperBody\0', b'Pregnancy_Buff\0', b'sitTemplate\0']
        model, places = b'\1' * 28 + b'\0' * 4, []
        for text in texts:
            places.append(len(model))
            model += text + bytes(-len(text) % 4)
        model = struct.pack('<7I', *(at - 4 * i for i, at in enumerate(places))) + model[28:]
        data = machine(model, 'new_x', None, lying=True)
        read = [re.match(rb'[^\0]+', data[i + struct.unpack_from('<I', data, i)[0]:]).group() for i in (8, 12, 16, 20, 24)]
        self.assertEqual(read, [b'bed_Relax', b'bed_Relax--FullBody', b'bed_Relax--UpperBody', b'Gravida_Lying', b'bedIKRef'])

    def test_on_a_bed_only_what_works_there(self):
        self.assertEqual(choices('hug', 'lie', lambda pack: True), ['hug_lying'])
        self.assertEqual(choices(3, 'lie', lambda pack: True), [])


if __name__ == '__main__':
    unittest.main()
