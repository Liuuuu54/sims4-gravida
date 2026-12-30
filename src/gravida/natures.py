"""What carrying each type of baby does to the mother. No game imports.

Every type gets the same four slots: something she needs, a gift when the baby
does well, a price when it does badly, and a night of its own under the moon.
Amounts are per Sim hour, on needs that run from -100 to 100.
"""
from gravida.care_data import MOONS
from gravida.ledger import FIRST_TRIMESTER

WELL, BADLY = 0.04, -0.04  # what care has done so far to the baby
CRAVING_HOURS = 12  # how long one right meal lasts
MOON = 1.5
ADAPTED = 0.5  # the needs of a mother of the same type
MOST_TEMPER = 100
SHORT_TEMPERED = 60  # when she starts to notice
EXERCISE = ('light exercise', 'strenuous exercise')


class Effects:
    """What one hour does to her. The strongest of each kind counts, never the sum."""

    def __init__(self, temper=0.0):
        self.needs, self.moods, self.temper, self.rages = {}, {}, temper, False
        self._changes = {}

    def change(self, need, amount):
        side = (need, amount > 0)
        if abs(amount) > abs(self._changes.get(side, 0)):
            self._changes[side] = amount
            self.needs[need] = sum(a for (n, _), a in self._changes.items() if n == need)


def strength(age):
    """A hint at first, plain in the second trimester, strongest in the third."""
    return 1 / 3 if age < FIRST_TRIMESTER else 2 / 3 if age < 2 * FIRST_TRIMESTER else 1.0


def _vampire(effects, baby, power, mother, found, fed, is_night, is_moon):
    moon = MOON if is_moon else 1
    if 'VAMPIRE' in mother:
        effects.change('thirst', -4 * power * moon * ADAPTED)
    elif 'plasma' not in fed:
        # Ordinary food does not fill her for as long as it used to.
        effects.change('hunger', -5 * power * moon)
        effects.moods['vampire_need'] = 'no plasma'
    if baby.condition <= BADLY:
        effects.change('energy', -3 * power)
        effects.moods['vampire_toll'] = 'vampire_toll'
    elif is_night and (is_moon or baby.condition >= WELL):
        effects.change('energy', 3 * power * moon)
        effects.moods['vampire_gift'] = 'moon' if is_moon else 'vampire_gift'
    if 'sunlight' in found:
        effects.change('energy', -3 * power)


def _werewolf(effects, baby, power, mother, found, fed, is_night, is_moon):
    moon = MOON if is_moon else 1
    if 'meat' not in fed:
        effects.change('hunger', -4 * power * moon * (ADAPTED if 'WEREWOLF' in mother else 1))
        effects.moods['werewolf_need'] = 'no meat'
    rise = 5 * power * moon * (1.5 if baby.condition <= BADLY else 1)
    if 'sleep' in found:
        rise = 0
    if 'WEREWOLF' in mother:
        if rise:
            effects.change('fury', rise)  # she has a real one already
    else:
        effects.rise = max(effects.rise, rise)
    if baby.condition >= WELL and 'sleep' not in found:
        effects.moods['werewolf_gift'] = 'werewolf_gift'


NATURES = {'VAMPIRE': _vampire, 'WEREWOLF': _werewolf}


def _keep_temper(effects, found):
    if any(kind in found for kind in EXERCISE):
        effects.temper = max(effects.temper - 40, 0.0)
    else:
        effects.temper += effects.rise
    if effects.temper >= MOST_TEMPER:
        effects.temper, effects.rages = 0.0, True
        effects.change('fun', -20)
        effects.moods.pop('werewolf_need', None)
    elif effects.temper >= SHORT_TEMPERED:
        effects.moods['werewolf_need'] = 'temper'


def live_hour(babies, found, fed, mother=(), is_night=False, phase=None, temper=0.0):
    """babies pairs each living one with its types, fed is what she ate lately."""
    effects = Effects(temper)
    effects.rise = 0.0
    for baby, occults in babies:
        for occult in occults:
            if occult in NATURES:
                NATURES[occult](effects, baby, strength(baby.age), mother, found, fed, is_night,
                                is_night and phase in MOONS[occult])
    if effects.rise:
        _keep_temper(effects, found)
    elif not any('WEREWOLF' in occults for _, occults in babies):
        effects.temper = 0.0
    return effects
