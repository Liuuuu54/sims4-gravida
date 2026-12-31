"""Run the game's own alien rules, copied from 1.130, through our changes."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

class Trait(int):
    guid64 = property(int)


ALIEN, PART, HUMAN, VAMPIRE, MERMAID, POLLINATOR, WOLF, DORMANT_WOLF, GREATER_WOLF, LINE = map(
    Trait, (102785, 102784, 154191, 149527, 199043, 112688, 289780, 288908, 289080, 218025))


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
    rule([(1, WOLF), (1, DORMANT_WOLF)], [WOLF], [HUMAN]),
    rule([(1, WOLF), (1, DORMANT_WOLF)], [DORMANT_WOLF], [HUMAN]),
    rule([(2, WOLF), (1, GREATER_WOLF), (1, DORMANT_WOLF)], [WOLF], [WOLF]),
    rule([(2, WOLF), (1, GREATER_WOLF), (1, DORMANT_WOLF)], [DORMANT_WOLF], [WOLF]),
    rule([(2, WOLF), (1, GREATER_WOLF)], [DORMANT_WOLF], [DORMANT_WOLF]),
    rule([(1, WOLF), (1, VAMPIRE)], [DORMANT_WOLF], [DORMANT_WOLF]),  # the game's mistake
    rule([(1, VAMPIRE), (1, WOLF)], [VAMPIRE], [WOLF]),
    rule([(1, LINE), (1, None)], [LINE]),  # not about types, so it stays
]


class Tracker:
    def __init__(self, *traits):
        self.traits = traits
        self.trait_tracker = self

    def __iter__(self):
        return iter(self.traits)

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
    3: SimpleNamespace(occult_trait=MERMAID), 4: SimpleNamespace(occult_trait=WOLF)}))
with mock.patch.dict(sys.modules, {
        'sims': mock.MagicMock(), 'sims.occult': mock.MagicMock(),
        'sims.occult.occult_tracker': occults, 'traits': mock.MagicMock(),
        'traits.trait_tracker': SimpleNamespace(TraitTracker=Tracker)}):
    from gravida import inherit
    from gravida.bloodlines import AWAKE, DORMANT, may_awaken
inherit._trait = lambda guid: Trait(guid)
SLEEPING = {kind: Trait(guid) for kind, guid in DORMANT.items()}
D_ALIEN, D_VAMPIRE, D_MERMAID = (SLEEPING[k] for k in ('ALIEN', 'VAMPIRE', 'MERMAID'))


class InheritTest(unittest.TestCase):
    def odds(self, a, b):
        one, two = (Tracker(*a).get_inherited_traits(Tracker(*b)),
                    Tracker(*b).get_inherited_traits(Tracker(*a)))
        self.assertEqual(one, two)
        return [dict((trait, weight) for weight, trait in entry) for entry in one]

    def test_an_alien_and_a_human_have_one_or_the_other(self):
        self.assertEqual(self.odds([ALIEN], [HUMAN]), [{ALIEN: 1, D_ALIEN: 1}])

    def test_an_alien_and_a_mermaid_never_have_a_human(self):
        self.assertEqual(self.odds([ALIEN], [MERMAID]), [{ALIEN: 1, MERMAID: 1}])
        self.assertEqual(self.odds([HUMAN], [MERMAID]), [{D_MERMAID: 1, MERMAID: 1}])
        self.assertEqual(self.odds([PART], [MERMAID]), [{D_MERMAID: 1, MERMAID: 1}])

    def share(self, a, b):
        """The chance of each child, when the types make one entry."""
        entry, = self.odds(a, b)
        return {trait: weight / sum(entry.values()) for trait, weight in entry.items()}

    def test_a_child_who_is_not_one_carries_it(self):
        self.assertEqual(self.odds([VAMPIRE], [HUMAN]), [{VAMPIRE: 1, D_VAMPIRE: 1}])
        self.assertEqual(self.odds([WOLF], [HUMAN]), [{WOLF: 1, DORMANT_WOLF: 1}])

    def test_every_bloodline_fades_the_same_way(self):
        for kind, asleep in SLEEPING.items():
            awake, carrier = Trait(AWAKE[kind]), [asleep, HUMAN]
            self.assertEqual(self.share(carrier, [HUMAN]),
                             {awake: 0.25, asleep: 0.25, HUMAN: 0.5})
            self.assertEqual(self.share(carrier, carrier), {awake: 0.5, asleep: 0.5})

    def test_a_dormant_bloodline_and_an_occult(self):
        self.assertEqual(self.share([D_VAMPIRE, HUMAN], [VAMPIRE]),
                         {VAMPIRE: 0.75, D_VAMPIRE: 0.25})
        self.assertEqual(self.share([D_VAMPIRE, HUMAN], [MERMAID]), {VAMPIRE: 0.25, MERMAID: 0.75})
        self.assertEqual(self.share([DORMANT_WOLF, HUMAN], [VAMPIRE]), {WOLF: 0.25, VAMPIRE: 0.75})
        self.assertEqual(self.share([DORMANT_WOLF, HUMAN], [WOLF]),
                         {WOLF: 0.5, GREATER_WOLF: 0.25, DORMANT_WOLF: 0.25})

    def test_two_different_dormant_bloodlines(self):
        self.assertEqual(self.share([D_VAMPIRE, HUMAN], [DORMANT_WOLF, HUMAN]), {
            VAMPIRE: 1 / 8, WOLF: 1 / 8, D_VAMPIRE: 1 / 4, DORMANT_WOLF: 1 / 4, HUMAN: 1 / 4})

    def test_what_is_awake_hides_what_sleeps(self):
        self.assertEqual(self.odds([VAMPIRE, DORMANT_WOLF], [HUMAN])[0].keys(),
                         {VAMPIRE, D_VAMPIRE})

    def test_other_inheritance_stays(self):
        self.assertIn({LINE: 1, None: 1}, self.odds([D_VAMPIRE, HUMAN, LINE], [HUMAN]))
        self.assertEqual(self.odds([WOLF], [WOLF]), [{WOLF: 2, GREATER_WOLF: 1, DORMANT_WOLF: 1}])

    def test_without_our_tuning_the_share_is_human(self):
        ours = set(DORMANT.values()) - {DORMANT_WOLF}
        with mock.patch.object(inherit, '_trait',
                               lambda guid: None if guid in ours else Trait(guid)):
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
        with mock.patch.object(inherit, '_trait', lambda guid: (
                None if guid in (ALIEN, PART) else Trait(guid))):
            self.assertEqual(self.odds([VAMPIRE], [HUMAN]), [{VAMPIRE: 1, D_VAMPIRE: 1}])


class AwakenTest(unittest.TestCase):
    CASES = {'VAMPIRE': ('new moon', 152175, 'plasma'), 'WITCH': ('waxing crescent', 219134, 'magic'),
             'FAIRY': ('third quarter', 421095, 'spring'),
             'MERMAID': ('waxing gibbous', 208308, 'sea')}

    def test_moon_place_and_act_are_all_needed(self):
        for kind, (phase, region, act) in self.CASES.items():
            self.assertTrue(may_awaken(kind, phase, region, {act}), kind)
            self.assertFalse(may_awaken(kind, 'full moon', region, {act}))
            self.assertFalse(may_awaken(kind, phase, 1, {act}))
            self.assertFalse(may_awaken(kind, phase, None, {act}))
            self.assertFalse(may_awaken(kind, phase, region, set()))

    def test_an_alien_goes_home_or_looks_up(self):
        self.assertTrue(may_awaken('ALIEN', 'waning crescent', 108705, set()))
        self.assertTrue(may_awaken('ALIEN', 'waning crescent', 1, {'starlight'}))
        self.assertFalse(may_awaken('ALIEN', 'waning crescent', 1, {'sea'}))
        self.assertFalse(may_awaken('ALIEN', 'new moon', 108705, {'starlight'}))

    def test_werewolves_are_left_to_the_game(self):
        self.assertFalse(may_awaken('WEREWOLF', 'full moon', 1, {'sea'}))


if __name__ == '__main__':
    unittest.main()
