"""Run the game's own alien rules, copied from 1.130, through our changes."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

ALIEN, PART, HUMAN, VAMPIRE, MERMAID, POLLINATOR = (
    102785, 102784, 154191, 149527, 199043, 112688)


def rule(outcomes, a, b=(), not_a=(), not_b=()):
    return SimpleNamespace(outcomes=outcomes, parent_a_whitelist=a, parent_b_whitelist=b,
                           parent_a_blacklist=not_a, parent_b_blacklist=not_b)


RULES = [
    rule([(1, ALIEN)], [ALIEN], [ALIEN]),
    rule([(1, PART)], [ALIEN], [HUMAN], [POLLINATOR]),
    rule([(1, ALIEN), (1, PART), (1, HUMAN)], [PART], [PART]),
    rule([(1, PART), (1, HUMAN)], [PART], [HUMAN]),
    rule([(1, ALIEN), (1, PART)], [ALIEN], [PART], [POLLINATOR]),
    rule([(1, VAMPIRE), (1, HUMAN)], [VAMPIRE], [HUMAN]),
    rule([(1, ALIEN), (1, VAMPIRE)], [VAMPIRE], [ALIEN], (), [POLLINATOR]),
    rule([(2, VAMPIRE), (1, PART), (1, HUMAN)], [VAMPIRE], [PART]),
    rule([(1, MERMAID), (1, ALIEN), (1, HUMAN)], [MERMAID], [ALIEN], (), [POLLINATOR]),
    rule([(1, MERMAID), (1, HUMAN)], [MERMAID], [HUMAN]),
    rule([(1, ALIEN)], [POLLINATOR]),
]


class Tracker:
    def __init__(self, *traits):
        self.traits = traits
        self.trait_tracker = self

    @staticmethod
    def _get_inherited_traits_internal(a, b, entry):
        return (all(t in a for t in entry.parent_a_whitelist)
                and not any(t in a for t in entry.parent_a_blacklist)
                and all(t in b for t in entry.parent_b_whitelist)
                and not any(t in b for t in entry.parent_b_blacklist))

    def get_inherited_traits(self, other):
        a, b = list(self.traits), list(other.traits)
        return [tuple(r.outcomes) for r in RULES
                if self._get_inherited_traits_internal(a, b, r)
                or self._get_inherited_traits_internal(b, a, r)]


occults = SimpleNamespace(OccultTracker=SimpleNamespace(OCCULT_DATA={
    1: SimpleNamespace(occult_trait=ALIEN), 2: SimpleNamespace(occult_trait=VAMPIRE),
    3: SimpleNamespace(occult_trait=MERMAID)}))
with mock.patch.dict(sys.modules, {
        'sims': mock.MagicMock(), 'sims.occult': mock.MagicMock(),
        'sims.occult.occult_tracker': occults, 'traits': mock.MagicMock(),
        'traits.trait_tracker': SimpleNamespace(TraitTracker=Tracker)}):
    from gravida import inherit
inherit._trait = lambda guid: guid


class InheritTest(unittest.TestCase):
    def odds(self, a, b):
        one, two = (Tracker(*a).get_inherited_traits(Tracker(*b)),
                    Tracker(*b).get_inherited_traits(Tracker(*a)))
        self.assertEqual(one, two)
        return [dict((trait, weight) for weight, trait in entry) for entry in one]

    def test_an_alien_and_a_human_have_one_or_the_other(self):
        self.assertEqual(self.odds([ALIEN], [HUMAN]), [{ALIEN: 1, HUMAN: 1}])

    def test_an_alien_and_a_mermaid_never_have_a_human(self):
        self.assertEqual(self.odds([ALIEN], [MERMAID]), [{ALIEN: 1, MERMAID: 1}])
        self.assertEqual(self.odds([HUMAN], [MERMAID]), [{HUMAN: 1, MERMAID: 1}])
        self.assertEqual(self.odds([PART], [MERMAID]), [{HUMAN: 1, MERMAID: 1}])

    def test_same_odds_as_a_vampire_and_a_human(self):
        self.assertEqual(self.odds([VAMPIRE], [HUMAN]), [{VAMPIRE: 1, HUMAN: 1}])

    def test_part_aliens_count_as_human_parents(self):
        for partner in ([ALIEN], [HUMAN], [PART], [VAMPIRE]):
            self.assertEqual(self.odds([PART], partner),
                             self.odds([HUMAN], [HUMAN] if partner == [PART] else partner))

    def test_no_pair_has_a_part_alien_child(self):
        kinds = [[ALIEN], [PART], [HUMAN], [VAMPIRE], [PART, HUMAN], [PART, VAMPIRE],
                 [ALIEN, POLLINATOR]]
        for a in kinds:
            for b in kinds:
                self.assertFalse(any(PART in entry for entry in self.odds(a, b)), (a, b))

    def test_others_are_left_alone(self):
        self.assertEqual(self.odds([ALIEN], [ALIEN]), [{ALIEN: 1}])
        self.assertEqual(self.odds([ALIEN], [VAMPIRE]), [{ALIEN: 1, VAMPIRE: 1}])
        self.assertEqual(self.odds([ALIEN, POLLINATOR], [HUMAN]), [{ALIEN: 1}])

    def test_without_the_pack_nothing_changes(self):
        with mock.patch.object(inherit, '_trait', lambda guid: None if guid in (ALIEN, PART) else guid):
            self.assertEqual(self.odds([VAMPIRE], [HUMAN]), [{VAMPIRE: 1, HUMAN: 1}])


if __name__ == '__main__':
    unittest.main()
