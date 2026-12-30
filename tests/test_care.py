import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gravida.care import change, conditions, kinds_of_food, felt
from gravida.care_data import BUFFS, FOODS, MOONS, OCCULTS, RATES
from gravida.ledger import Fetus

HOUR = 1 / 72
PLACES = {'sunlight', 'night sky', 'water', 'crystals', 'joy', 'gloom', 'creating'}.union(*MOONS.values())


def live(found, hours, occults=(), **fetus):
    fetus = Fetus(1, 0, 1, False, natural=1.0, **fetus)
    for _ in range(hours):
        fetus.care(change(found, HOUR, occults))
    return fetus.size


class CareTests(unittest.TestCase):
    def test_every_kind_is_used_and_can_happen(self):
        rated = set(RATES).union(*OCCULTS.values())
        self.assertEqual(set(BUFFS) | set(FOODS) - {'dairy'} | PLACES, rated)

    def test_every_type_has_a_moon_of_its_own(self):
        phases = [phase for phases in MOONS.values() for phase in phases]
        self.assertEqual(set(MOONS), set(OCCULTS))
        self.assertEqual((len(phases), len(set(phases))), (8, 8))
        self.assertGreater(change({'waning crescent'}, HOUR, ['ALIEN']), 0)
        self.assertEqual(change({'full moon'}, HOUR, ['ALIEN']), 0)

    def test_humans_have_no_moon_and_two_nights_share_one_effect(self):
        for phase in {phase for phases in MOONS.values() for phase in phases}:
            self.assertEqual(change({phase}, HOUR), 0)
            self.assertEqual(felt({phase}, [[]]), {})
        self.assertAlmostEqual(change({'waxing gibbous'}, HOUR, ['MERMAID']) * 2,
                               change({'full moon'}, HOUR, ['WEREWOLF']))

    def test_buffs_are_recognised(self):
        self.assertEqual(conditions(['Buff_Object_Drink_Bartending_2_Foodie', 'x']), {'drinking'})
        self.assertEqual(conditions(['buff_Food_Cooking_3', 'buff_Food_Cooking_2_Foodie']),
                         {'good meal'})
        self.assertEqual(conditions(['buff_Food_Cooking_1'], {'meat'}, ['water']),
                         {'meat', 'water'})

    def test_food_is_recognised(self):
        self.assertEqual(kinds_of_food(['object_drink_PlasmaPack_Medical']), {'plasma'})
        self.assertEqual(kinds_of_food(['recipe_Food_Homestyle_Grill_Steak-Single']), {'meat'})
        self.assertEqual(kinds_of_food(['object_Food_SalmonHerbCrusted']), {'seafood'})
        for name in ('recipe_Food_Bar_VeggieBurger', 'recipe_Food_Gourmet_SaltimboccaTofuChicken',
                     'recipe_Food_Homestyle_GardenSalad-Single'):
            self.assertEqual(kinds_of_food([name]), set(), name)

    def test_dairy_is_recognised(self):
        for name in ('recipe_Drink_Snack_Milk', 'object_Food_IceCream_Vanilla',
                     'object_Drink_Coffee_Latte', 'object_Food_MacNCheese'):
            self.assertEqual(kinds_of_food([name]), {'dairy'}, name)
        for names in (['object_Food_Yogurt', 'recipe_Food_Snack_Yogurt_LactoseFree'],
                      ['object_Drink_Coffee_MochaSoyMint'], ['object_Food_IceCream_MangoSorbet'],
                      ['object_Drink_Platter_Multi'], ['object_Cowplant_Milk'],
                      ['Pandasama:recipe_Drink_Breast_Milk']):
            self.assertNotIn('dairy', kinds_of_food(names), names)

    def test_one_bad_evening_barely_matters(self):
        self.assertGreater(live({'drinking'}, 5, resilience=1.4), 0.975)

    def test_habits_add_up(self):
        self.assertAlmostEqual(live({'starving', 'drinking'}, 72, resilience=1.0), 0.9)
        self.assertGreater(live({'good meal', 'sleep'}, 72), 1.1)

    def test_tough_babies_lose_less(self):
        self.assertGreater(live({'drinking'}, 24, resilience=0.6),
                           live({'drinking'}, 24, resilience=1.4))

    def test_every_occult_has_its_own_care_and_harm(self):
        self.assertEqual(set(OCCULTS), {'ALIEN', 'VAMPIRE', 'MERMAID', 'WITCH', 'WEREWOLF', 'FAIRY'})
        for occult, rates in OCCULTS.items():
            own = {kind for kind in rates if kind not in RATES}
            self.assertTrue([k for k in own if rates[k] > 0], occult)
            self.assertTrue([k for k in rates if rates[k] < RATES.get(k, 0)], occult)
            for kind in own:
                self.assertEqual(change({kind}, HOUR), 0)

    def test_twins_can_want_different_things(self):
        self.assertLess(change({'sunlight'}, HOUR, ['VAMPIRE']), 0)
        self.assertGreater(change({'sunlight'}, HOUR, ['FAIRY']), 0)
        self.assertGreater(change({'strenuous exercise'}, HOUR, ['WEREWOLF']), 0)
        self.assertLess(change({'strenuous exercise'}, HOUR), 0)

    def test_no_change_without_time(self):
        self.assertEqual(change({'drinking'}, 0), 0)
        self.assertEqual(change({'drinking'}, -1), 0)
        self.assertEqual(change({'drinking'}, 1), change({'drinking'}, 0.05))



class FeelingTests(unittest.TestCase):
    def test_each_baby_speaks_for_itself(self):
        self.assertEqual(felt({'sunlight'}, [[]]), {})
        self.assertEqual(felt({'sunlight'}, [['VAMPIRE'], ['FAIRY']]),
                         {('vampire', 'harm'): 'sunlight', ('fairy', 'care'): 'sunlight'})

    def test_only_the_strongest_of_each(self):
        self.assertEqual(felt({'rest', 'plasma', 'drinking', 'caffeine'}, [[], ['VAMPIRE']]),
                         {('vampire', 'care'): 'plasma', ('human', 'harm'): 'drinking'})
        self.assertEqual(felt({'heat'}, [['MERMAID']]), {('mermaid', 'harm'): 'heat'})

    def test_every_occult_has_both(self):
        for occult, rates in OCCULTS.items():
            for kind, rate in rates.items():
                side = 'care' if rate > 0 else 'harm'
                self.assertEqual(felt({kind}, [[occult]]), {(occult.lower(), side): kind})


if __name__ == '__main__':
    unittest.main()
