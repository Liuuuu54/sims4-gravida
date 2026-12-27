import operator
import os
import sys
import unittest
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gravida.relax import Relaxer, TestSetVariant, forbids_pregnancy, relax_all

HUMAN = ['Pregnant_NotPregnant', 'Pregnant_NotShowing', 'Pregnant_FirstTrimester',
         'Pregnant_SecondTrimester', 'Pregnant_ThirdTrimester', 'Pregnant_InLabor']
STATES = {n: NS(__name__=n, value=i, species='human') for i, n in enumerate(HUMAN)}
STATES.update({n: NS(__name__=n, value=i, species='cat')
               for i, n in enumerate(['PregnantCat_NotPregnant', 'PregnantCat_NotShowing',
                                      'PregnantCat_InLabor'])})
OPERATORS = {'LESS_OR_EQUAL': operator.le, 'LESS': operator.lt, 'EQUAL': operator.eq,
             'NOTEQUAL': operator.ne, 'GREATER_OR_EQUAL': operator.ge}


class StateTest:
    def __init__(self, op, state):
        self.operator_enum, self.operator = NS(name=op), OPERATORS[op]
        self.value = STATES[state]

    def passes(self, state):
        # Like the game, fail when the Sim's species lacks this state.
        return (state.species == self.value.species
                and self.operator(state.value, self.value.value))


class BuffTest:
    def __init__(self, *names):
        self.blacklist = frozenset(type(n, (), {}) for n in names)


class Groups(list):
    def run_tests(self, resolver, skip_safe_tests, search_for_tooltip):
        return any(all(t.passes(resolver.state) for t in group) for group in self)


def relaxer():
    return Relaxer(StateTest, BuffTest, STATES['Pregnant_InLabor'],
                   (operator.le, NS(name='LESS_OR_EQUAL')), (operator.ne, NS(name='NOTEQUAL')),
                   STATES['Pregnant_FirstTrimester'])


def shared(name='testSet_PregnantDisallow', guid64=1, invert=None):
    return type(name, (), {'guid64': guid64, 'invert_test': invert, 'test': Groups([
        [StateTest('LESS_OR_EQUAL', 'Pregnant_NotShowing')],
        [StateTest('LESS_OR_EQUAL', 'PregnantCat_NotShowing')]])})


def allowed(tests, state):
    return tests.run_tests(NS(state=STATES[state]), False, False)


class RelaxTests(unittest.TestCase):
    def test_forbids(self):
        for op, state, expected in [
                ('NOTEQUAL', 'Pregnant_InLabor', True), ('LESS', 'Pregnant_ThirdTrimester', True),
                ('EQUAL', 'Pregnant_NotPregnant', True), ('LESS_OR_EQUAL', 'Pregnant_InLabor', False),
                ('NOTEQUAL', 'Pregnant_NotPregnant', False), ('EQUAL', 'Pregnant_InLabor', False),
                ('LESS_OR_EQUAL', 'PregnantCat_NotShowing', False)]:
            with self.subTest(op=op, state=state):
                self.assertEqual(forbids_pregnancy(op, state), expected)

    def test_every_human_stage_is_allowed_and_pets_are_unchanged(self):
        test_set = shared()
        relax_all([test_set], [], relaxer())
        for state in HUMAN:
            self.assertTrue(allowed(test_set.test, state), state)
        self.assertTrue(allowed(test_set.test, 'PregnantCat_NotShowing'))
        self.assertFalse(allowed(test_set.test, 'PregnantCat_InLabor'))

    def test_death_is_blocked_only_in_labor(self):
        test_set = shared()
        death = type('death_Fire', (), {'guid64': 2, 'test_globals': [test_set]})
        swim = type('pool-swim', (), {'guid64': 3, 'test_globals': [test_set]})
        relax_all([test_set], [death, swim], relaxer())
        self.assertIs(swim.test_globals[0], test_set)
        kept = death.test_globals[0]
        self.assertIsInstance(kept, TestSetVariant)
        for state in HUMAN:
            resolver = NS(state=STATES[state], skip_safe_tests=False, search_for_tooltip=False)
            self.assertEqual(kept(resolver=resolver), state != 'Pregnant_InLabor', state)
        self.assertEqual(kept.guid64, 1)

    def test_trying_for_a_baby_lasts_through_the_first_trimester(self):
        test_set = shared('testSet_TryForBaby')
        picker = type('bed_TryForBaby_Picker_Male', (), {'guid64': 2, 'sim_tests': shared().test})
        relax_all([test_set], [picker], relaxer())
        for state in HUMAN:
            early = state in HUMAN[:3]
            self.assertEqual(allowed(test_set.test, state), early, state)
            self.assertEqual(allowed(picker.sim_tests, state), early, state)

    def test_left_alone(self):
        sets = [shared('testSet_Doctor_CareerEvent'),
                shared(guid64=1 << 40), shared(invert=NS())]
        before = [s.test for s in sets]
        self.assertEqual(relax_all(sets, [], relaxer()), [])
        self.assertTrue(all(s.test is old for s, old in zip(sets, before)))

    def test_doctors_can_go_to_work_in_labor(self):
        blocker = StateTest('NOTEQUAL', 'Pregnant_InLabor')
        work, exam = (type(name, (), {'guid64': 1, 'tests': [blocker]})
                      for name in ('si_Career_active_Doctor', 'doctor_Refer_SI_XrayMachine'))
        relax_all([], [work, exam], relaxer())
        self.assertIsNot(work.tests[0], blocker)
        self.assertIs(exam.tests[0], blocker)

    def test_tuned_structures_and_failures_do_not_stop_the_rest(self):
        class Slots(tuple):  # the game's tuned tuples are built from a dict
            def __new__(cls, values):
                return super().__new__(cls, [values['a']])

        class Broken(list):
            def run_tests(self):
                pass

            def __iter__(self):
                raise ValueError
        blocker = StateTest('LESS', 'Pregnant_ThirdTrimester')
        odd = type('odd', (), {'guid64': 1, 'tests': [Slots({'a': blocker})]})
        broken = type('broken', (), {'guid64': 2, 'tests': Broken()})
        soccer = type('soccer', (), {'guid64': 3, 'tests': [blocker]})
        failures = relax_all([], [odd, broken, soccer], relaxer())
        self.assertEqual([name for name, _ in failures], ['broken'])
        self.assertIsNot(soccer.tests[0], blocker)

    def test_inline_tests_and_buffs(self):
        doctor = type('DoctorBuff', (), {})
        buffs = BuffTest('buff_Pregnancy_InLabor', 'buff_Pregnancy_Trimester1')
        mixed = BuffTest('buff_Pregnancy_InLabor')
        mixed.blacklist |= {doctor}
        pet = BuffTest('buff_Pregnancy_InLabor_PetDog')
        cls = type('si_Cowplant', (), {'guid64': 5, 'test_globals': [buffs, mixed, pet]})
        relax_all([], [cls], relaxer())
        self.assertIsNone(cls.test_globals[0].blacklist)
        self.assertEqual(cls.test_globals[1].blacklist, {doctor})
        self.assertIs(cls.test_globals[2], pet)
        self.assertEqual(len(buffs.blacklist), 2)  # the original is untouched


if __name__ == '__main__':
    unittest.main()
