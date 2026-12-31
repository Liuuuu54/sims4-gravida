"""Follow one Sim with a dormant bloodline through a few nights."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

GAME = ('alarms', 'clock', 'services', 'sims4', 'sims4.log', 'sims4.localization',
        'sims4.resources', 'sims', 'sims.occult', 'sims.occult.occult_enums',
        'sims.sim_info_types', 'terrain', 'ui', 'ui.ui_dialog', 'zone',
        'gravida.surroundings', 'gravida.hooks', 'gravida.marks', 'gravida.pregnancy')
stubs = {name: mock.MagicMock() for name in GAME}
stubs['sims.sim_info_types'].Age.YOUNGADULT = 16
stubs['sims.occult.occult_enums'].OccultType = type('OccultType', (), {
    'HUMAN': 1, '__class_getitem__': classmethod(lambda cls, name: name)})
package = sys.modules.get('gravida')
before = dict(vars(package)) if package else None
with mock.patch.dict(sys.modules, stubs):
    from gravida import dormant
sys.modules.pop('gravida.dormant', None)
if package:  # leave nothing of the stand-ins to the other tests
    for name in set(vars(package)) - set(before):
        delattr(package, name)
    vars(package).update(before)


class Sim:
    is_human, age, is_pregnant, occult_types, sim_id = True, 16, False, 1, 7

    def __init__(self):
        self.has_trait = lambda _: False
        self.occult_tracker = mock.MagicMock()
        self.Buffs = SimpleNamespace(get_active_buff_types=lambda: [
            type(name, (), {}) for name in self.buffs])
        self.buffs = ()

    def get_sim_instance(self):
        return mock.MagicMock()


class DormantTest(unittest.TestCase):
    def setUp(self):
        dormant._asked.clear()
        self.sim, self.night, self.hour = Sim(), True, 24
        self.asked = []
        for name, new in {
                'dormant_type': lambda _: 'FAIRY', 'now': lambda: self.hour,
                '_moon': lambda: 'first quarter', '_recent_foods': lambda *_: set(),
                '_places': lambda _: {'night sky'}, 'get_water_depth': lambda *_: 0,
                'surroundings': SimpleNamespace(carries=lambda *_: False,
                                                has_nitelite=lambda _: True),
                'ask': lambda sim, kind: self.asked.append(kind),
                'services': mock.MagicMock()}.items():
            patch = mock.patch.object(dormant, name, new)
            patch.start()
            self.addCleanup(patch.stop)
        dormant.services.time_service().is_day_time = lambda: not self.night
        dormant.services.current_region.return_value = SimpleNamespace(guid64=421095)

    def test_asks_once_a_night(self):
        dormant.check(self.sim)
        self.assertEqual(self.asked, [])
        self.sim.buffs = ('buff_EP19World_FeelingEmotional',)
        for self.hour in (21, 22, 26):  # one night, past midnight
            dormant.check(self.sim)
        self.assertEqual(self.asked, ['FAIRY'])
        self.hour = 45
        dormant.check(self.sim)
        self.assertEqual(self.asked, ['FAIRY'] * 2)

    def test_never_by_day_too_young_or_pregnant(self):
        self.sim.buffs = ('buff_EP19World_FeelingEmotional',)
        for name, value in (('age', 8), ('is_pregnant', True), ('occult_types', 1 | 8)):
            with mock.patch.object(self.sim, name, value, create=True):
                dormant.check(self.sim)
                self.assertFalse(dormant.awaken(self.sim))
        self.night = False
        dormant.check(self.sim)
        self.assertEqual(self.asked, [])

    def test_signs(self):
        self.assertEqual(dormant.signs(self.sim), set())
        self.sim.buffs = ('Buff_RecentStargaze', 'buff_Cauldron_Potion_Luck')
        self.assertEqual(dormant.signs(self.sim), {'starlight', 'magic'})
        with mock.patch.object(dormant, 'get_water_depth', lambda *_: 0.4):
            self.assertIn('sea', dormant.signs(self.sim))

    def test_awakening(self):
        self.sim.has_trait, self.sim.remove_trait = lambda _: True, mock.MagicMock()
        self.assertTrue(dormant.awaken(self.sim))
        self.sim.occult_tracker.add_occult_type.assert_called_once_with('FAIRY')
        self.sim.remove_trait.assert_called_once()


if __name__ == '__main__':
    unittest.main()
