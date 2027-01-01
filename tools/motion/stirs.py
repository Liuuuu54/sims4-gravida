"""What the babies do to the skin of her belly. Nothing else of her moves, so it goes with anything she does.

Every stir is a function of the second that returns how far each belly bone moves, {key: (left, up, front)}.
What she does about it, if anything, is in reactions.py."""
import math

import numpy as np

import field
import reactions
from bones import BONES
from choreography import FPS, curve

# Where a kick shows.
SPOTS = {'UL': (0.075, 1.195), 'ML': (0.088, 1.135), 'LL': (0.070, 1.065), 'UR': (-0.075, 1.195), 'MR': (-0.088, 1.135),
         'LR': (-0.070, 1.065), 'MC': (0.015, 1.150)}
LEAD, REST = 0.2, 0.4  # seconds of a quiet belly before and after
MOST = 0.075  # metres; the skin is tight, so several pushes together never go further
POP, SINK = 0.15, 0.55  # seconds; a push is there at once and takes its time to go
LIMB, LIMB_FAR = 0.040, 0.034  # metres; how wide a hand or foot is under the skin, and how far it comes
BODY, BODY_FAR = 0.050, 0.046  # the same for a bottom or two feet at once
BACK, BACK_FAR = 0.070, 0.034  # and for a whole back
DRAWN = 0.22  # around a bump the skin is drawn in, which is what makes it stand out
# Where her palms hold on, in the world: a palm that lies there gives way with the skin.
PALMS = {'L': (0.055, 1.12), 'R': (-0.055, 1.12)}


def push(now, start, hold, size=1.0, pop=POP, sink=SINK):
    """Out at once, held for a while with a little trembling, and slowly back."""
    x = now - start
    if x <= 0 or x >= pop + hold + sink:
        return 0.0
    strain = 1 + 0.05 * math.sin(11 * x) * min((x - pop) / 0.1, 1) if pop < x < pop + hold else 1.0
    return float(size * strain * field.smoothstep(0, pop, x) * (1 - field.smoothstep(0, sink, x - pop - hold)))


def bump(left, up, amount, wide=LIMB, far=LIMB_FAR):
    """The belly bones around a baby that pushes from inside at one point, straight out of the skin."""
    out = np.array([1.1 * left / 0.09, 0.7 * (up - 1.12) / 0.09, 1.0])
    out /= np.linalg.norm(out)
    away = ((field.POINTS - (left, up)) ** 2).sum(1)
    rows = np.exp(-away / (2 * wide ** 2)) - DRAWN * np.exp(-away / (2 * (2 * wide) ** 2))
    # Between two bones both have to go further, for the skin there to come as far as anywhere else.
    lift = field.weights(np.array([[left, up, 0.15]]))[0] @ rows
    return {key: out * far * amount * row / max(lift, 0.30) for key, row in zip(field.KEYS, rows)}


def tight(parts):
    """Several pushes at once."""
    found = {}
    for key in BONES:
        total = sum((part[key] for part in parts), np.zeros(3))
        far = np.linalg.norm(total)
        found[key] = total * (MOST * math.tanh(far / MOST) / far) if far > 1e-9 else total
    return found


def _poke(left, up):
    """One quick kick."""
    return 0.8, lambda now: [bump(left, up, push(now, 0, 0.05, 0.8))]


def _press(left, up):
    """A foot pushes and stays there, searching a little."""
    def at(now):
        drift = 0.012 * math.sin(2.6 * now)
        return [bump(left + 0.4 * drift, up + drift, push(now, 0, 0.95, 1.0, 0.20, 0.6))]
    return 1.8, at


def _limbs(side):
    """A hand and a foot, close together, feel their way along the skin."""
    x = curve((0, 0.035), (0.3, 0.040), (1.3, 0.085), (1.8, 0.085))
    y = curve((0, 1.110), (0.5, 1.150), (1.3, 1.180), (1.8, 1.175))

    def at(now):
        return [bump(side * x(now), y(now), push(now, 0.10, 0.95, 0.9, 0.18, 0.4)),
                bump(side * (x(now) - 0.060), y(now) - 0.075, push(now, 0, 0.75, 0.8, 0.18, 0.4))]
    return 1.7, at


def _turn(side):
    """The whole baby turns over: a broad swelling glides across, low, with small parts trailing behind."""
    x = curve((0, 1), (0.35, 0.9), (1.35, -0.8), (1.9, -1))

    def at(now):
        way = x(now)
        return [bump(side * 0.090 * way, 1.075 + 0.045 * (1 - way * way), push(now, 0, 0.95, 1.0, 0.40, 0.7), BACK, BACK_FAR),
                bump(side * 0.090 * min(way + 0.9, 1), 1.180, push(now, 0.45, 0.45, 0.6, 0.25, 0.5))]
    return 2.1, at


def _relay(side):
    """A big stretch: out at the top of one side, and before that has gone, at the bottom of the other."""
    def at(now):
        return [bump(side * 0.085, 1.195, push(now, 0, 0.32, 1.0, 0.14, 0.35), BODY, BODY_FAR),
                bump(-side * 0.080, 1.065, push(now, 0.38, 0.38, 1.0, 0.14, 0.45), BODY, BODY_FAR)]
    return 1.4, at


def _hiccups(left, up):
    """Small and even, always in the same place."""
    return 6.0, lambda now: [bump(left, up, push(now, start, 0, 0.5, 0.10, 0.30))
                             for start in np.arange(0, 5.8, 1.15)]


def _hits(seconds, *hits):
    """(start, how long it stays, left, up, size), one after the other and over each other."""
    return seconds, lambda now: [bump(left, up, push(now, start, hold, size, 0.14, 0.40), BODY, BODY_FAR)
                                 for start, hold, left, up, size in hits]


def _heart():
    """All of it draws in and lets go again like a heart, two beats at a time, harder and then weaker."""
    where = [(left, up) for left in (-0.07, 0, 0.07) for up in (1.08, 1.17)]
    force = curve((0, 0.4), (1.5, 0.9), (3.5, 1), (5.2, 0.4), (6.0, 0))

    def at(now):
        beat = sum(size * push(now, start + late, 0.02, 1.0, 0.12, 0.35) for start in np.arange(0.1, 5.4, 1.05)
                   for late, size in ((0.0, 1.0), (0.28, 0.65)))
        return [bump(left, up, -0.30 * float(force(now)) * beat, BACK, BACK_FAR) for left, up in where]
    return 6.0, at


def _tide():
    """A swell that runs from side to side, and a smaller one behind it."""
    def at(now):
        height = field.smoothstep(0, 0.9, now) * (1 - field.smoothstep(5.8, 7.2, now))
        parts = []
        for late, size in ((0.0, 1.0), (0.45, 0.6)):
            way = math.cos(2 * math.pi * (now - late) / 2.2)
            parts.append(bump(0.095 * way, 1.110 + 0.030 * (1 - way * way), float(size * height), BACK, BACK_FAR))
        return parts
    return 7.2, at


def _wings():
    """Two small places side by side that beat in turn, and wander."""
    beats = curve((0, 0), (0.25, 1), (1.30, 0.6), (1.80, 1), (3.30, 1), (4.20, 0), (4.6, 0))

    def at(now):
        x, y = 0.030 * math.sin(1.3 * now), 1.130 + 0.025 * math.sin(1.9 * now)
        beat = math.sin(2 * math.pi * 4.5 * now)
        return [bump(x + side * 0.042, y + 0.010 * side, float(beats(now)) * 0.45 * max(side * beat, 0.0) ** 0.8) for side in (1, -1)]
    return 4.6, at


def _both(seconds, *parts):
    """Whole stirs in a row: (start, stir)."""
    return seconds, lambda now: [each for start, (length, at) in parts if 0 <= now - start <= length
                                 for each in at(now - start)]


def stirs():
    """{name: (seconds, the pushes at a second)}"""
    found = {}
    for key, spot in SPOTS.items():
        found['poke_' + key.lower()] = _poke(*spot)
    for key, spot in SPOTS.items():
        if key != 'MC':
            found['press_' + key.lower()] = _press(*spot)
    for name, side in (('lr', 1), ('rl', -1)):
        found['turn_' + name] = _turn(side)
        found['relay_' + name] = _relay(side)
    for name, side in (('l', 1), ('r', -1)):
        found['limbs_' + name] = _limbs(side)
    found['hiccups'] = _hiccups(0.030, 1.060)
    # Twins: each keeps to its own side and gives back what it got.
    found['fight'] = _hits(3.9, (0, 0.15, 0.09, 1.16, 0.76), (0.35, 0.20, -0.09, 1.09, 0.82), (0.85, 0.05, 0.09, 1.08, 0.65),
                           (1.10, 0.30, -0.08, 1.18, 0.82), (1.35, 0.40, 0.085, 1.12, 0.88), (2.05, 0.05, -0.09, 1.10, 0.65),
                           (2.30, 0.05, 0.09, 1.17, 0.65), (2.50, 0.50, -0.085, 1.07, 0.82))
    # Three or more: there is no telling where next.
    found['fight_many'] = _hits(4.6, (0, 0.10, 0.09, 1.10, 0.71), (0.25, 0.25, -0.075, 1.19, 0.82), (0.60, 0.10, 0.07, 1.05, 0.71),
                                (0.80, 0.20, 0.0, 1.20, 0.76), (1.05, 0.10, -0.09, 1.09, 0.71), (1.30, 0.35, 0.09, 1.17, 0.88),
                                (1.65, 0.10, -0.06, 1.05, 0.71), (1.90, 0.30, 0.02, 1.12, 0.76), (2.25, 0.10, -0.09, 1.15, 0.76),
                                (2.50, 0.30, 0.085, 1.07, 0.82), (2.80, 0.60, -0.08, 1.18, 0.88), (3.10, 0.40, 0.09, 1.16, 0.76))
    found['busy'] = _both(6.6, (0, found['turn_rl']), (1.9, found['limbs_l']), (3.4, found['press_mr']), (4.95, found['relay_rl']))
    # What only occult babies do. She keeps time with them, see reactions.py.
    found['drain'] = _heart()
    found['barrage'] = _hits(4.0, *((at, 0.04, *SPOTS[key], 1.0) for at, key in zip(
        reactions.BLOWS, ('UL', 'UL', 'MC', 'LR', 'UR', 'ML', 'LL', 'MC', 'UR', 'UL'))))
    found['waves'] = _tide()
    # The first one is right under her hand and gone at once, the last one lies down in it.
    found['spark'] = _hits(6.8, (1.10, 0.0, -0.040, 1.125, 1.0), (1.32, 0.0, 0.050, 1.160, 0.5), (4.12, 0.0, -0.040, 1.125, 0.35),
                           (5.40, 0.7, -0.040, 1.120, 0.7))
    found['flutter'] = _wings()
    # Even as a signal: three, and three again.
    found['hush'] = _hits(7.6, *((at, 0.10, 0.040, 1.120, 0.55) for at in (4.4, 4.95, 5.5, 6.3, 6.6, 6.9)))
    # Her left hand has to get there first, see touch in reactions.py.
    found['answer'] = _both(3.6, (1.7, _press(0.072, 1.105)))
    return found


def skin(moved, left, up):
    """How far the skin goes at one place."""
    place = np.array([[left, up, 0.15]])
    return sum(share * moved[key] for key, share in zip(field.KEYS, field.weights(place)[0]))


def frames(seconds, at, size=1.0):
    """Every frame, with a quiet belly at both ends: {belly bone: rows}, and the same for her palms."""
    count = int(round((LEAD + seconds + REST) * FPS)) + 1
    rows = [{key: size * row for key, row in tight(at(tick / FPS - LEAD)).items()} for tick in range(count)]
    return ({key: np.array([row[key] for row in rows]) for key in BONES},
            {side: np.array([skin(row, *spot) for row in rows]) for side, spot in PALMS.items()})
