import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path[:0] = [os.path.join(ROOT, 'src'), os.path.join(ROOT, 'tools', 'tuning')]

from gravida import position, settings
from gravida.birth import (early_labor_chance, holds_labor, is_stillborn, loss_chance,
                           nears_early_labor, nears_loss, outcome, woohoo_labor_chance)
from gravida.care_data import OCCULTS, RATES
from gravida.bloodlines import OURS  # noqa: E402
from gravida.gesture_data import PACES, TOUCHES
from gravida.ids import fnv32, fnv64, text_key
from gravida.ledger import Fetus, Ledger
from texts import REASONS, TEXTS


def baby(change=0.0, age=1.0, natural=1.0):
    return Fetus(1, 0, 1, False, age=age, natural=natural, condition=change)


class OutcomeTests(unittest.TestCase):
    def test_care_decides_not_natural_size(self):
        for natural in (0.96, 1.0, 1.05):
            self.assertIsNone(outcome(baby(0.05, natural=natural)))
            self.assertEqual(outcome(baby(0.061, natural=natural)), 'robust')
            self.assertEqual(outcome(baby(-0.041, natural=natural)), 'frail')

    def test_premature_comes_first_unless_switched_off(self):
        self.assertEqual(outcome(baby(-0.1, age=0.7)), 'premature')
        self.assertEqual(outcome(baby(-0.05, age=0.7), allow_premature=False), 'frail')
        self.assertIsNone(outcome(baby(age=0.76)))

    def test_natural_size_survives_saving(self):
        ledger = Ledger([baby(0.03, natural=0.97)])
        again = Ledger.from_data(ledger.to_data()).fetuses[0]
        self.assertAlmostEqual(again.condition, 0.03)


class EarlyLaborTests(unittest.TestCase):
    def total(self, change):
        stays, hour = 1.0, 1 / 72
        for i in range(18):
            ledger = Ledger([baby(change, age=0.70 + i * hour), baby()])
            ledger.fetuses[1].age = 0.7
            stays *= 1 - early_labor_chance(ledger, hour)
        return 1 - stays

    def test_only_bad_harm_brings_it_on(self):
        self.assertEqual(self.total(0.05), 0)
        self.assertEqual(self.total(-0.03), 0)
        self.assertLess(self.total(-0.04), 0.1)
        self.assertTrue(0.3 < self.total(-0.1) < 0.5, self.total(-0.1))

    def test_only_in_its_window_and_once(self):
        self.assertEqual(early_labor_chance(Ledger([baby(-0.1, age=0.69)]), 0.01), 0)
        self.assertEqual(early_labor_chance(Ledger([baby(-0.1, age=0.96)]), 0.01), 0)
        ledger = Ledger([baby(-0.1, age=0.8)])
        ledger.start_early_labor()
        self.assertEqual(early_labor_chance(ledger, 0.01), 0)
        self.assertEqual(woohoo_labor_chance(ledger), 0)

    def test_babies_keep_their_age_once_labor_starts(self):
        ledger = Ledger([baby(age=0.72), baby(age=0.5)])
        ledger.start_early_labor()
        ledger = Ledger.from_data(ledger.to_data())
        ledger.grow_to(0.975)
        self.assertEqual([f.age for f in ledger.fetuses], [0.72, 0.5])

    def test_late_woohoo(self):
        self.assertEqual(woohoo_labor_chance(Ledger([baby(age=0.8)])), 0)
        self.assertGreater(woohoo_labor_chance(Ledger([baby(age=0.9)])), 0)


class StillbirthTests(unittest.TestCase):
    def test_only_the_too_young_and_only_in_early_labor(self):
        ledger = Ledger([baby(age=0.8), baby(age=0.5), baby(age=0.6)])
        self.assertFalse(any(map(is_stillborn, ledger.fetuses)))
        ledger.start_early_labor()
        self.assertEqual([is_stillborn(f) for f in ledger.fetuses], [False, True, False])

    def test_a_lone_younger_baby_does_not_bring_on_labor_it_cannot_survive(self):
        ledger = Ledger([baby(-0.1, age=0.8), baby(-0.1, age=0.5)])
        ledger.fetuses[0].lost = True
        self.assertEqual(early_labor_chance(ledger, 0.01), 0)
        self.assertEqual(woohoo_labor_chance(ledger), 0)


class LossTests(unittest.TestCase):
    def chance(self, change, age=0.45, warned=True):
        ledger = Ledger([baby(change, age=age)])
        ledger.fetuses[0].warned = warned
        return loss_chance(ledger, ledger.fetuses[0], 1 / 72)

    def test_only_after_long_harm_and_a_warning(self):
        self.assertEqual(self.chance(-0.09), 0)
        self.assertEqual(self.chance(-0.12, warned=False), 0)
        self.assertGreater(self.chance(-0.12), 0)
        self.assertGreater(self.chance(-0.15), self.chance(-0.12))
        self.assertLess(self.chance(-0.15), 0.12)

    def test_only_in_its_window(self):
        self.assertEqual(self.chance(-0.12, age=0.3), 0)
        self.assertEqual(self.chance(-0.12, age=0.56), 0)

    def test_the_warning_comes_first_and_goes_away(self):
        self.assertTrue(nears_loss(baby(-0.08, age=0.4)))
        self.assertFalse(nears_loss(baby(-0.07, age=0.4)))
        self.assertTrue(nears_early_labor(Ledger([baby(-0.05, age=0.6)])))
        self.assertFalse(nears_early_labor(Ledger([baby(-0.03, age=0.6)])))


class OverdueTests(unittest.TestCase):
    def last(self, *babies):
        ledger = Ledger(babies)
        for _ in range(40):
            if not holds_labor(ledger):
                break
            ledger.grow(1 / 72)
        return ledger

    def test_only_when_all_are_well_kept(self):
        self.assertAlmostEqual(self.last(baby(0.05, age=0.96)).oldest_age, 1.04, delta=0.015)
        self.assertEqual(self.last(baby(0.05, age=0.96), baby(age=0.96)).oldest_age, 0.96)
        self.assertEqual(self.last(baby(0.05, age=0.96), baby(-0.1, age=0.7)).oldest_age, 0.96)

    def test_a_younger_baby_is_no_longer_premature(self):
        ledger = self.last(baby(0.05, age=0.96), baby(0.05, age=0.96 - 0.33))
        self.assertFalse(ledger.fetuses[1].is_premature)
        self.assertLess(ledger.oldest_age, 1.12)


class TextTests(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(fnv32('trait_Quick_Learner'), 0x9A863049)
        self.assertEqual(fnv64('a'), 0xAF63BD4C8601B7BE)
        self.assertEqual(len({text_key(name) for name in TEXTS}), len(TEXTS))

    def test_every_mood_and_trait_has_texts(self):
        # moods.py needs the game, so read its list from the source.
        with open(os.path.join(ROOT, 'src', 'gravida', 'moods.py'), encoding='utf-8') as handle:
            source = handle.read().split('def mood_buff')[0]
        found = {}
        exec('\n'.join(l for l in source.splitlines() if not l.startswith(('import', 'from'))),
             found)
        names = found['MOODS'] + found['PASSING'] + ('robust', 'frail', 'premature') + tuple(
            side + kind.lower() for side in ('dormant_', 'awaken_') for kind in OURS)
        moods = {n for n in TEXTS if not n.startswith('from_')}
        self.assertEqual(moods, {n + end for n in names for end in ('', '_text')}
                         | {'awaken_yes', 'awaken_no', 'belly'}
                         | {'touch_' + name for name in list(TOUCHES) + list(PACES)})
        kinds = set(RATES).union(*OCCULTS.values())
        self.assertEqual(set(REASONS), kinds | set(position.MOODS) | {
            'grief', 'chest', 'hips', 'near_loss', 'near_labor', 'overdue', 'dairy', 'nursing',
            'tight', 'running', 'movement', 'touch', 'quiet night', 'moon',
             'no plasma', 'no meat', 'temper', 'vampire_gift', 'vampire_toll',
             'werewolf_gift', 'no crystals', 'alien_gift', 'alien_toll',
                             'no emotions', 'fairy_gift', 'fairy_toll', 'no splash',
                             'mermaid_gift', 'mermaid_toll', 'mermaid_song', 'mermaid_shriek',
                             'full of magic', 'witch_help', 'chill', 'ghost_gift',
                               'ghost_toll'})

    def test_the_official_name_of_fairies(self):
        self.assertNotIn('精靈', ''.join(chinese for _, chinese in TEXTS.values()))

    def test_every_text_exists_in_both_languages(self):
        for name, (english, chinese) in TEXTS.items():
            self.assertTrue(english and chinese, name)
            self.assertEqual(english.count('{'), chinese.count('{'), name)


class SettingsTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, 'gravida_settings.json')

    def test_first_run_writes_the_defaults(self):
        self.assertEqual(settings.load(self.path), settings.DEFAULTS)
        with open(self.path) as handle:
            self.assertEqual(json.load(handle), settings.DEFAULTS)

    def test_the_players_choice_is_read_and_kept(self):
        with open(self.path, 'w') as handle:
            handle.write('{"premature_births": false, "unknown": 1}')
        self.assertFalse(settings.load(self.path)['premature_births'])
        with open(self.path) as handle:  # switches added since then are written too
            self.assertEqual(json.load(handle), dict(settings.DEFAULTS, premature_births=False,
                                                     unknown=1))

    def test_a_damaged_file_is_left_alone(self):
        wrong = json.dumps(dict(settings.DEFAULTS, premature_births='no'))
        for text in ('{oops', '[]', wrong):
            with open(self.path, 'w') as handle:
                handle.write(text)
            self.assertEqual(settings.load(self.path), settings.DEFAULTS)
            with open(self.path) as handle:
                self.assertEqual(handle.read(), text)

    def test_no_folder_still_works(self):
        self.assertEqual(settings.load(None), settings.DEFAULTS)


if __name__ == '__main__':
    unittest.main()
