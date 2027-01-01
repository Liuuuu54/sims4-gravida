"""Live whole pregnancies hour by hour, with stand-ins for the game."""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))

GAME = ('alarms', 'clock', 'animation', 'animation.animation_interaction', 'animation.animation_overlay', 'animation.arb',
        'animation.arb_element', 'services', 'sims4', 'sims4.common', 'sims4.log', 'sims4.math', 'sims4.resources', 'terrain',
        'interactions', 'interactions.aop', 'interactions.context', 'interactions.priority',
        'interactions.base', 'interactions.base.super_interaction', 'interactions.base.interaction',
        'interactions.utils', 'interactions.utils.pregnancy_interactions', 'lunar_cycle',
        'lunar_cycle.lunar_cycle_enums', 'objects', 'objects.components',
        'objects.components.types', 'sims', 'sims.occult', 'sims.occult.occult_enums',
        'sims.occult.occult_tracker', 'sims.pregnancy', 'sims.pregnancy.pregnancy_enums',
        'sims.pregnancy.pregnancy_tracker', 'sims.sim_info_mixin', 'sims.sim_info_types', 'sims.sim_spawner',
        'protocolbuffers', 'protocolbuffers.Localization_pb2', 'sickness',
        'sickness.sickness_service', 'statistics', 'statistics.base_statistic')
OURS = ('gravida.pregnancy', 'gravida.drains', 'gravida.gestures', 'gravida.overlays', 'gravida.moods', 'gravida.marks', 'gravida.hooks')
with mock.patch.dict(sys.modules, {name: mock.MagicMock() for name in GAME}):
    from gravida import pregnancy
for name in OURS:
    sys.modules.pop(name, None)

from gravida.ledger import Fetus, Ledger  # noqa: E402

HOUR = 100 / 72


class Stat:
    max_value = 100

    def __init__(self, value):
        self.value = value

    def get_value(self):
        return self.value

    def set_value(self, value):
        self.value = value


class Mother:
    is_human, age, species, is_pregnant, sim_id = True, 5, 1, True, 1
    occult_types = 1

    def __init__(self, start, *babies):
        self.stat = Stat(start * 100)
        tracker = self.pregnancy_tracker = mock.MagicMock()
        tracker.is_pregnant = True
        tracker.PREGNANCY_COMMODITY_MAP = {1: 'pregnancy'}
        tracker.gravida_ledger = self.ledger = Ledger(babies)
        tracker.clear_pregnancy.side_effect = lambda: setattr(self, 'is_pregnant', False)

    def has_trait(self, _):
        return False

    def get_tracker(self, _):
        return self

    def get_statistic(self, _):
        return self.stat


def baby(age, condition=0.0):
    return Fetus(1, 0, 1, False, age=age, natural=1.0, condition=condition, resilience=1.0,
                 sex_settled=True)


class PregnancyTests(unittest.TestCase):
    def live(self, mother, found, luck=1.0, until=97, **switches):
        """Returns the moods in order, each once, and whether she grieved."""
        settings = dict(pregnancy_loss=True, premature_births=True, overdue_births=True)
        settings.update(switches)
        seen, last = [], set()

        def show(_, names=()):
            last.clear()
            last.update(names)
            seen.extend(n for n in sorted(names) if n not in seen)
        with mock.patch.object(pregnancy, '_is_covered', return_value=True), \
                mock.patch.object(pregnancy.settings, 'get', settings.get), \
                mock.patch.object(pregnancy, 'care_conditions', return_value=set(found)), \
                mock.patch.object(pregnancy.random, 'random', return_value=luck), \
                mock.patch.object(pregnancy, 'occult_names', return_value=[]), \
                mock.patch.object(Ledger, 'is_outdated', return_value=False), \
                mock.patch.object(pregnancy.moods, 'show', show), \
                mock.patch.object(pregnancy.gestures, 'play') as play, \
                mock.patch.object(pregnancy.overlays, 'play'), \
                mock.patch.object(pregnancy, 'drains', settle=lambda _, amounts: amounts), \
                mock.patch.object(pregnancy.moods, 'feel') as feel:
            pregnancy.update_care(mother)
            for _ in range(100):
                if not mother.is_pregnant or mother.stat.value >= until:
                    break
                mother.stat.value += HOUR
                pregnancy.update_care(mother)
            else:
                self.fail('she never goes into labor')
        self.last_moods = last
        self.gestures = [call[0][1] for call in play.call_args_list]
        self.felt = [call[0][1] for call in feel.call_args_list]
        return seen, 'grief' in self.felt

    def test_a_baby_changes_her_needs_once_an_hour_until_labor(self):
        with mock.patch.object(pregnancy.needs, 'change') as change:
            self.live(Mother(0.5, baby(0.5)), ())
            change.assert_not_called()
        mother = Mother(0.5, baby(0.5))
        effects = mock.Mock(drain=0, voice=0, magic=0, overflows=False, bursts=False,
                            help_chance=0, needs={'hunger': -3}, moods={'vampire_need': 'no plasma'}, temper=7,
                            rages=True, calms=False, flickers=False)
        with mock.patch.object(pregnancy.needs, 'change') as change, \
                mock.patch.object(pregnancy, 'live_hour', return_value=effects) as hour:
            moods, _ = self.live(mother, ())
        self.assertIn('vampire_need', moods)
        self.assertIn('werewolf_rage', self.felt)
        self.assertEqual(mother.ledger.temper, 7)
        self.assertEqual(self.last_moods, set())
        change.assert_called_with(mother, 'hunger', -3)
        self.assertEqual(change.call_count, hour.call_count - 1)  # the first call only looks

    def test_a_ghosts_baby_reaches_the_world_around_her(self):
        effects = mock.Mock(drain=0, voice=0, overflows=False, bursts=False, help_chance=0,
                            needs={}, moods={}, rages=False, calms=True, flickers=True)
        with mock.patch.object(pregnancy, 'live_hour', return_value=effects), \
                mock.patch.object(pregnancy.surroundings, 'calm') as calm, \
                mock.patch.object(pregnancy.surroundings, 'flicker') as flicker:
            self.live(Mother(0.5, baby(0.5)), (), until=52)
        self.assertTrue(calm.called and flicker.called)

    def test_an_ordinary_pregnancy_ends_on_time(self):
        mother = Mother(0.5, baby(0.5))
        moods, grieved = self.live(mother, ())
        self.assertEqual((moods, grieved), ([], False))
        self.assertAlmostEqual(mother.ledger.oldest_age, 0.98, delta=0.015)

    def test_good_care_keeps_them_in_until_the_younger_one_is_ready(self):
        mother = Mother(0.5, baby(0.5), baby(0.2))
        moods, _ = self.live(mother, ['good meal', 'sleep'])
        self.assertEqual(moods, ['human_care', 'overdue'])
        self.assertEqual(self.last_moods, set())  # nothing once labor began
        self.assertFalse(mother.ledger.fetuses[1].is_premature)
        self.assertTrue(1.04 < mother.ledger.oldest_age <= 1.12)
        ages = [f.age for f in mother.ledger.fetuses]
        self.assertAlmostEqual(ages[0] - ages[1], 0.3)

    def test_holding_labor_survives_saving(self):
        mother = Mother(0.95, baby(1.03, 0.05))
        self.live(mother, ())
        self.assertAlmostEqual(mother.ledger.oldest_age, 1.05, delta=0.03)

    def test_overdue_can_be_switched_off(self):
        mother = Mother(0.5, baby(0.5, 0.1))
        self.live(mother, (), overdue_births=False)
        self.assertLess(mother.ledger.oldest_age, 1.0)

    def test_loss_ends_a_single_pregnancy(self):
        mother = Mother(0.4, baby(0.4, -0.06))
        moods, grieved = self.live(mother, ['drinking', 'starving'], luck=0.0)
        self.assertIn('near_loss', moods)
        self.assertTrue(grieved)
        self.assertFalse(mother.is_pregnant)

    def test_only_the_harmed_one_is_lost(self):
        mother = Mother(0.4, baby(0.4, 0.05), baby(0.4, -0.09))
        _, grieved = self.live(mother, ['drinking'], luck=0.0, until=50)
        self.assertTrue(grieved and mother.is_pregnant)
        self.assertEqual([f.lost for f in mother.ledger.fetuses], [False, True])

    def test_no_loss_when_switched_off_or_when_care_improves(self):
        for found, switch in ((['drinking'], False), (['good meal'], True)):
            mother = Mother(0.4, baby(0.4, -0.12))
            _, grieved = self.live(mother, found, luck=0.0, until=55, pregnancy_loss=switch)
            self.assertFalse(grieved or mother.ledger.fetuses[0].lost)

    def test_early_labor_and_its_stillborn_sibling(self):
        mother = Mother(0.65, baby(0.65, -0.1), baby(0.4))
        moods, _ = self.live(mother, (), luck=0.0)
        self.assertIn('near_labor', moods)
        self.assertTrue(mother.ledger.in_labor)
        with mock.patch.object(pregnancy.settings, 'get', return_value=True):
            self.assertEqual([pregnancy._is_born(f) for f in mother.ledger.fetuses], [True, False])
        with mock.patch.object(pregnancy.settings, 'get', return_value=False):
            self.assertTrue(all(map(pregnancy._is_born, mother.ledger.fetuses)))

    def test_contractions_grow_while_she_pushes_on(self):
        mother = Mother(0.7, baby(0.7))
        moods, _ = self.live(mother, ['heat'], luck=0.0, until=75, premature_births=False)
        self.assertIn('tight_strong', moods)
        self.assertEqual(self.gestures[:3], [2, 3, 3])
        self.assertLess(mother.ledger.fetuses[0].condition, -0.005)

    def test_rest_ends_contractions(self):
        mother = Mother(0.7, baby(0.7))
        mother.ledger.tight = 3
        self.live(mother, ['rest'], until=72)
        self.assertEqual((mother.ledger.tight, self.gestures[0]), (0, 'relief'))

    def test_babies_are_felt_but_not_while_she_sleeps(self):
        self.live(Mother(0.5, baby(0.5)), ['rest'], luck=0.0, until=52)
        self.assertEqual(set(self.felt), {'kicks'})
        self.assertLessEqual(set(self.gestures), {'startle', 'touch_l', 'touch_r', 'hug', 'soothe'})
        self.assertTrue(self.gestures)
        self.live(Mother(0.5, baby(0.5, -0.05)), ['rest'], luck=0.0, until=52)
        self.assertEqual((set(self.felt), set(self.gestures)), ({'kicks_weak'}, {'soothe'}))
        self.live(Mother(0.5, baby(0.5)), ['sleep'], luck=0.0, until=52)
        self.assertEqual(self.felt + self.gestures, [])

    def test_signs_of_early_labor_never_mix_with_practice(self):
        mother = Mother(0.6, baby(0.6, -0.1))
        moods, _ = self.live(mother, ['heat'], luck=0.0, until=68)
        self.assertIn('near_labor', moods)
        self.assertFalse([m for m in moods if m.startswith('tight')])

    def test_sips_of_one_drink_are_one_meal(self):
        mother = mock.Mock(sim_id=5)
        with mock.patch.object(pregnancy, 'now', return_value=10):
            for food_id in (1, 1, 1, 2):
                pregnancy.ate(mother, ['object_drink_milk'], food_id)
            self.assertEqual(pregnancy.dairy_meals(mother), 2)
        with mock.patch.object(pregnancy, 'now', return_value=35):
            self.assertEqual(pregnancy.dairy_meals(mother), 0)


class BellyTests(unittest.TestCase):
    def test_a_new_stage_never_makes_it_jump(self):
        mother = Mother(0.4, Fetus(1, 0, 1, False, age=0.4, natural=1.0))
        mother.pregnancy_progress = 0.0
        mother.pregnancy_tracker.gravida_born = 0
        sim = mock.MagicMock(sim_info=mother)
        with mock.patch.object(pregnancy, 'get_ledger', lambda _: mother.ledger):
            pregnancy.update_belly(mother)
            ours = mother.pregnancy_progress
            for value in (0.0, 0.33, 1.0, None):
                pregnancy._game_sets_belly(sim, value)
                self.assertEqual(mother.pregnancy_progress, ours)
            mother.pregnancy_tracker.gravida_born = 1  # the birth hides it
            pregnancy._game_sets_belly(sim, 0.0)
            self.assertEqual(mother.pregnancy_progress, 0.0)
        with mock.patch.object(pregnancy, 'get_ledger', lambda _: None):
            pregnancy._game_sets_belly(sim, 0.7)
            self.assertEqual(mother.pregnancy_progress, 0.7)


if __name__ == '__main__':
    unittest.main()
