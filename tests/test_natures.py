import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gravida.ledger import Fetus
from gravida.natures import MOST_TEMPER, NATURES, live_hour


def baby(age=0.9, condition=0.0):
    return Fetus(1, 0, 1, False, age=age, natural=1.0, condition=condition)


def hour(*types, age=0.9, condition=0.0, found=(), fed=(), **more):
    babies = [(baby(age, condition), [kind] if kind else []) for kind in types]
    return live_hour(babies, set(found), set(fed), **more)


class GhostTests(unittest.TestCase):
    def hour(self, condition, is_night=True, occults=(), **more):
        fetus = baby(condition=condition)
        fetus.haunted = True
        return live_hour([(fetus, list(occults))], set(), {'plasma'}, is_night=is_night, **more)

    def test_a_ghosts_baby_only_shows_after_dark(self):
        for condition in (-0.05, 0.0, 0.05):
            effects = self.hour(condition, is_night=False)
            self.assertEqual((effects.needs, effects.moods), ({}, {}))
        self.assertEqual(self.hour(0.0).moods, {})

    def test_it_calms_her_or_plays_with_the_lights(self):
        well, badly = self.hour(0.05), self.hour(-0.05)
        self.assertEqual((well.calms, well.flickers, set(well.moods)), (True, False, {'ghost_gift'}))
        self.assertEqual((badly.calms, badly.flickers, set(badly.moods)),
                         (False, True, {'ghost_toll'}))
        self.assertEqual((well.needs, badly.needs), ({'fun': 3}, {'energy': -3}))

    def test_it_comes_on_top_of_the_type(self):
        both = self.hour(-0.05, occults=['VAMPIRE'])
        self.assertEqual(set(both.moods), {'ghost_toll', 'vampire_toll'})
        self.assertEqual(both.needs['energy'], -3)  # the same kind never adds up


class NatureTests(unittest.TestCase):
    def test_human_babies_ask_for_nothing(self):
        effects = hour(None, found=['sunlight'], is_night=True, phase='full moon')
        self.assertEqual((effects.needs, effects.moods), ({}, {}))

    def test_needs_grow_and_the_right_meal_settles_them(self):
        for kind, meal in (('VAMPIRE', 'plasma'), ('WEREWOLF', 'meat')):
            amounts = [hour(kind, age=age).needs['hunger'] for age in (0.1, 0.5, 0.9)]
            self.assertTrue(0 > amounts[0] > amounts[1] > amounts[2] > -8, amounts)
            fed = hour(kind, fed=[meal])
            self.assertNotIn('hunger', fed.needs)
            self.assertNotIn(kind.lower() + '_need', fed.moods)

    def test_the_same_kind_never_adds_up(self):
        one, two = hour('VAMPIRE'), hour('VAMPIRE', 'VAMPIRE', 'WEREWOLF')
        self.assertEqual(one.needs['hunger'], two.needs['hunger'])
        self.assertEqual(set(two.moods), {'vampire_need', 'werewolf_need'})

    def test_nights_with_a_vampire(self):
        well = hour('VAMPIRE', condition=0.05, is_night=True)
        self.assertGreater(well.needs['energy'], 0)
        self.assertNotIn('energy', hour('VAMPIRE', condition=0.05).needs)
        self.assertNotIn('energy', hour('VAMPIRE', is_night=True).needs)
        moon = hour('VAMPIRE', is_night=True, phase='new moon')
        self.assertGreater(moon.needs['energy'], well.needs['energy'])
        self.assertLess(moon.needs['hunger'], hour('VAMPIRE').needs['hunger'])
        self.assertNotIn('energy', hour('VAMPIRE', phase='new moon').needs)  # by day

    def test_a_vampire_doing_badly_takes_strength(self):
        for effects in (hour('VAMPIRE', condition=-0.05, is_night=True, phase='new moon'),
                        hour('VAMPIRE', condition=0.05, found=['sunlight'])):
            self.assertLess(effects.needs['energy'], 0)

    def test_mothers_of_the_same_type(self):
        effects = hour('VAMPIRE', mother=['VAMPIRE'])
        self.assertEqual(set(effects.needs), {'thirst'})
        self.assertGreater(effects.needs['thirst'], hour('VAMPIRE').needs['hunger'])
        effects = hour('WEREWOLF', mother=['HUMAN', 'WEREWOLF'])
        self.assertGreater(effects.needs['fury'], 0)
        self.assertEqual(effects.temper, 0)
        self.assertGreater(effects.needs['hunger'], hour('WEREWOLF').needs['hunger'])

    def days_of_temper(self, hours=72, **more):
        temper, rages, warned = 0.0, 0, False
        for _ in range(hours):
            effects = hour('WEREWOLF', temper=temper, fed=['meat'], **more)
            warned |= 'werewolf_need' in effects.moods
            if effects.rages:
                self.assertTrue(warned)
                self.assertLess(effects.needs['fun'], 0)
            temper, rages = effects.temper, rages + effects.rages
            self.assertTrue(0 <= temper < MOST_TEMPER)
        return rages

    def test_temper_builds_up_and_bursts(self):
        self.assertEqual(self.days_of_temper(), 3)
        self.assertGreater(self.days_of_temper(condition=-0.05), 3)
        self.assertGreater(self.days_of_temper(is_night=True, phase='full moon'), 3)
        self.assertEqual(self.days_of_temper(found=['sleep']), 0)

    def test_a_daily_workout_keeps_the_peace(self):
        temper = 0.0
        for i in range(96):
            found = ['light exercise'] if i % 12 < 2 else []
            effects = hour('WEREWOLF', temper=temper, found=found)
            self.assertFalse(effects.rages)
            temper = effects.temper

    def test_instincts_while_awake(self):
        self.assertIn('werewolf_gift', hour('WEREWOLF', condition=0.05).moods)
        self.assertNotIn('werewolf_gift', hour('WEREWOLF', condition=0.05, found=['sleep']).moods)

    def test_temper_goes_with_the_baby(self):
        self.assertEqual(hour(None, temper=80).temper, 0)

    def test_crystals_keep_an_alien_company(self):
        alone, held = hour('ALIEN'), hour('ALIEN', found=['crystals'])
        self.assertLess(alone.needs['social'], hour('ALIEN', mother=['ALIEN']).needs['social'])
        self.assertEqual((alone.drain, held.needs, held.moods), (0, {}, {}))
        self.assertGreater(held.drain, hour('ALIEN', age=0.1, found=['crystals']).drain)
        moon = hour('ALIEN', found=['crystals'], is_night=True, phase='waning crescent')
        self.assertLess(moon.drain, held.drain)
        self.assertGreater(moon.needs['energy'], 0)

    def test_an_alien_shares_its_energy_or_takes_hers(self):
        well = hour('ALIEN', condition=0.05, found=['crystals'])
        self.assertGreater(well.needs['energy'], 0)
        self.assertNotIn('energy', hour('ALIEN', condition=0.05).needs)
        badly = hour('ALIEN', condition=-0.05, found=['crystals'])
        self.assertLess(badly.needs['energy'], 0)
        self.assertGreater(badly.drain, well.drain)

    def test_a_fairy_lives_on_feelings(self):
        self.assertLess(hour('FAIRY').needs['fun'], 0)
        self.assertEqual(set(hour('FAIRY', mother=['FAIRY']).needs), {'appetite'})
        fed = hour('FAIRY', fed=['emotions'])
        self.assertEqual((fed.needs, fed.moods), ({}, {}))

    def test_a_fairy_and_luck(self):
        def luck(condition, phase=None):
            return hour('FAIRY', condition=condition, fed=['emotions'], is_night=True,
                        phase=phase).needs.get('luck', 0)
        self.assertGreater(luck(0.05, 'first quarter'), luck(0.05))
        self.assertGreater(luck(0.05), luck(0.05, 'third quarter'))
        self.assertGreater(luck(0, 'first quarter'), 0)
        self.assertLess(luck(0, 'third quarter'), 0)
        self.assertLess(luck(-0.05, 'third quarter'), luck(-0.05))

    def test_gloom_fills_a_fairy_up(self):
        gloom, warned, hours = 0.0, False, 0
        while hours < 48:
            effects = hour('FAIRY', found=['gloom'], fed=['emotions'], gloom=gloom)
            gloom, hours = effects.gloom, hours + 1
            warned |= 'fairy_gloom' in effects.moods
            if effects.overflows:
                break
        self.assertTrue(warned and 8 <= hours <= 12, hours)
        self.assertLess(effects.needs['luck'], 0)
        self.assertEqual(hour('FAIRY', found=['joy'], gloom=15).gloom, 0)
        self.assertEqual(hour(None, gloom=80).gloom, 0)

    def test_a_mermaid_wants_water_and_sings(self):
        dry = hour('MERMAID')
        self.assertLess(dry.needs['hygiene'], hour('MERMAID', mother=['MERMAID']).needs['hygiene'])
        wet = hour('MERMAID', fed=['splash'])
        self.assertEqual((wet.needs, wet.moods, wet.voice), ({}, {}, 0))
        self.assertEqual(hour('MERMAID', is_night=True, phase='waxing gibbous').needs, {})
        song = hour('MERMAID', condition=0.05, fed=['splash'])
        tide = hour('MERMAID', fed=['splash'], is_night=True, phase='waning gibbous')
        self.assertTrue(tide.voice > song.voice > 0)
        self.assertEqual(hour('MERMAID', condition=0.05, found=['sleep']).voice, 0)
        shriek = hour('MERMAID', condition=-0.05, is_night=True, phase='waning gibbous')
        self.assertLess(shriek.voice, 0)
        self.assertLess(shriek.needs['energy'], 0)

    def hours_to_a_burst(self, **more):
        magic, warned = 0.0, False
        for hours in range(1, 100):
            effects = hour('WITCH', magic=magic, **more)
            magic = effects.magic
            warned |= 'witch_need' in effects.moods
            if effects.bursts:
                self.assertTrue(warned)
                self.assertEqual((effects.help_chance, magic), (0, 0))
                return hours
        return None

    def test_magic_builds_up_until_she_lets_it_out(self):
        self.assertTrue(12 <= self.hours_to_a_burst() <= 24)
        self.assertLess(self.hours_to_a_burst(condition=-0.05), self.hours_to_a_burst())
        for release in ('magic', 'creating'):
            self.assertIsNone(self.hours_to_a_burst(found=[release]))

    def test_small_favours_cost_magic(self):
        self.assertGreater(hour('WITCH', condition=0.05, magic=50).help_chance, 0)
        self.assertEqual(hour('WITCH', condition=0.05).help_chance, 0)  # nothing to do it with
        self.assertEqual(hour('WITCH', condition=-0.05, magic=50).help_chance, 0)
        moon = hour('WITCH', magic=50, is_night=True, phase='waxing crescent')
        self.assertGreater(moon.help_chance, hour('WITCH', condition=0.05, magic=50).help_chance)

    def test_a_spellcaster_mother_holds_it_herself(self):
        effects = hour('WITCH', mother=['WITCH'], condition=0.05, magic=50)
        self.assertGreater(effects.needs['charge'], 0)
        self.assertGreater(effects.help_chance, 0)
        self.assertFalse(effects.bursts)

    def test_a_dormant_mother_bears_it_better(self):
        for kind, need in (('VAMPIRE', 'hunger'), ('WEREWOLF', 'hunger'), ('ALIEN', 'social'),
                           ('FAIRY', 'fun'), ('MERMAID', 'hygiene')):
            half = hour(kind, mother=['HUMAN', 'dormant ' + kind]).needs
            self.assertEqual(set(half), {need})  # nothing only an occult has
            self.assertAlmostEqual(half[need], hour(kind).needs[need] / 2)
            other = 'dormant WITCH' if kind != 'WITCH' else 'dormant ALIEN'
            self.assertEqual(hour(kind, mother=[other]).needs, hour(kind).needs)
        self.assertAlmostEqual(hour('WITCH', mother=['dormant WITCH']).magic,
                               hour('WITCH').magic / 2)
        self.assertAlmostEqual(hour('WEREWOLF', mother=['dormant WEREWOLF']).temper,
                               hour('WEREWOLF').temper / 2)

    def test_every_mood_has_a_name_a_text_and_a_reason(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'tuning'))
        from texts import TEXTS
        for kind in NATURES:
            for condition in (-0.05, 0.05):
                for temper in (0, 70):
                    effects = hour(kind, condition=condition, is_night=True, temper=temper,
                                   gloom=temper, magic=temper)
                    for name, reason in effects.moods.items():
                        for key in (name, name + '_text', 'from_' + reason.replace(' ', '_')):
                            self.assertIn(key, TEXTS)


if __name__ == '__main__':
    unittest.main()
