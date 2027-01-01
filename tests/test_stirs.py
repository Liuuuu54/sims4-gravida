import os
import random
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path[:0] = [os.path.join(ROOT, 'src')]

from gravida.ledger import Fetus
from gravida.stir_data import (ANSWERS, FAVOURITES, KINDS, LEANINGS, LIVELY, doing, kind_of_stir,
                               leaning, stir_chance, strength)


def baby(who, age=0.9, condition=0.0, natural=1.0):
    seed = next(s for s in range(999) if leaning(Fetus(1, 0, s, False)) == who)
    return Fetus(1, 0, seed, False, age=age, natural=natural, condition=condition)


class DoingTests(unittest.TestCase):
    def test_names_from_the_game_and_its_packs(self):
        for name, kind in (('stereo_Dance', 'music'), ('si_YogaMat_Practice', 'moving'),
                           ('violin_Practice', 'music'), ('SingTogether', 'music'), ('groupSing', 'music'),
                           ('swim_LapsLoop', 'moving'), ('food_Eat_Active', 'meal'),
                           ('Func_VacuumCleaner', 'loud'), ('beachTowel_Nap', 'still'),
                           ('SpinningBike_Ride', 'moving')):
            self.assertIn(kind, doing([name]), name)

    def test_words_inside_other_words_do_not_count(self):
        for name in ('UniversityHousing', 'bedSingle', 'Advertising', 'browse_affordance',
                     'Interaction_Skill', 'Pressing', 'sim-stand', 'override_Bridge', 'cheat_Seat'):
            self.assertEqual(doing([name]), [], name)

    def test_moving_is_never_rest(self):
        self.assertEqual(doing([], is_moving=True, is_resting=True), ['moving'])
        self.assertEqual(doing([], is_resting=True), ['still'])


class TemperTests(unittest.TestCase):
    def test_tables_are_complete(self):
        self.assertEqual((set(LIVELY), set(FAVOURITES)), (set(LEANINGS), set(LEANINGS)))
        used = {kind for kinds in list(FAVOURITES.values()) + list(ANSWERS.values()) for kind in kinds}
        self.assertLessEqual(used, set(KINDS))

    def test_the_same_thing_does_not_move_every_baby(self):
        self.assertEqual(stir_chance(baby('cautious'), ['loud']), 0)
        self.assertGreater(stir_chance(baby('sensitive'), ['loud']), stir_chance(baby('sensitive'), []))
        self.assertGreater(stir_chance(baby('sunny'), ['music']), stir_chance(baby('sunny'), []))
        self.assertLess(stir_chance(baby('calm'), ['music']), stir_chance(baby('calm'), []))

    def test_nothing_shows_early_and_weak_babies_move_less(self):
        self.assertEqual(stir_chance(baby('wiggly', 0.4), ['still']), 0)
        self.assertLess(stir_chance(baby('calm', condition=-0.08), []), stir_chance(baby('calm'), []))

    def test_favourites_show(self):
        rng = random.Random(1)
        seen = [kind_of_stir(baby('intense'), (), rng) for _ in range(3000)]
        self.assertGreater(min(map(seen.count, ('relay', 'poke'))), 2 * max(map(seen.count, ('turn', 'limbs'))))

    def test_strength(self):
        found = [strength([baby('sunny', age)], setting)
                 for age, setting in ((0.4, 0.6), (0.6, 0.6), (0.9, 0.6), (0.9, 0.2), (0.9, 0))]
        self.assertEqual(found, [None, '_small', '', '_small', None])

    def test_care_decides_how_strong_and_how_often(self):
        small, ordinary, big = (baby('sunny', condition=c) for c in (-0.06, 0.0, 0.08))
        self.assertEqual([strength([each], 0.6) for each in (small, ordinary, big)], ['_small', '', '_large'])
        born_small = baby('sunny', natural=0.95)
        chances = [stir_chance(each, []) for each in (small, born_small, ordinary, big)]
        self.assertTrue(chances[0] < chances[1] < chances[2] == chances[3], chances)
        self.assertEqual(strength([small, big], 0.6), '_large')

    def test_temper_tips_an_ordinary_baby_only(self):
        self.assertEqual([strength([baby(who)], 0.6) for who in ('calm', 'sunny', 'intense')], ['_small', '', '_large'])
        self.assertEqual(strength([baby('intense', condition=-0.06)], 0.6), '_small')
        self.assertEqual(strength([baby('calm', condition=0.08)], 0.6), '_large')


if __name__ == '__main__':
    unittest.main()
