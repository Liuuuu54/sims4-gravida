"""What the mother feels between checks: the babies moving, and practice contractions.

No game imports. Rates are per pregnancy, so longer pregnancies stay balanced.
Nothing here ever mentions how far along she is.
"""
import math

from gravida.care_data import MOONS
from gravida.ledger import FIRST_TRIMESTER

LATE = 2 / 3
# How often each baby is felt, and how often contractions come by themselves.
MOVES, LATE_MOVES = 5.0, 10.0
TIGHTENS, LATE_TIGHTENS = 1.0, 4.0
# How often they come while she does one of these.
STRAINED, LATE_STRAINED = 12.0, 30.0
STRAINS = ('exhausted', 'strenuous exercise', 'running', 'dehydrated', 'heat')
RELIEFS = ('sleep', 'rest', 'water')
# How many metres she can run before it strains her. Half of them are forgotten every hour.
FAR, LATE_FAR = 100, 50
MOST, LATE_MOST = 2, 3  # how strong contractions get
PUSHING_ON = -0.10  # harm for a whole pregnancy of the strongest ones
DOING_WELL, DOING_BADLY = 0.04, -0.04
SMALL_HOURS, HAUNTED = 4, 1.5  # a ghost's baby is liveliest before this hour
NIGHT, MOON = 1.5, 1.0  # the moon's share comes on top


def _chance(rate, step):
    return 1 - math.exp(-rate * max(step, 0.0))


def moon_stirs(occults, phase):
    """How much tonight's moon stirs a baby: 1, less for types with more nights, or 0."""
    return max((1 / len(MOONS[occult]) for occult in occults if phase in MOONS.get(occult, ())),
               default=0)


def haunts(fetus, hour):
    """Whether a ghost's baby is up to something at this hour of the day."""
    return fetus.haunted and hour < SMALL_HOURS


def movement_chance(fetus, step, occults=(), is_night=False, phase=None, hour=12):
    """The chance that she feels this baby during a step of the pregnancy."""
    if fetus.lost or fetus.age < FIRST_TRIMESTER:
        return 0.0
    rate = LATE_MOVES if fetus.age >= LATE else MOVES
    # Untouched babies move at the plain rate; care doubles it, harm silences it.
    rate *= min(max(1 + fetus.condition * 8, 0.2), 2.0)
    if is_night:
        rate *= NIGHT * (1 + MOON * moon_stirs(occults, phase))
    if haunts(fetus, hour):
        rate *= HAUNTED
    return _chance(rate, step)


def movement(moving):
    """The mood for the babies that moved at the same time, or None."""
    if not moving:
        return None
    if len(moving) > 1:
        return 'kicks_many'
    condition = moving[0].condition
    if condition <= DOING_BADLY:
        return 'kicks_weak'
    return 'kicks_strong' if condition >= DOING_WELL else 'kicks'


def strain(found):
    return next((kind for kind in STRAINS if kind in found), None)


def ran_too_far(metres, age):
    return metres >= (LATE_FAR if age >= LATE else FAR)


def still_felt(metres, found):
    """What an hour leaves of the metres she ran. Rest ends it."""
    return 0.0 if any(kind in found for kind in RELIEFS) else metres / 2


def contraction(strength, age, found, step, roll):
    """The strength for the next hour, 0 for none. roll is between 0 and 1.

    Rest always ends them, which is how she can tell them from real labor.
    """
    if age < FIRST_TRIMESTER or any(kind in found for kind in RELIEFS):
        return 0
    late, strained = age >= LATE, strain(found) is not None
    if strength:
        return min(strength + 1, LATE_MOST if late else MOST) if strained else strength - 1
    if strained:
        rate = LATE_STRAINED if late else STRAINED
    else:
        rate = LATE_TIGHTENS if late else TIGHTENS
    return (2 if late else 1) if roll < _chance(rate, step) else 0


def contraction_harm(strength, age, step):
    """What pushing on through the strongest contractions does to every baby."""
    return PUSHING_ON * step if age >= LATE and strength >= LATE_MOST else 0.0


def contraction_mood(strength):
    return None if strength <= 0 else 'tight' if strength == 1 else 'tight_strong'
