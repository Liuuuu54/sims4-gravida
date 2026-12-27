import os
import sys
import time
import unittest
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'probe'))

from gravida_probe.classify import BLOCKS, LABOR_ONLY, PET, classify_blacklist, classify_state
from gravida_probe.walker import Walker


class StateTest:
    __slots__ = ('who', 'operator_enum', 'value')

    def __init__(self, operator, state):
        self.who = NS(name='Actor')
        self.operator_enum = NS(name=operator)
        self.value = NS(__name__=state)


class TraitTest:
    def __init__(self, *names):
        self.subject = NS(name='Actor')
        self.blacklist_traits = [type(n, (), {}) for n in names]


class BuffTest:
    def __init__(self, *names):
        self.subject = NS(name='Actor')
        self.blacklist = [type(n, (), {}) for n in names] or None
        self.blacklist_tags = None


class TestSet:
    invert_test = None


TestSet.__test__ = False


def scan(**attributes):
    walker = Walker(StateTest, TraitTest, BuffTest, TestSet)
    return walker.scan_class(type('interaction', (), attributes))


class ClassifyTests(unittest.TestCase):
    def test_states(self):
        cases = [
            ('LESS_OR_EQUAL', 'Pregnant_NotPregnant', BLOCKS),
            ('LESS_OR_EQUAL', 'Pregnant_NotShowing', BLOCKS),
            ('EQUAL', 'Pregnant_NotPregnant', BLOCKS),
            ('NOTEQUAL', 'Pregnant_InLabor', LABOR_ONLY),
            ('LESS', 'Pregnant_InLabor', LABOR_ONLY),
            ('LESS_OR_EQUAL', 'Pregnant_InLabor', None),
            ('LESS_OR_EQUAL', 'PregnantCat_NotShowing', PET),
            ('LESS_OR_EQUAL', 'horseBreeding_Pregnancy_Horse_InLabor', PET),
            ('NOTEQUAL', 'Pregnant_NotPregnant', None),
            ('GREATER_OR_EQUAL', 'Pregnant_Trimester2', None),
            ('LESS', 'Dirtiness_Dirty', None),
        ]
        for operator, state, expected in cases:
            with self.subTest(operator=operator, state=state):
                self.assertEqual(classify_state(operator, state), expected)

    def test_blacklists(self):
        self.assertEqual(classify_blacklist(['trait_isPregnant']), BLOCKS)
        self.assertEqual(classify_blacklist(['buff_Pregnancy_InLabor']), LABOR_ONLY)
        self.assertEqual(classify_blacklist(
            ['buff_Pregnancy_InLabor', 'buff_Pregnancy_Trimester1']), BLOCKS)
        self.assertIsNone(classify_blacklist(['trait_Vampire']))


class WalkerTests(unittest.TestCase):
    def test_nested_and_shared_test_sets(self):
        shared = type('testSet_X', (TestSet,), {
            'test': [[StateTest('LESS_OR_EQUAL', 'Pregnant_NotPregnant')]]})
        found = scan(test_globals=[shared], tests=(((BuffTest('buff_Pregnancy_InLabor'),),),))
        self.assertEqual({f.category for f in found}, {BLOCKS, LABOR_ONLY})
        self.assertTrue(any('testSet_X' in f.path for f in found))

    def test_ignores_unrelated_attributes_and_classes(self):
        other = type('other_tuning', (), {'test': TraitTest('trait_isPregnant')})
        self.assertEqual(scan(outcome=TraitTest('trait_isPregnant'), test_ref=other), [])

    def test_inverted_set_is_flagged(self):
        shared = type('testSet_Y', (TestSet,), {
            'invert_test': NS(tooltip=None),
            'test': [[StateTest('GREATER_OR_EQUAL', 'Pregnant_Trimester2')]]})
        found = scan(test_globals=[shared])
        self.assertEqual([(f.category, f.inverted) for f in found], [('inverted', True)])

    def test_cycles_terminate(self):
        loop = []
        loop.append(loop)
        self.assertEqual(scan(tests=loop), [])


    def test_heavily_shared_structure_is_fast(self):
        # Billions of paths: hangs unless shared objects are visited only once.
        node = TraitTest('trait_isPregnant')
        for _ in range(14):
            node = [NS(a=node, b=node, c=node, d=node)] * 8
        started = time.time()
        scan(tests=node)
        self.assertLess(time.time() - started, 2)

    def test_shared_blocker_is_still_found(self):
        blocker = TraitTest('trait_isPregnant')
        self.assertEqual(len(scan(tests=[[blocker], [blocker]])), 1)


if __name__ == '__main__':
    unittest.main()
