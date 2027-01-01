"""What a baby presses on where it lies, and what that costs its mother.

No game imports. The game makes several needs drop faster while she is pregnant, however the babies lie. Here
every need gets a share of that: all of it at worst, so she is never worse off than without the mod.
"""
import random

from gravida.ledger import FIRST_TRIMESTER
from gravida.stir_data import DOING_BADLY, LARGE, SMALL, leaning

BLADDER, BACK, STOMACH = 'bladder', 'back', 'stomach'
MOODS = ('press_bladder', 'press_back', 'press_stomach', 'press_many')
LOW, HIGH, BEHIND = -0.42, 0.42, 0.68  # from where on it is felt
# Shares of what the game adds, for one, two, and three babies or more, and with a baby right on the spot.
SHARES = {'bladder': (0.2, 0.5, 0.75), 'energy': (0.2, 0.6, 0.8), 'hunger': (0.4, 0.8, 1.0)}
ON_THE_SPOT = {'bladder': 0.9, 'energy': 1.0}
FED = 2.0  # how much more hunger a baby brings for its size
FULL_SOONER = 0.6  # of a meal reaches her while a baby lies against her stomach
KICKED = -6  # what a kick on the bladder does at once
# Room lasts a while after a nudge, longer with a calm baby. In hours.
RESTS = {'calm': 8, 'cautious': 7, 'sunny': 5, 'sensitive': 5, 'intense': 3, 'wiggly': 3}
EASY, LARGE_HARDER, EACH_HARDER, LIVELY_EASIER, LEAST = 0.9, 0.25, 0.15, 0.1, 0.25
ROOM = 0.35  # how far from the middle a baby stays meanwhile


def presses_on(fetus):
    """Only the worst of it, or None. Before the second trimester there is room for everyone."""
    if fetus.lost or fetus.age < FIRST_TRIMESTER or fetus.place is None:
        return None
    y = fetus.place[1]
    over = {BLADDER: (LOW - y) / (1 + LOW), STOMACH: (y - HIGH) / (1 - HIGH), BACK: (fetus.back - BEHIND) / (1 - BEHIND)}
    worst = max(over, key=over.get)
    return worst if over[worst] > 0 else None


def pressed(living):
    return {spot for spot in map(presses_on, living) if spot is not None}


def shares(living):
    """{need: how much of what the game adds}"""
    if not living:
        return {}
    spots, step = pressed(living), min(len(living), 3) - 1
    found = {need: each[step] for need, each in SHARES.items()}
    if BLADDER in spots:
        found['bladder'] = ON_THE_SPOT['bladder']
    if BACK in spots:
        found['energy'] = ON_THE_SPOT['energy']
    bigger = max(f.size for f in living) - 1
    found['hunger'] = min(max(found['hunger'] + FED * bigger, 0.1), 1.0)
    return found


def mood(living):
    """The name of the mood that tells her, or None."""
    spots = pressed(living)
    return None if not spots else 'press_many' if len(spots) > 1 else 'press_' + spots.pop()


def gives_way(fetus, count):
    """The chance that a nudge moves it."""
    chance = EASY - EACH_HARDER * (count - 1)
    if fetus.size >= LARGE:
        chance -= LARGE_HARDER
    if leaning(fetus) in ('wiggly', 'intense') and fetus.condition > DOING_BADLY:
        chance += LIVELY_EASIER
    elif fetus.size < SMALL:
        chance += LIVELY_EASIER
    return min(max(chance, LEAST), 1.0)


def make_way(fetus):
    """It lies where it is no trouble, and stays there for some hours."""
    x, y = fetus.place
    fetus.place = (round(0.5 * x, 2), min(max(y, -ROOM), ROOM))
    fetus.back = min(fetus.back, ROOM)
    fetus.rests = RESTS[leaning(fetus)]


def nudge(living, rng=random):
    """Those that press on something, or else all of them. Returns False when none gave way."""
    pressing = [fetus for fetus in living if presses_on(fetus) is not None]
    moved = [fetus for fetus in pressing or living if rng.random() < gives_way(fetus, len(living))]
    for fetus in moved:
        make_way(fetus)
    return bool(moved)


def an_hour_later(living):
    for fetus in living:
        fetus.rests = max(fetus.rests - 1, 0)
