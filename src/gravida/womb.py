"""Where each baby lies in the belly, and what that does to its shape.

No game imports. Places run from -1 to 1: x to the mother's left, y upwards. They are
saved; the first place comes from the seed. What a baby presses on there is in position.py.
"""
import math
import random

from gravida.body import slider_id
from gravida.position import ROOM
from gravida.stir_data import OCCULT_SHARE, OCCULT_STIRS, kind_of_stir

# The eight spots that can bulge: left, middle and right; upper, middle and lower.
SPOTS = {'UL': (0.78, 0.82), 'UC': (0.0, 0.88), 'UR': (-0.78, 0.82), 'ML': (0.90, 0.0),
         'MC': (0.0, 0.0), 'MR': (-0.90, 0.0), 'LL': (0.68, -0.82), 'LR': (-0.68, -0.82)}
BULGES = {key: slider_id('Gravida_Bulge_' + key) for key in SPOTS}
SHAPES = ('High', 'Low', 'Wide', 'Tight')
# Each shape moves the belly bones, and once more any clothes that lack them.
SHAPE = {name: slider_id('Gravida_Belly_' + name) for name in SHAPES}
SHAPE_CLOTHES = {(name, sex): slider_id('Gravida_Belly_{}_{}'.format(name, sex))
                 for name in SHAPES for sex in 'FM'}
# The womb reaches the ribs late. This one needs no bones.
FULL = {sex: slider_id('Gravida_Belly_Full_' + sex) for sex in 'FM'}
# The womb grows out of the pelvis, so the lower abdomen fills first. No bones either.
ROOT = {sex: slider_id('Gravida_Belly_Root_' + sex) for sex in 'FM'}
# Several babies push the belly straight ahead. The same again.
AHEAD = {sex: slider_id('Gravida_Belly_Ahead_' + sex) for sex in 'FM'}
SLIDERS = (tuple(BULGES.values()) + tuple(SHAPE.values()) + tuple(SHAPE_CLOTHES.values())
           + tuple(FULL.values()) + tuple(ROOT.values()) + tuple(AHEAD.values()))

SHOWS_FROM, FULL_AT = 0.33, 0.85  # of the pregnancy
MOST_BULGE, MOST_SHAPE = 0.7, 0.8  # more turns a bulge into a spike
SPREAD = 0.72
# The size of the belly at which it starts to fill up below the ribs, and at which it is there.
FILLS_FROM, FILLED_AT = 0.45, 0.90
# Shortly before the birth the head sinks into the pelvis, and the ribs are free again.
SAG, SAGS_FROM, EMPTIES = 0.30, 0.90, 0.25
# At first the womb hides in the pelvis. Between these sizes the belly catches up with its age.
HIDDEN_UNTIL, CAUGHT_UP = 0.10, 0.85
ROOTS_FROM, ROOTED_AT, ROOT_SINKS = 0.08, 0.80, 0.20
# The game's motions know nothing of her belly. The smaller it is, the less often arms sink into it.
SMALLER = (0.80, 0.75, 0.70)  # for one, two, and three babies or more
AHEAD_FROM, AHEAD_AT, AHEAD_EACH = 0.35, 0.90, 0.5  # for each baby after the first
DROPS_FROM, DROP = 0.80, 0.08
STEP = 0.05


def _clamp(value, low, high):
    return min(max(value, low), high)


def place(fetus):
    """(x, y) of a baby."""
    found = fetus.place
    if found is None:
        rng = random.Random(fetus.seed + 1)
        angle, far = rng.uniform(0, 2 * math.pi), rng.uniform(0.35, 0.78)
        found = fetus.place = (round(math.cos(angle) * far, 2), round(math.sin(angle) * far, 2))
    return found


def _move(fetus, x, y):
    # Late in the pregnancy babies sink towards the pelvis.
    y = 0.9 * y - DROP * max(fetus.age - DROPS_FROM, 0) / (1 - DROPS_FROM)
    if fetus.rests:  # after a nudge it only moves within the room it has
        y, fetus.back = _clamp(y, -ROOM, ROOM), min(fetus.back, ROOM)
    fetus.place = (round(_clamp(x, -0.95, 0.95), 2), round(_clamp(y, -0.92, 0.92), 2))


def make_room(living):
    """Babies that lie on top of each other move apart."""
    if len(living) < 2:
        return
    for i, fetus in enumerate(living):
        x, y = place(fetus)
        others = [place(other) for other in living if other is not fetus]
        if min(math.hypot(x - a, y - b) for a, b in others) < 0.45:
            angle = 2 * math.pi * i / len(living) + 0.4
            _move(fetus, 0.75 * math.cos(angle), 0.68 * math.sin(angle))


def stir(moving, what=(), rng=random, occult=()):
    """The babies move while she does this. Returns what it looks like on her belly.

    occult: the types of a baby that moves alone."""
    if len(moving) > 1:
        for i, fetus in enumerate(moving):
            side = 1 if i % 2 == 0 else -1
            _move(fetus, side * rng.uniform(0.6, 0.95), rng.uniform(-0.8, 0.8))
        return 'fight' if len(moving) == 2 else 'fight_many'
    fetus, = moving
    own = [OCCULT_STIRS[name] for name in occult if name in OCCULT_STIRS]
    if own and rng.random() < OCCULT_SHARE:
        return rng.choice(own)
    kind, (x, y) = kind_of_stir(fetus, what, rng), place(fetus)
    if kind in ('hiccups', 'busy'):
        return kind
    if kind == 'turn':
        fetus.back = round(rng.uniform(0, 0.9), 2)  # a turn is what brings its back to hers, or away
        _move(fetus, (-1 if x > 0 else 1) * rng.uniform(0.5, 0.9), y + rng.uniform(-0.3, 0.3))
        return 'turn_lr' if x > 0 else 'turn_rl'
    _move(fetus, x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3))
    if kind == 'relay':
        return 'relay_lr' if fetus.place[0] > 0 else 'relay_rl'
    if kind == 'limbs':
        return 'limbs_l' if fetus.place[0] > 0 else 'limbs_r'
    spot = nearest(*fetus.place).lower()
    return ('poke_' if spot == 'mc' else kind + '_') + spot


def nearest(x, y):
    """The spot a kick at this place shows at. The middle of the ribs belongs to its sides."""
    return min((key for key in SPOTS if key != 'UC'),
               key=lambda key: math.hypot(x - SPOTS[key][0], y - SPOTS[key][1]))


def answer(living):
    """The one furthest to her left comes to her hand there. Returns it."""
    fetus = max(living, key=lambda each: place(each)[0])
    fetus.place = (0.85, place(fetus)[1])
    return fetus


def _in_steps(amounts, most):
    amounts = {key: round(round(min(value, most) / STEP) * STEP, 2)
               for key, value in amounts.items()}
    return {key: value for key, value in amounts.items() if value > 0}


def ease(now, goal, most=STEP):
    """One small step from these amounts towards the others, so the belly never jumps."""
    found = {}
    for key in set(now) | set(goal):
        here, there = now.get(key, 0.0), goal.get(key, 0.0)
        value = round(here + _clamp(there - here, -most, most), 2)
        if value > 0:
            found[key] = value
    return found


def _sunk(age):
    return _clamp((age - SAGS_FROM) / (1 - SAGS_FROM), 0.0, 1.0)


def _rise(low, high, value):
    share = _clamp((value - low) / (high - low), 0.0, 1.0)
    return share * share * (3 - 2 * share)


def smaller(count):
    """How much of its full size the belly gets."""
    return SMALLER[_clamp(count, 1, len(SMALLER)) - 1]


def shown(belly, count=1):
    """How large the belly looks, for the size it has. It shows late, then grows fast."""
    return smaller(count) * belly * _rise(HIDDEN_UNTIL, CAUGHT_UP, belly)


def rootedness(age, belly):
    """How far the lower abdomen fills, from the pubic bone up. It leads the rest."""
    share = _clamp((belly - ROOTS_FROM) / (ROOTED_AT - ROOTS_FROM), 0.0, 1.0)
    return round(share * (1 - ROOT_SINKS * (1 - _sunk(age))), 2)


def fullness(age, belly):
    """How far the belly fills the space below the ribs. Several babies get there sooner."""
    return round(_rise(FILLS_FROM, FILLED_AT, belly) * (1 - EMPTIES * _sunk(age)), 2)


def aheadness(count, belly):
    """How far several babies push the belly forward."""
    return round(min(AHEAD_EACH * (count - 1), 1.0) * _rise(AHEAD_FROM, AHEAD_AT, belly), 2)


def sliders(living, age, tight, strength, is_female, belly=None):
    """{slider: amount} for the size of the belly, how the babies lie and how hard it is (0 to 3)."""
    if not living:
        return {}
    belly, sex = age if belly is None else belly, 'F' if is_female else 'M'
    result = {FULL[sex]: fullness(age, belly), ROOT[sex]: rootedness(age, belly),
              AHEAD[sex]: aheadness(len(living), belly)}
    scale = smaller(len(living))
    result = {key: round(value * scale, 2) for key, value in result.items() if value > 0}
    if strength > 0 and age >= SHOWS_FROM:
        result.update(_lying(living, age, tight, strength * scale, is_female))
    return result


def _lying(living, age, tight, strength, is_female):
    scale = strength * _clamp((age - 0.15) / (FULL_AT - 0.15), 0.0, 1.0)
    firm = tight / 3
    bulges = dict.fromkeys(SPOTS, 0.0)
    sag = SAG * _sunk(age)
    shapes = {'High': 0.0, 'Low': sag, 'Tight': firm * strength,
              'Wide': 0.2 * min(len(living) - 1, 2) * scale}
    for fetus in living:
        x, y = place(fetus)
        for key, (left, up) in SPOTS.items():
            far = ((x - left) ** 2 + (y - up) ** 2) / SPREAD ** 2
            bulges[key] = max(bulges[key], math.exp(-far / 2) * fetus.size * scale
                              * (1 + 0.38 * firm))
        shapes['High'] = max(shapes['High'], 0.6 * (y - 0.35) * scale)
        shapes['Low'] = max(shapes['Low'], sag + 0.5 * (-y - 0.30) * scale)
    result = {BULGES[key]: value for key, value in _in_steps(bulges, MOST_BULGE).items()}
    for name, value in _in_steps(shapes, MOST_SHAPE).items():
        result[SHAPE[name]] = value
        result[SHAPE_CLOTHES[name, 'F' if is_female else 'M']] = value
    return result
