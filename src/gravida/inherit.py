"""Alien children take after one parent, like those of every other occult.

The base game always makes the child of an alien and a human a "part alien".
Here it is an alien or a human, with even odds. The game also lets an alien and
a mermaid have a human, which neither of them is; here they do not. Part aliens who already exist
stay as they are and count as human parents. Children of abductions are still
always aliens, by a rule of their own.
"""
from functools import wraps

from sims.occult.occult_tracker import OccultTracker
from traits.trait_tracker import TraitTracker

ALIEN = 102785         # trait_OccultAlien
PART_ALIEN = 102784    # trait_OccultAlienPart
HUMAN = 154191         # trait_Occult_NoOccult


def as_parent(traits, part, human, occults):
    """The traits a parent passes on: a part alien counts as human."""
    if part not in traits:
        return traits
    rest = [trait for trait in traits if trait != part]
    if human not in rest and not any(trait in occults for trait in rest):
        rest.append(human)
    return rest


def take_after_one(entries, part, alien, human):
    """Turn a certain part alien into an even choice between both parents."""
    return [((1, alien), (1, human)) if entry and all(trait == part for _, trait in entry)
            else entry for entry in entries]


def without_human(entries, alien, human, occults):
    """An alien and another occult have a child of either type, never a human."""
    kept = []
    for entry in entries:
        traits = {trait for _, trait in entry}
        if alien in traits and any(trait in occults for trait in traits if trait != alien):
            entry = tuple(outcome for outcome in entry if outcome[1] != human)
        kept.append(entry)
    return kept


def _occults():
    return {data.occult_trait for data in OccultTracker.OCCULT_DATA.values()}


def _trait(guid):
    import services
    from sims4.resources import Types
    return services.get_instance_manager(Types.TRAIT).get(guid)


def _install():
    matches = TraitTracker._get_inherited_traits_internal
    inherited = TraitTracker.get_inherited_traits

    @wraps(matches)
    def new_matches(traits_a, traits_b, entry):
        part, human = _trait(PART_ALIEN), _trait(HUMAN)
        if part is not None and human is not None:
            occults = _occults()
            traits_a = as_parent(traits_a, part, human, occults)
            traits_b = as_parent(traits_b, part, human, occults)
        return matches(traits_a, traits_b, entry)

    @wraps(inherited)
    def new_inherited(self, other_sim):
        entries = inherited(self, other_sim)
        part, alien, human = _trait(PART_ALIEN), _trait(ALIEN), _trait(HUMAN)
        if None in (part, alien, human):
            return entries
        return without_human(take_after_one(entries, part, alien, human), alien, human, _occults())

    TraitTracker._get_inherited_traits_internal = staticmethod(new_matches)
    TraitTracker.get_inherited_traits = new_inherited


_install()
