"""How far pregnancy moves the chest and hips sliders.

No game imports, so this can be tested outside the game. Neither depends on the
belly: the number and size of the babies must not change the chest or hips.
"""


def slider_id(name):
    """Hash a slider name the way tools/morph/build_body.py does."""
    value = 0xCBF29CE484222325
    for byte in name.lower().encode('ascii'):
        value = (value * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
        value ^= byte
    return value


CHEST = slider_id('Gravida_Chest')
HIPS = slider_id('Gravida_Hips')
# The game flattens the chest of a female werewolf's beast form. The first slider
# takes that back, the second grows it like the human one.
WOLF_CHEST = slider_id('Gravida_WolfChest')
WOLF_GROWTH = slider_id('Gravida_WolfGrowth')
# The beast form's own chest sliders. The game stores them but they do nothing.
WOLF_LARGE, WOLF_SMALL = 0xE2DF3A02D4EC8AEA, 0xBFB3A09D9BA7F89D

CHEST_AT_TERM = 0.5
# The rest of the slider is kept for weight gained from eating too much.
HIPS_AT_TERM = 0.6
# While nursing the chest stays, a little fuller than at term.
CHEST_NURSING = 0.55
# Each dairy meal of the last day adds a step, up to this many.
MOST_DAIRY = 3
# How much of the flat shape stays on a beast form made with the smallest chest.
WOLF_FLAT = 0.7
# Every change makes the game rebuild the Sim's body, so move in small steps.
STEP = 0.05
# One step back every this many hours after birth: about five days.
FADE_HOURS = 12
# Shares of the growth at which she notices it: three times a pregnancy.
NOTICED_AT = (0.4, 0.7, 1.0)


def _in_steps(amount):
    return round(round(amount / STEP) * STEP, 2)


def is_nursing_name(name):
    """Whether an interaction is a successful feeding at the breast."""
    name = name.lower()
    return (('breastfeed' in name or 'feed_body' in name)
            and 'fail' not in name and 'bottle' not in name)


def targets(age):
    """Slider amounts for a gestational age from 0 to 1."""
    age = min(max(age, 0.0), 1.0)
    return {
        # Grows early, before the belly shows, then slows down.
        CHEST: _in_steps(CHEST_AT_TERM * age ** 0.6),
        # Starts late in the first trimester.
        HIPS: _in_steps(HIPS_AT_TERM * max(age - 0.25, 0.0) / 0.75),
    }


def with_wolf_chest(amounts, large=0.0, small=0.0):
    """The same amounts with a beast form chest that follows the human one.

    large and small are what the player chose for this Sim's own chest. The human
    slider is left out: it still works on clothes, which would grow twice.
    """
    result = {k: v for k, v in amounts.items() if k != CHEST}
    result[WOLF_CHEST] = round(1 - WOLF_FLAT * min(small, 1.0), 2)
    growth = round(min(large + amounts.get(CHEST, 0.0), 1.0), 2)
    if growth > 0:
        result[WOLF_GROWTH] = growth
    return result


def without_wolf_chest(amounts, large=0.0):
    """The chest and hips amounts behind those of with_wolf_chest."""
    result = {k: v for k, v in amounts.items() if k in (CHEST, HIPS)}
    chest = _in_steps(amounts.get(WOLF_GROWTH, 0.0) - large)
    if CHEST not in result and chest > 0:
        result[CHEST] = chest
    return result


def noticed(before, after):
    """Which parts just grew enough for her to feel it: 'chest', 'hips'."""
    return [name for name, key, full in (('chest', CHEST, CHEST_AT_TERM),
                                         ('hips', HIPS, HIPS_AT_TERM))
            if any(before.get(key, 0.0) < _in_steps(full * share) <= after.get(key, 0.0)
                   for share in NOTICED_AT)]


def next_amounts(current, age, hour, nursing=False, dairy=0):
    """Amounts for this hour. age is None when the Sim is not pregnant.

    dairy is the number of dairy meals in the last day. It does nothing for a
    Sim who is neither pregnant nor nursing.

    The current amounts are saved with the Sim, so fading needs no records.
    """
    wanted = targets(age or 0.0)
    if nursing:
        # One step an hour, for Sims who nurse without having been pregnant.
        milk = min(CHEST_NURSING, current.get(CHEST, 0.0) + STEP)
        wanted[CHEST] = max(wanted[CHEST], milk)
    if nursing or age is not None:
        wanted[CHEST] += STEP * min(dairy, MOST_DAIRY)
    result = {}
    for key, target in wanted.items():
        amount = current.get(key, 0.0)
        if amount > target and hour % FADE_HOURS == 0:
            amount = max(target, amount - STEP)
        result[key] = round(max(amount, target), 2)
    return result
