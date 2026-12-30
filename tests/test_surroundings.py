import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

services = mock.MagicMock()
with mock.patch.dict(sys.modules, {'services': services, 'sims4': mock.MagicMock(),
                                   'sims4.resources': mock.MagicMock(), 'sims': mock.MagicMock(),
                                   'sims.sim_info_types': mock.MagicMock()}):
    from gravida import surroundings
surroundings.services = services  # another test may have loaded it first


class Stat:
    min_value, max_value = 0, 100

    def __init__(self, value):
        self.value = value

    def get_value(self):
        return self.value

    def add_value(self, amount):
        self.value += amount

    def set_value(self, value):
        self.value = value


def stone(name, charge=None):
    kind = type('object_Collectible_' + name, (), {'get_stat_instance': lambda self, _: self.stat})
    made = kind()
    made.state_component = SimpleNamespace(state_value_active=lambda _: 'nitelite' in name)
    made.stat = None if charge is None else Stat(charge)
    return made


def person(mood, intensity, x=0, buffs=(), carries=(), is_human=True):
    kind = type('Mood_' + mood, (), {})
    active = [type(name, (), {'mood_type': kind}) for name in buffs]
    info = SimpleNamespace(get_mood=lambda: kind, get_mood_intensity=lambda: intensity,
                           Buffs=SimpleNamespace(get_active_buff_types=lambda: active),
                           is_human=is_human)
    position = mock.MagicMock(x=x)
    position.__sub__ = lambda a, b: SimpleNamespace(magnitude=lambda: abs(a.x - b.x))
    sim = SimpleNamespace(sim_info=info, position=position, inventory_component=list(carries))
    info.get_sim_instance = lambda: sim
    return info


class CrystalTests(unittest.TestCase):
    def has_pack(self, there):
        services.get_instance_manager.return_value.get.return_value = 'charge' if there else None

    def test_only_charged_stones_help_with_the_pack(self):
        self.has_pack(True)
        stones = [stone('Crystal_ruby'), stone('Crystal_jet', 0), stone('Crystal_rose', 90)]
        found = surroundings.crystals(person('Fine', 0, carries=stones))
        self.assertEqual([obj for obj, _ in found], [stones[2]])

    def test_any_crystal_or_metal_helps_without_it(self):
        self.has_pack(False)
        stones = [stone('Crystal_ruby'), stone('Metal_furium'), stone('Frog_RedSolid')]
        mother = person('Fine', 0, carries=stones)
        self.assertEqual([obj for obj, _ in surroundings.crystals(mother)], stones[:2])
        surroundings.drain(mother, 20)

    def test_nitelite_goes_first_and_lasts_longer(self):
        self.has_pack(True)
        best, other = stone('Crystal_nitelite', 50), stone('Crystal_ruby', 200)
        mother = person('Fine', 0, carries=[other, best])
        surroundings.drain(mother, 20)
        self.assertEqual((best.stat.value, other.stat.value), (40, 200))
        best.stat.value = 0
        surroundings.drain(mother, 20)
        self.assertEqual(other.stat.value, 180)


class FeelingTests(unittest.TestCase):
    def feel(self, mother, *others):
        services.sim_info_manager.return_value.instanced_sims_gen.return_value = [
            info.get_sim_instance() for info in (mother,) + others]
        return surroundings.feelings(mother)

    def test_strong_moods_near_her_count(self):
        calm = person('Fine', 0)
        self.assertEqual(self.feel(calm, person('Happy', 2, 3), person('Sad', 1, 5)),
                         {'joy', 'gloom'})
        self.assertEqual(self.feel(calm, person('Happy', 0, 3), person('Sad', 2, 50),
                                   person('Angry', 2, 1, is_human=False)), set())

    def test_moods_of_the_pregnancy_do_not_feed_themselves(self):
        self.assertEqual(self.feel(person('Tense', 1, buffs=['Gravida_Mood_fairy_toll'])), set())
        self.assertEqual(self.feel(person('Tense', 1, buffs=['Gravida_Mood_tight', 'buff_Work'])),
                         {'gloom'})


class Thing:
    is_sim = False

    def __init__(self, x=1, broken=None, dirt=None, in_use=False, locked=0):
        self.position = person('Fine', 0, x).get_sim_instance().position
        self.in_use, self.statistic_component = in_use, True
        self.stats = {surroundings.UNBREAKABLE: Stat(locked)}
        if broken is not None:
            self.stats[surroundings.BROKENNESS] = Stat(0 if broken else 80)
        if dirt is not None:
            self.stats[surroundings.DIRTINESS] = Stat(dirt)
        self.state_component = SimpleNamespace(
            has_state=lambda _: broken is not None, state_value_active=lambda _: broken)

    def get_stat_instance(self, guid):
        return self.stats.get(guid)

    def is_on_active_lot(self):
        return True

    def is_hidden(self):
        return False

    def value(self, guid):
        return self.stats[guid].value


class ThingTests(unittest.TestCase):
    def at_home(self, *things, home=1):
        services.get_instance_manager.return_value.get.side_effect = lambda guid: guid
        self.addCleanup(setattr, services.get_instance_manager.return_value.get, 'side_effect', None)
        services.current_zone.return_value.id = 1
        services.object_manager.return_value.get_all.return_value = things
        mother = person('Fine', 0)
        mother.household = SimpleNamespace(home_zone_id=home)
        return mother

    def test_repairs_come_before_cleaning(self):
        broken, dirty, far = Thing(broken=True), Thing(broken=False, dirt=-50), Thing(50, True)
        mother = self.at_home(broken, dirty, far)
        self.assertTrue(surroundings.mend(mother))
        self.assertEqual(broken.value(surroundings.BROKENNESS), 100)
        self.assertEqual(dirty.value(surroundings.DIRTINESS), -50)
        broken.state_component.state_value_active = lambda _: False
        self.assertTrue(surroundings.mend(mother))
        self.assertEqual(dirty.value(surroundings.DIRTINESS), 100)
        self.assertFalse(surroundings.mend(mother))
        self.assertEqual(far.value(surroundings.BROKENNESS), 0)

    def test_one_working_lamp_flickers(self):
        lamp, dead, candle = (mock.Mock(**{'is_power_off.return_value': off})
                              for off in (False, True, False))
        things = [Thing(), Thing(), Thing(), Thing(), Thing(50)]
        for thing, light in zip(things, (lamp, dead, candle, None, mock.Mock())):
            thing.lighting_component, thing.has_tag = light, lambda _, by=light: by is candle
        mother = self.at_home(*things)
        for now, then in ((0.7, 0), (0, 1)):
            lamp.get_light_dimmer_value.return_value = now
            self.assertTrue(surroundings.flicker(mother))
            lamp.set_light_dimmer_value.assert_called_with(then)
        self.assertFalse(surroundings.flicker(self.at_home(*things[1:])))
        candle.set_light_dimmer_value.assert_not_called()

    def test_only_frights_that_would_pass_are_calmed(self):
        def buff(mood, timer):
            return SimpleNamespace(commodity=timer, mood_type=type('Mood_' + mood, (), {}))
        fright, dark, sad = buff('Scared', 1), buff('Scared', None), buff('Sad', 1)
        mother = mock.Mock()
        mother.Buffs.get_active_buff_types.return_value = [fright, dark, sad]
        self.assertTrue(surroundings.calm(mother))
        mother.remove_buff_by_type.assert_called_once_with(fright)

    def test_who_is_a_ghost(self):
        def sim(is_ghost, *traits):
            return SimpleNamespace(is_ghost=is_ghost, trait_tracker=[
                SimpleNamespace(guid64=guid) for guid in traits])
        self.assertTrue(surroundings.is_ghost(sim(True)))
        self.assertTrue(surroundings.is_ghost(sim(False, 5, surroundings.OTHER_GHOSTS[0])))
        self.assertFalse(surroundings.is_ghost(sim(False, 5)))

    def test_only_free_breakable_things_break(self):
        used, locked = Thing(broken=False, in_use=True), Thing(broken=False, locked=1)
        plain, whole = Thing(dirt=50), Thing(broken=False)
        self.assertFalse(surroundings.break_something(self.at_home(used, locked, plain)))
        self.assertTrue(surroundings.break_something(self.at_home(used, locked, plain, whole)))
        self.assertEqual(whole.value(surroundings.BROKENNESS), 0)
        self.assertEqual(used.value(surroundings.BROKENNESS), 80)

    def test_nothing_happens_away_from_home(self):
        whole = Thing(broken=False)
        self.assertFalse(surroundings.break_something(self.at_home(whole, home=2)))


if __name__ == '__main__':
    unittest.main()
