"""Dormant bloodlines: what children take from their parents, and what wakes it.

The base game has this for werewolves only. No game imports; the package builder
uses it too.
"""
from gravida.care_data import MOONS
from gravida.ids import fnv64

# The trait of each occult type, and of its dormant bloodline.
AWAKE = {'ALIEN': 102785, 'VAMPIRE': 149527, 'MERMAID': 199043, 'WITCH': 213050,
         'WEREWOLF': 289780, 'FAIRY': 433287}
OURS = ('ALIEN', 'VAMPIRE', 'MERMAID', 'WITCH', 'FAIRY')
DORMANT = {kind: fnv64('Gravida_Dormant_' + kind.title()) for kind in OURS}
DORMANT['WEREWOLF'] = 288908  # the game's own, trait_OccultWerewolf_DormantWolf
GREATER_WOLF = 289080  # a child who gets this one becomes a werewolf by it
HUMAN = 154191  # trait_Occult_NoOccult

# Where each type can awaken, and the one thing to do there. Werewolves awaken
# by the game's own rules.
PLACES = {
    'VAMPIRE': (152175, 'plasma'),   # Forgotten Hollow
    'WITCH': (219134, 'magic'),      # the Magic Realm
    'FAIRY': (421095, 'spring'),     # Innisgreen, whose forest has the Moondew Spring
    'MERMAID': (208308, 'sea'),      # Sulani
    'ALIEN': (108705, None),         # the alien world: being there is enough
}
ANYWHERE = {'ALIEN': 'starlight'}  # what works in every other place


def child_odds(one, two):
    """What two parents have when a dormant bloodline is involved, or None.

    Each parent is a set of the types they are and the one they carry, if any.
    The answer is a list of (weight, trait).
    """
    (awake, carried), (other_awake, other_carried) = one, two
    if awake and other_awake:
        return None
    if other_awake:
        awake, other_carried = other_awake, carried
    if awake:
        if other_carried is None:
            return None
        if awake == {'WEREWOLF'} and other_carried == 'WEREWOLF':
            return [(2, AWAKE['WEREWOLF']), (1, GREATER_WOLF), (1, DORMANT['WEREWOLF'])]
        odds = [(3, AWAKE[kind]) for kind in sorted(awake)]
        table = DORMANT if other_carried in awake else AWAKE
        return odds + [(len(awake), table[other_carried])]
    lines = [kind for kind in (carried, other_carried) if kind is not None]
    if not lines:
        return None
    if len(lines) == 2 and lines[0] == lines[1]:
        return [(1, AWAKE[lines[0]]), (1, DORMANT[lines[0]])]
    if len(lines) == 1:
        return [(1, AWAKE[lines[0]]), (1, DORMANT[lines[0]]), (2, HUMAN)]
    lines.sort()
    return ([(1, AWAKE[kind]) for kind in lines] + [(2, DORMANT[kind]) for kind in lines]
            + [(2, HUMAN)])


def may_awaken(kind, phase, region, signs):
    """The right moon, the right place and the right act, all at night."""
    if kind not in PLACES or phase not in MOONS[kind]:
        return False
    place, act = PLACES[kind]
    if region == place:
        return act is None or act in signs
    return ANYWHERE.get(kind) in signs
