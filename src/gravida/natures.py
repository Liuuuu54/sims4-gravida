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
ADAPTED = 0.5  # the needs of a mother of the same type, awake or dormant
DORMANT_MOTHER = 'dormant '  # goes before the type she only carries
MOST_TEMPER = 100
SHORT_TEMPERED = 60  # when she starts to notice
MOST_GLOOM, HEAVY_HEARTED = 100, 60  # what a fairy baby can soak up, and when she notices
MOST_MAGIC, TINGLING = 100, 60  # what a spellcaster baby can hold, and when she notices
HELP_COST = 20
EXERCISE = ('light exercise', 'strenuous exercise')


class Effects:
    """What one hour does to her. The strongest of each kind counts, never the sum."""

    def __init__(self, temper=0.0, gloom=0.0, magic=0.0):
        self.needs, self.moods, self.temper, self.rages = {}, {}, temper, False
        self.gloom, self.overflows = gloom, False
        self.drain = 0.0  # of the charge in her crystals
        self.voice = 0.0  # what a mermaid baby's song does to the people around, or its shriek
        self.magic, self.bursts, self.help_chance = magic, False, 0.0
        self.calms, self.flickers = False, False  # what a ghost's baby does
        self._changes = {}

    def change(self, need, amount):
        side = (need, amount > 0)
        if abs(amount) > abs(self._changes.get(side, 0)):
            self._changes[side] = amount
            self.needs[need] = sum(a for (n, _), a in self._changes.items() if n == need)


def strength(age):
    """A hint at first, plain in the second trimester, strongest in the third."""
    return 1 / 3 if age < FIRST_TRIMESTER else 2 / 3 if age < 2 * FIRST_TRIMESTER else 1.0


def _ease(mother, occult):
    return ADAPTED if occult in mother or DORMANT_MOTHER + occult in mother else 1


def _vampire(effects, baby, power, mother, found, fed, is_night, is_moon):
    moon = MOON if is_moon else 1
    if 'VAMPIRE' in mother:
        effects.change('thirst', -4 * power * moon * ADAPTED)
    elif 'plasma' not in fed:
        # Ordinary food does not fill her for as long as it used to.
        effects.change('hunger', -5 * power * moon * _ease(mother, 'VAMPIRE'))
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
        effects.change('hunger', -4 * power * moon * _ease(mother, 'WEREWOLF'))
        effects.moods['werewolf_need'] = 'no meat'
    rise = 5 * power * moon * (1.5 if baby.condition <= BADLY else 1)
    if 'sleep' in found:
        rise = 0
    if 'WEREWOLF' in mother:
        if rise:
            effects.change('fury', rise)  # she has a real one already
    else:
        effects.rise = max(effects.rise, rise * _ease(mother, 'WEREWOLF'))
    if baby.condition >= WELL and 'sleep' not in found:
        effects.moods['werewolf_gift'] = 'werewolf_gift'


def _alien(effects, baby, power, mother, found, fed, is_night, is_moon):
    badly = baby.condition <= BADLY
    if 'crystals' in found:
        # Under its own moon the baby hardly touches them.
        effects.drain = max(effects.drain,
                            20 * power * (2 if badly else 1) * (0.5 if is_moon else 1))
    else:
        effects.change('social', -4 * power * _ease(mother, 'ALIEN'))
        effects.moods['alien_need'] = 'no crystals'
    if badly:
        effects.change('energy', -3 * power)
        effects.moods['alien_toll'] = 'alien_toll'
    elif is_moon or ('crystals' in found and baby.condition >= WELL):
        effects.change('energy', 2 * power * (MOON if is_moon else 1))
        effects.moods['alien_gift'] = 'moon' if is_moon else 'alien_gift'


def _fairy(effects, baby, power, mother, found, fed, is_night, is_moon):
    if 'emotions' not in fed:
        if 'FAIRY' in mother:
            effects.change('appetite', -8 * power)  # she lives on emotions herself
        else:
            effects.change('fun', -4 * power * _ease(mother, 'FAIRY'))
        effects.moods['fairy_need'] = 'no emotions'
    badly = baby.condition <= BADLY
    if 'gloom' in found:
        effects.rise_gloom = max(effects.rise_gloom, 10 * power * (1.5 if badly else 1))
    # The waxing half moon brings luck and the waning one takes it.
    luck = 3 * power * (-1 if badly else 1 if baby.condition >= WELL else 0)
    moon = {'first quarter': 1.5, 'third quarter': -1.5}.get(is_moon, 0) * power
    luck += moon
    if luck:
        effects.change('luck', luck)
        effects.moods['fairy_gift' if luck > 0 else 'fairy_toll'] = (
            'moon' if moon * luck > 0 else 'fairy_gift' if luck > 0 else 'fairy_toll')


def _mermaid(effects, baby, power, mother, found, fed, is_night, is_moon):
    # The tide coming in lets her stay dry, the tide going out carries the song.
    if 'splash' not in fed and is_moon != 'waxing gibbous':
        effects.change('hygiene', -5 * power * _ease(mother, 'MERMAID'))
        effects.moods['mermaid_need'] = 'no splash'
    sings = is_moon == 'waning gibbous'
    if baby.condition <= BADLY:
        effects.change('energy', -3 * power)
        effects.moods['mermaid_toll'] = 'mermaid_toll'
        voice = -6 * power
    elif 'sleep' not in found and (sings or baby.condition >= WELL):
        effects.moods['mermaid_gift'] = 'moon' if sings else 'mermaid_gift'
        voice = 6 * power * (MOON if sings else 1)
    else:
        return
    if 'sleep' not in found and abs(voice) > abs(effects.voice):
        effects.voice = voice


def _witch(effects, baby, power, mother, found, fed, is_night, is_moon):
    badly = baby.condition <= BADLY
    rise = 6 * power * (MOON if is_moon else 1) * (1.5 if badly else 1)
    if 'WITCH' in mother:
        effects.change('charge', 2.5 * rise)  # her own fades by itself
    else:
        effects.rise_magic = max(effects.rise_magic, rise * _ease(mother, 'WITCH'))
    if not badly and (is_moon or baby.condition >= WELL):
        effects.help_chance = max(effects.help_chance, 0.6 if is_moon else 0.35)


def _ghost(effects, baby, power, is_night):
    """The touch a ghostly parent leaves, on top of whatever type the baby is.

    It has no need or moon of its own, and only shows after dark.
    """
    if not is_night:
        return
    if baby.condition <= BADLY:
        effects.change('energy', -3 * power)
        effects.flickers = True
        effects.moods['ghost_toll'] = 'ghost_toll'
    elif baby.condition >= WELL:
        effects.change('fun', 3 * power)
        effects.calms = True
        effects.moods['ghost_gift'] = 'ghost_gift'


NATURES = {'VAMPIRE': _vampire, 'WEREWOLF': _werewolf, 'ALIEN': _alien, 'FAIRY': _fairy,
           'MERMAID': _mermaid, 'WITCH': _witch}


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


def _keep_gloom(effects, found):
    if 'joy' in found:
        effects.gloom = max(effects.gloom - 20, 0.0)
    effects.gloom += effects.rise_gloom
    if effects.gloom >= MOST_GLOOM:
        effects.gloom, effects.overflows = 0.0, True
        effects.change('luck', -25)
    elif effects.gloom >= HEAVY_HEARTED:
        effects.moods['fairy_gloom'] = 'gloom'


def _keep_magic(effects, found):
    if 'magic' in found:
        effects.magic = max(effects.magic - 50, 0.0)
    elif 'creating' in found:
        effects.magic = max(effects.magic - 25, 0.0)
    else:
        effects.magic += effects.rise_magic
    if effects.magic >= MOST_MAGIC:
        effects.magic, effects.bursts = 0.0, True
        effects.change('energy', -10)
    elif effects.magic >= TINGLING:
        effects.moods['witch_need'] = 'full of magic'
    if effects.bursts or effects.rise_magic and effects.magic < HELP_COST:
        effects.help_chance = 0.0


def live_hour(babies, found, fed, mother=(), is_night=False, phase=None, temper=0.0, gloom=0.0,
              magic=0.0):
    """babies pairs each living one with its types, fed is what she had lately."""
    effects = Effects(temper, gloom, magic)
    effects.rise = effects.rise_gloom = effects.rise_magic = 0.0
    for baby, occults in babies:
        if baby.haunted:
            _ghost(effects, baby, strength(baby.age), is_night)
        for occult in occults:
            if occult in NATURES:
                NATURES[occult](effects, baby, strength(baby.age), mother, found, fed, is_night,
                                phase if is_night and phase in MOONS[occult] else None)
    if effects.rise:
        _keep_temper(effects, found)
    elif not any('WEREWOLF' in occults for _, occults in babies):
        effects.temper = 0.0
    if any('FAIRY' in occults for _, occults in babies):
        _keep_gloom(effects, found)
    else:
        effects.gloom = 0.0
    if effects.rise_magic or effects.help_chance:
        _keep_magic(effects, found)
    else:
        effects.magic = 0.0
    return effects
