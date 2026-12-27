import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'morph'))

from gravida import body
from gravida.body import CHEST, FADE_HOURS, HIPS, next_amounts, slider_id, targets


class BodyTests(unittest.TestCase):
    def test_chest_starts_before_the_hips(self):
        self.assertEqual(targets(0), {CHEST: 0, HIPS: 0})
        early = targets(0.2)
        self.assertGreater(early[CHEST], 0.1)
        self.assertEqual(early[HIPS], 0)
        self.assertEqual(targets(1), {CHEST: 0.5, HIPS: 0.6})
        self.assertEqual(targets(3), targets(1))

    def test_growth_never_goes_back_during_pregnancy(self):
        amounts, previous = {}, {CHEST: 0, HIPS: 0}
        for hour in range(73):
            amounts = next_amounts(amounts, hour / 72, hour)
            for key in amounts:
                self.assertGreaterEqual(amounts[key], previous[key])
            previous = amounts
        self.assertEqual(amounts, targets(1))

    def test_fades_to_nothing_after_birth(self):
        amounts, hours = targets(1), 0
        while any(amounts.values()):
            amounts = next_amounts(amounts, None, hours)
            hours += 1
            self.assertLess(hours, 24 * 7)
        self.assertGreater(hours, 24 * 4)

    def test_a_new_pregnancy_does_not_shrink_a_fading_body_at_once(self):
        result = next_amounts({CHEST: 0.3, HIPS: 0.4}, 0.0, FADE_HOURS + 1)
        self.assertEqual(result, {CHEST: 0.3, HIPS: 0.4})

    def test_slider_ids_match_the_package(self):
        self.assertEqual(slider_id('yfBelly_Big_Shape'), slider_id('YFBELLY_big_shape'))
        self.assertEqual((CHEST, HIPS), (0x375948E94D9C1B07, 0x0EEA3B1F3C0811BA))
        self.assertEqual(body.WOLF_CHEST, slider_id('Gravida_WolfChest'))
        self.assertEqual(body.WOLF_GROWTH, slider_id('Gravida_WolfGrowth'))


    def test_growth_is_noticed_three_times_and_fading_never(self):
        amounts, felt = {}, []
        for hour in range(73):
            after = next_amounts(amounts, hour / 72, hour)
            felt += [(part, hour) for part in body.noticed(amounts, after)]
            amounts = after
        self.assertEqual([p for p, _ in felt].count('chest'), 3)
        self.assertEqual([p for p, _ in felt].count('hips'), 3)
        for hour in range(200):
            after = next_amounts(amounts, None, hour)
            self.assertEqual(body.noticed(amounts, after), [])
            amounts = after

    def test_dairy_adds_a_little_and_wears_off(self):
        plain = next_amounts({}, 0.5, 1)
        self.assertAlmostEqual(next_amounts({}, 0.5, 1, dairy=1)[CHEST], plain[CHEST] + 0.05)
        most = next_amounts({}, 0.5, 1, dairy=9)
        self.assertAlmostEqual(most[CHEST], plain[CHEST] + 0.15)
        self.assertEqual(most[HIPS], plain[HIPS])
        amounts = most
        for hour in range(1, 49):
            amounts = next_amounts(amounts, 0.5, hour)
        self.assertEqual(amounts, plain)

    def test_dairy_needs_pregnancy_or_nursing(self):
        self.assertEqual(next_amounts({}, None, 1, dairy=3), {CHEST: 0, HIPS: 0})

    def test_nursing_keeps_the_chest_but_not_the_hips(self):
        amounts = targets(1)
        for hour in range(24 * 7):
            amounts = next_amounts(amounts, None, hour, nursing=True)
        self.assertEqual(amounts, {CHEST: 0.55, HIPS: 0})
        for hour in range(24 * 7):
            amounts = next_amounts(amounts, None, hour)
        self.assertEqual(amounts, {CHEST: 0, HIPS: 0})

    def test_nursing_without_a_pregnancy_starts_slowly(self):
        amounts = next_amounts({}, None, 1, nursing=True)
        self.assertEqual(amounts[CHEST], 0.05)

    def test_beast_form_chest_follows_and_stays_smooth(self):
        self.assertEqual(body.with_wolf_chest({}), {body.WOLF_CHEST: 1.0})
        self.assertEqual(body.with_wolf_chest(targets(1))[body.WOLF_GROWTH], 0.5)
        self.assertEqual(body.with_wolf_chest({CHEST: 0.5}, large=0.2)[body.WOLF_GROWTH], 0.7)
        self.assertEqual(body.with_wolf_chest({CHEST: 0.7}, large=0.9)[body.WOLF_GROWTH], 1.0)
        self.assertEqual(body.with_wolf_chest({}, small=1.0), {body.WOLF_CHEST: 0.3})

    def test_beast_form_clothes_do_not_grow_twice(self):
        self.assertNotIn(CHEST, body.with_wolf_chest({CHEST: 0.5, HIPS: 0.3}))

    def test_beast_form_keeps_how_far_the_chest_has_grown(self):
        for large in (0.0, 0.123, 0.374, 0.5):
            for step in range(11):
                amounts = {HIPS: 0.6}
                if step:
                    amounts[CHEST] = round(step * 0.05, 2)
                beast = body.with_wolf_chest(amounts, large)
                self.assertEqual(body.without_wolf_chest(beast, large), amounts)
        self.assertEqual(body.without_wolf_chest({CHEST: 0.4}), {CHEST: 0.4})

    def test_nursing_names(self):
        for name in ('baby_Mixer_BabyFeed_Body_Succeed',
                     'socials_Infant_CradleHold_BabyFeed_Body_Succeed',
                     'pandasama:interaction_Baby_BreastFeed_SucceedWhileCarried',
                     'Pandasama:socials_Targeted_Friendly_Toddler_breastfeed_from_adult'):
            self.assertTrue(body.is_nursing_name(name), name)
        for name in ('baby_Mixer_BabyFeed_Body_Fail', 'baby_Mixer_BabyFeed_Bottle_Succeed',
                     'horseSocials_FoalToHorse_Touching_Nurse', 'sim_Feed_Infant_Body_Chooser'):
            self.assertFalse(body.is_nursing_name(name), name)


if __name__ == '__main__':
    unittest.main()
