"""A baby pushes back when someone else feels her belly."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

GAME = ('alarms', 'clock', 'services', 'sims4', 'sims4.log', 'sims4.resources', 'zone', 'interactions', 'interactions.base',
        'interactions.base.super_interaction', 'interactions.social', 'interactions.social.social_mixer_interaction')
BESIDES = ('gravida.drains', 'gravida.gait', 'gravida.moods', 'gravida.overlays', 'gravida.pregnancy', 'gravida.shape', 'gravida.hooks')
with mock.patch.dict(sys.modules, {name: mock.MagicMock() for name in GAME + BESIDES}):
    from gravida import touch
sys.modules.pop('gravida.touch', None)


class FeltTests(unittest.TestCase):
    def felt(self, guid, *expecting):
        """The Sims whose babies are about to push back."""
        sims = {name: mock.Mock(sim_info=mock.Mock(sim_id=name)) for name in ('actor', 'target')}
        touch._waiting.clear()
        with mock.patch.object(touch, 'get_ledger', lambda info: info.sim_id in expecting or None):
            touch._felt_by_other(mock.Mock(guid64=guid, sim=sims['actor'], target=sims['target']))
        return list(touch._waiting)

    def test_the_one_who_is_expecting_answers(self):
        for guid in touch.FELT_BY_OTHERS:
            self.assertEqual(self.felt(guid, 'actor'), ['actor'])
            self.assertEqual(self.felt(guid, 'target'), ['target'])
        self.assertEqual(self.felt(36730), [])

    def test_other_socials_are_left_alone(self):
        self.assertEqual(self.felt(1, 'actor', 'target'), [])

    def test_a_nudge_during_labor_leaves_her_needs_alone(self):
        for laboring, times in ((True, 0), (False, 1)):
            with mock.patch.object(touch, 'in_labor', return_value=laboring), \
                    mock.patch.object(touch, 'position'), mock.patch.object(touch, 'drains') as drains:
                touch.touch(mock.Mock(), 'nudge')
            self.assertEqual((drains.update.call_count, drains.show.call_count), (times, times))


if __name__ == '__main__':
    unittest.main()
