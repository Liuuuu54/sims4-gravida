"""Running while pregnant, with stand-ins for the game."""
import os
import sys
import unittest
from types import SimpleNamespace as Thing
from unittest import mock

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))

GAME = ('routing', 'routing.walkstyle', 'routing.walkstyle.walkstyle_behavior',
        'routing.walkstyle.walkstyle_enums', 'routing.walkstyle.walkstyle_tuning', 'services',
        'buffs', 'buffs.buff', 'sims', 'sims.pregnancy', 'sims.pregnancy.pregnancy_tracker',
        'sims.sim_info_types', 'sims4', 'sims4.log', 'sims4.math', 'sims4.resources', 'zone',
        'gravida.pregnancy')
STAND_INS = {name: mock.MagicMock() for name in GAME}
STAND_INS['routing.walkstyle.walkstyle_enums'].WalkStyleRunAllowedFlags = Thing(
    RUN_ALLOWED_INDOORS=1, RUN_ALLOWED_OUTDOORS=2)
with mock.patch.dict(sys.modules, STAND_INS):
    sys.modules.pop('gravida.hooks', None)
    from gravida import gait
for _name in ('gravida.gait', 'gravida.hooks'):
    sys.modules.pop(_name, None)

from gravida.ledger import Fetus, Ledger  # noqa: E402


class Vector:
    def __init__(self, x, y, z):
        self.place = x, y, z

    def __sub__(self, other):
        return Vector(*(a - b for a, b in zip(self.place, other.place)))

    def magnitude_2d(self):
        return (self.place[0] ** 2 + self.place[2] ** 2) ** 0.5


def buff(number, override=None):
    return Thing(guid64=number, walkstyle_behavior_override=override, _walkstyle_request=None,
                 _release_walkstyle=mock.Mock(), _apply_walkstyle=mock.Mock())


def sim(hurries, *buffs):
    ledger = Ledger([Fetus(1, 0, 1, False, age=0.9)])
    ledger.hurries = hurries
    info = Thing(pregnancy_tracker=Thing(gravida_ledger=ledger, is_pregnant=True), age=5)
    return Thing(is_sim=True, sim_info=info, get_active_buff_types=lambda: buffs), ledger


class RunningTests(unittest.TestCase):
    BUFFS = buff(12563, 'ban'), buff(75271, 'labor'), buff(5)

    def test_only_the_ban_of_the_pregnancy_is_lifted(self):
        game = mock.Mock(return_value=('ban', 'labor'))
        slow, quick = sim(False, *self.BUFFS)[0], sim(True, *self.BUFFS)[0]
        self.assertEqual(gait._overrides(game, None, slow), ('ban', 'labor'))
        with mock.patch.object(gait, 'gestational_age', return_value=0.2):
            labor, ours = gait._overrides(game, None, quick)
        self.assertEqual(labor, 'labor')
        self.assertEqual(ours.additional_run_flags, 3)
        self.assertIsNone(ours.run_walkstyle)

    def test_she_holds_her_belly_when_it_is_big_and_the_clips_are_there(self):
        mother, _ = sim(True)
        mother.routing_component = Thing(_get_walkstyle_key=lambda: (1, 2, 3))
        for age, known, name in ((0.2, True, None), (0.5, True, 'JogGravida2'),
                                 (0.9, True, 'JogGravida3'), (0.9, False, None)):
            with mock.patch.object(gait, 'gestational_age', return_value=age), \
                    mock.patch.object(gait, 'Age', Thing(YOUNGADULT=4)), \
                    mock.patch.object(gait, 'Walkstyle', lambda name, number: name), \
                    mock.patch.object(gait.routing, 'has_walkstyle_info', return_value=known):
                self.assertEqual(gait._known(mother, gait.RUNS), name)

    def test_our_walk_still_goes_together_with_others(self):
        game, ours = mock.Mock(), gait.fnv32('WalkGravida3')
        with mock.patch.object(gait, 'Walkstyle', lambda name, number: number):
            gait._combine(game, None, 7, [7, ours], False)
        game.assert_called_once_with(None, 7, [7, gait.PREGNANT_WALK], False)

    def test_after_the_birth_nothing_is_changed(self):
        mother, _ = sim(True, *self.BUFFS)
        mother.sim_info.pregnancy_tracker.is_pregnant = False
        self.assertIsNone(gait._hurried(mother.sim_info))

    def test_she_loses_the_slow_walk_only_while_she_hurries(self):
        for hurries in (False, True):
            for number in (12563, 75271):
                mother, _ = sim(hurries)
                one = buff(number)
                one._walkstyle_request = Thing(walkstyle=1, _obj=lambda: mother)
                gait._swap(one)
                self.assertEqual(one._release_walkstyle.called, hurries and number == 12563)

    def test_only_running_strains_her_and_only_once(self):
        def way(walk, offset=None):
            mother, ledger = sim(False)
            path = Thing(nodes=[Thing(position=(0, 0, 10 * i), walkstyle=gait.fnv32(walk))
                                for i in range(4)])
            gait._set_out(mock.Mock(), None, mother, path, offset)
            return ledger.ran
        with mock.patch.object(gait, 'Vector3', Vector):
            self.assertEqual([way(walk) for walk in (
                'Run', 'JogGravida3', 'RunWerewolfAbility', 'RunVampire', 'FlyFairy', 'Walk')],
                [30, 30, 30, 15, 0, 0])
            self.assertEqual(way('Run', 3), 0)


if __name__ == '__main__':
    unittest.main()
