"""What she does about her babies: a few gestures that go with whatever they are up to.

Her belly moves by itself, see stirs.py. Only a practice contraction and a push of her own hand shape it here.
The six for occult babies keep time with the stir of the same name, which starts at the same moment."""
import math

import numpy as np

from choreography import APART, Belly, Hand, contraction, curve, nudge, pang, perform, soothe


def startle(rig, stance, belly):
    """A start, a look down with both hands in the air, and a smile."""
    end = 3.2
    sink = curve((0, 0), (0.20, 0), (0.45, -0.030), (0.85, -0.014), (1.8, -0.010), (2.8, 0), (end, 0))
    back = curve((0, 0), (0.20, 0), (0.45, -0.030), (1.1, -0.020), (2.0, -0.012), (2.9, 0), (end, 0))
    fold = curve((0, 0), (0.20, 0), (0.40, -8), (0.90, 8), (1.7, 7), (2.4, -1), (2.9, 0), (end, 0))
    nod = curve((0, 0), (0.20, 0), (0.42, -9), (0.85, 18), (1.75, 21), (2.3, -2), (2.9, 0), (end, 0))
    tilt = curve((0, 0), (0.8, 0), (1.5, 6), (2.2, 4), (2.9, 0), (end, 0))
    shrug = curve((0, 0), (0.20, 0), (0.38, 14), (0.85, 4), (1.4, 0), (end, 0))
    jump = {'L': curve((0, 0), (0.16, 0), (0.58, 0.85), (1.0, 0.55), (1.6, 0.35), (2.5, 0), (end, 0)),
            'R': curve((0, 0), (0.18, 0), (0.64, 0.85), (1.1, 0.50), (1.7, 0.30), (2.6, 0), (end, 0))}
    scare = curve((0, 0), (0.20, 0), (0.33, 1), (0.65, 0.8), (1.3, 0), (end, 0))
    smile = curve((0, 0), (1.1, 0), (1.8, 0.8), (2.4, 1), (3.1, 0), (end, 0))
    gaze = curve((0, 0), (0.42, 0), (0.62, 1), (1.85, 1), (2.15, 0), (end, 0))
    lids = curve((0, 0), (0.56, 0), (0.63, 1), (0.72, 0), (1.95, 0), (2.03, 1), (2.13, 0), (end, 0))

    def score(now):
        body = dict(sink=sink(now), back=back(now), fold=fold(now), chest=0.7 * fold(now), nod=nod(now), tilt=tilt(now),
                    shrug=shrug(now), fright=scare(now), smile=smile(now), gaze=gaze(now), lids=lids(now))
        return body, {side: Hand(0, (0, 1.1), up=jump[side](now)) for side in 'LR'}, {}

    return perform(rig, stance, end, belly, score) + ([(0.22, 'voe_react_2surprised')],)


def touch(rig, stance, belly, s):
    """One hand goes to her side (s = 1: the left), waits for an answer, and strokes it."""
    end = 5.0
    near, far = ('L', 'R') if s > 0 else ('R', 'L')
    lay = curve((0, 0), (0.25, 0), (1.10, 1), (3.75, 1), (4.70, 0), (end, 0))
    rub = curve((0, 0), (2.1, 0), (2.5, 1), (3.3, 1), (3.7, 0), (end, 0))
    settle = curve((0, 0), (0.25, 0), (1.3, 1), (3.4, 1), (4.6, 0), (end, 0))
    nod = curve((0, 0), (0.20, 0), (0.95, 18), (2.0, 21), (3.2, 18), (3.9, -2), (4.6, 0), (end, 0))
    look = curve((0, 0), (0.25, 0), (1.0, 10), (3.1, 9), (3.8, -3), (4.5, 0), (end, 0))
    tilt = curve((0, 0), (0.6, 0), (1.6, 4), (2.7, 8), (3.6, 4), (4.5, 0), (end, 0))
    air = curve((0, 0), (0.4, 0), (1.4, 0.8), (2.4, 0), (3.5, 1), (4.6, 0), (end, 0))
    smile = curve((0, 0), (1.4, 0), (2.5, 0.8), (3.8, 1), (4.8, 0), (end, 0))
    gaze = curve((0, 0), (0.35, 0), (0.6, 1), (3.35, 1), (3.65, 0), (end, 0))
    lids = curve((0, 0), (0.50, 0), (0.58, 1), (0.68, 0), (3.42, 0), (3.50, 1), (3.60, 0), (end, 0))

    def score(now):
        set_, turned = float(settle(now)), s * float(look(now))
        body = dict(left=-s * 0.014 * set_, sink=-0.010 * set_, back=-0.012 * set_, fold=5 * set_, chest=2 * set_, nod=nod(now),
                    look=turned, tilt=s * tilt(now), breath=2.5 * air(now), smile=smile(now), gaze=gaze(now),
                    aside=turned / 10 * gaze(now), lids=lids(now))
        circle = 0.018 * rub(now) * np.array([math.cos(5 * now), math.sin(5 * now)])
        return body, {near: Hand(lay(now), np.array([s * 0.066, 1.105]) + circle, (0.94, -0.12), 0.024, apart=APART['kick']),
                      far: Hand(0, (0, 1.1))}, {}

    return perform(rig, stance, end, belly, score) + ([],)


def hug(rig, stance, belly):
    """Both arms around all of it, bent over it, until it is quiet; then she breathes out."""
    end = 5.6
    lay = {'L': curve((0, 0), (0.15, 0), (1.05, 1), (3.90, 1), (5.00, 0), (end, 0)),
           'R': curve((0, 0), (0.30, 0), (1.25, 1), (4.10, 1), (5.20, 0), (end, 0))}
    nod = curve((0, 0), (0.15, 0), (1.10, 20), (1.60, 24), (3.00, 21), (3.60, -8), (4.30, 3), (5.10, 0), (end, 0))
    fold = curve((0, 0), (0.15, 0), (1.40, 17), (3.00, 14), (3.70, -3), (4.70, 0), (end, 0))
    sink = curve((0, 0), (0.15, 0), (1.40, -0.050), (3.00, -0.042), (3.90, -0.008), (5.00, 0), (end, 0))
    back = curve((0, 0), (0.15, 0), (1.40, -0.050), (3.00, -0.045), (4.00, -0.006), (5.00, 0), (end, 0))
    air = curve((0, 0), (2.90, 0), (3.60, 1), (3.85, 1), (4.70, -0.2), (5.30, 0), (end, 0))
    strain = curve((0, 0), (0.50, 0), (1.40, 1), (3.10, 0.8), (3.70, 0), (end, 0))
    gaze = curve((0, 0), (0.30, 0), (0.55, 1), (3.10, 1), (3.45, 0), (4.05, 0), (4.35, 0.8), (4.90, 0), (end, 0))
    lids = curve((0, 0), (1.10, 0), (1.45, 1), (3.10, 1), (3.60, 0.5), (4.00, 0), (end, 0))
    puff = curve((0, 0), (3.60, 0), (4.05, 7), (4.70, 0), (end, 0))
    smile = curve((0, 0), (3.90, 0), (4.50, 1), (5.00, 0.8), (5.50, 0), (end, 0))

    def score(now):
        body = dict(sink=sink(now), back=back(now), fold=fold(now), chest=0.6 * fold(now), nod=nod(now), shrug=11 * strain(now),
                    breath=5 * air(now), strain=strain(now), smile=smile(now), gaze=gaze(now), lids=lids(now), jaw=puff(now))
        # The right arm lies over the left one.
        return body, {'L': Hand(lay['L'](now), (0.062, 1.050), (0.92, -0.30), 0.044, apart=APART['many']),
                      'R': Hand(lay['R'](now), (-0.066, 1.140), (0.92, -0.08), 0.044, apart=APART['many'])}, {}

    return perform(rig, stance, end, belly, score) + ([],)


def drain(rig, stance, belly):
    """Vampires: her belly beats like a heart and takes her strength. She turns dizzy, holds her head and sways."""
    end = 8.2
    lay = {'L': curve((0, 0), (0.35, 0), (1.15, 1), (7.00, 1), (7.95, 0), (end, 0)),
           'R': curve((0, 0), (1.15, 0), (2.15, 1), (5.20, 1), (6.40, 0), (end, 0))}
    weak = curve((0, 0), (0.90, 0), (2.00, 0.8), (3.40, 1), (4.60, 0.6), (6.00, 0), (end, 0))
    side = curve((0, 0), (1.00, 0), (2.00, -0.022), (3.10, 0.034), (4.10, -0.018), (5.10, 0.008), (6.00, 0), (end, 0))
    tilt = curve((0, 0), (1.00, 0), (2.10, 6), (3.20, -8), (4.20, 5), (5.30, 0), (6.40, 4), (7.50, 0), (end, 0))
    nod = curve((0, 0), (0.25, 0), (1.00, 16), (1.70, 5), (2.60, 11), (3.60, 6), (4.80, 10), (5.60, 2), (6.40, 17), (7.10, 14), (8.00, 0), (end, 0))
    air = curve((0, 0), (1.40, 0), (2.30, -0.6), (3.60, 0.3), (4.30, -0.4), (5.30, 1), (6.30, 0), (end, 0))
    puff = curve((0, 0), (1.10, 0), (1.90, 4), (3.40, 5), (4.50, 2), (5.30, 0), (5.80, 6), (6.40, 0), (end, 0))
    strain = curve((0, 0), (0.60, 0), (1.80, 0.6), (3.40, 0.7), (5.20, 0), (end, 0))
    lids = curve((0, 0), (1.10, 0), (1.90, 0.7), (2.70, 1), (3.30, 0.5), (4.30, 1), (4.90, 0.5), (5.50, 0), (end, 0))
    gaze = curve((0, 0), (0.30, 0), (0.55, 1), (1.40, 0.7), (4.80, 0.6), (5.50, 0), (6.10, 1), (7.20, 1), (7.50, 0), (end, 0))
    smile = curve((0, 0), (5.80, 0), (6.70, 0.8), (7.40, 0.8), (8.10, 0), (end, 0))
    pat = curve((0, 0), (6.35, 0), (6.50, 1), (6.65, 0), (6.80, 1), (6.95, 0), (end, 0))

    def score(now):
        faint = float(weak(now))
        body = dict(left=side(now), sink=-0.038 * faint, back=-0.030 * faint, fold=6 * faint, chest=6 * faint, nod=nod(now),
                    tilt=tilt(now), look=-0.5 * tilt(now), breath=4 * air(now), jaw=puff(now), strain=strain(now), lids=lids(now),
                    gaze=gaze(now), smile=smile(now))
        return body, {'L': Hand(lay['L'](now), (0.055, 1.100), (0.94, -0.12), 0.024 + 0.018 * pat(now), apart=APART['soothe']),
                      'R': Hand(lay['R'](now), brow=True)}, {}

    return perform(rig, stance, end, belly, score) + ([],)


# When the feet land, in seconds of the stir; see barrage in stirs.py.
BLOWS = (0.0, 0.26, 0.50, 0.95, 1.18, 1.62, 1.85, 2.10, 2.70, 2.95)


def barrage(rig, stance, belly):
    """Werewolves: one kick after the other. She doubles over it with both hands, and gets her breath back."""
    end = 7.0
    lay = {'L': curve((0, 0), (0.25, 0), (0.95, 1), (5.70, 1), (6.70, 0), (end, 0)),
           'R': curve((0, 0), (0.35, 0), (1.10, 1), (5.50, 1), (6.50, 0), (end, 0))}
    down = curve((0, 0), (0.18, 0), (0.70, 0.7), (1.50, 0.85), (2.30, 1), (3.20, 0.95), (4.40, 0.1), (5.40, 0), (end, 0))
    strain = curve((0, 0), (0.18, 0), (0.45, 0.8), (1.60, 1), (3.20, 0.9), (4.10, 0), (end, 0))
    nod = curve((0, 0), (0.18, 0), (0.70, 14), (1.80, 10), (2.80, 15), (3.70, -4), (4.60, 14), (5.60, 10), (6.60, 0), (end, 0))
    air = curve((0, 0), (3.10, 0), (3.80, 1), (4.10, 1), (4.90, -0.2), (5.60, 0), (end, 0))
    puff = curve((0, 0), (0.30, 0), (0.55, 5), (1.30, 2), (2.10, 7), (2.90, 4), (3.50, 0), (4.10, 3), (4.40, 7), (5.10, 0), (end, 0))
    tilt = curve((0, 0), (4.10, 0), (4.90, 7), (5.80, 5), (6.70, 0), (end, 0))
    gaze = curve((0, 0), (0.30, 0), (0.55, 1), (3.10, 1), (3.60, 0), (4.20, 0), (4.60, 1), (6.00, 1), (6.30, 0), (end, 0))
    lids = curve((0, 0), (0.50, 0), (0.90, 0.9), (1.40, 0.3), (1.80, 1), (3.10, 0.9), (3.70, 0), (end, 0))
    smile = curve((0, 0), (4.40, 0), (5.10, 0.7), (6.00, 0.8), (6.80, 0), (end, 0))
    pat = curve((0, 0), (4.95, 0), (5.10, 1), (5.25, 0), (5.40, 1), (5.55, 0), (end, 0))

    def score(now):
        low = float(down(now))
        # Every blow goes through her.
        jolt = sum(math.exp(-((now - at - 0.32) / 0.09) ** 2) for at in BLOWS)
        body = dict(sink=-0.065 * low, back=-0.075 * low, fold=22 * low + 1.2 * jolt, chest=8 * low, nod=nod(now) + 1.5 * jolt,
                    shrug=9 * strain(now) + 1.0 * jolt, strain=strain(now), breath=4.5 * air(now), tilt=tilt(now), jaw=puff(now),
                    gaze=gaze(now), lids=lids(now), smile=smile(now))
        return body, {'L': Hand(lay['L'](now), (0.060, 1.050), (0.92, -0.30), 0.040, apart=APART['many']),
                      'R': Hand(lay['R'](now), (-0.064, 1.135), (0.92, -0.08), 0.040 + 0.018 * pat(now), apart=APART['many'])}, {}

    return perform(rig, stance, end, belly, score) + ([(0.40, 'voe_baby_idle_labor_groan')],)


def waves(rig, stance, belly):
    """Mermaids: a swell runs from side to side under her skin, and she rocks along with it."""
    end = 8.6
    lay = {'L': curve((0, 0), (0.50, 0), (1.50, 1), (7.20, 1), (8.30, 0), (end, 0)),
           'R': curve((0, 0), (0.70, 0), (1.70, 1), (7.00, 1), (8.10, 0), (end, 0))}
    rock = curve((0, 0), (0.80, 0), (2.20, 1), (6.00, 1), (7.60, 0), (end, 0))
    settle = curve((0, 0), (0.50, 0), (1.80, 1), (6.80, 1), (8.10, 0), (end, 0))
    nod = curve((0, 0), (0.35, 0), (1.20, 17), (2.60, 12), (4.80, 3), (6.40, 12), (7.80, 0), (end, 0))
    gaze = curve((0, 0), (0.40, 0), (0.70, 1), (6.90, 1), (7.30, 0), (end, 0))
    lids = curve((0, 0), (2.40, 0), (3.10, 1), (5.70, 1), (6.30, 0), (end, 0))
    smile = curve((0, 0), (1.60, 0), (2.90, 0.7), (6.20, 0.9), (7.40, 0.7), (8.40, 0), (end, 0))

    def score(now):
        # The stir takes 2.2 seconds there and back, and she lags a little behind.
        tide, set_ = float(rock(now)) * math.cos(2 * math.pi * (now - 0.45) / 2.2), float(settle(now))
        body = dict(left=0.022 * tide, tilt=-6 * tide, look=3 * tide, sink=-0.012 * set_, back=-0.012 * set_, fold=3 * set_,
                    nod=nod(now), breath=1.5 * set_ * math.sin(2 * math.pi * now / 4.4), gaze=gaze(now), lids=lids(now), smile=smile(now))
        lift = 0.006 * tide
        return body, {'L': Hand(lay['L'](now), (0.078, 1.085 + lift), (0.90, -0.28), 0.026, apart=APART['soothe']),
                      'R': Hand(lay['R'](now), (-0.078, 1.085 - lift), (0.90, -0.28), 0.026, apart=APART['soothe'])}, {}

    return perform(rig, stance, end, belly, score) + ([],)


def spark(rig, stance, belly):
    """Spellcasters: she gets a shock from her own belly, shakes her hand, and touches it again with great care."""
    end = 7.6
    lay = curve((0, 0), (0.20, 0), (1.00, 1), (6.30, 1), (7.30, 0), (end, 0))
    # On her belly, away from it in a flash, and back in two tries.
    free = curve((0, 0), (1.32, 0), (1.62, 1), (3.10, 1), (4.10, 0), (end, 0))
    off = curve((0, 0), (3.10, 0), (3.90, 0.085), (4.20, 0.050), (4.35, 0), (4.55, 0.055), (4.85, 0.050), (5.25, 0), (end, 0))
    shake = curve((0, 0), (1.70, 0), (1.90, 1), (2.40, 0.8), (2.80, 0), (end, 0))
    scare = curve((0, 0), (1.30, 0), (1.45, 1), (1.80, 0.6), (2.60, 0.1), (4.25, 0.1), (4.40, 0.4), (4.90, 0), (end, 0))
    shrug = curve((0, 0), (1.30, 0), (1.48, 12), (2.10, 4), (3.10, 2), (4.30, 7), (5.30, 1), (6.00, 0), (end, 0))
    fold = curve((0, 0), (0.20, 0), (1.10, 4), (1.32, 4), (1.60, -5), (2.40, 0), (3.40, 5), (5.60, 6), (7.00, 0), (end, 0))
    nod = curve((0, 0), (0.20, 0), (1.00, 17), (1.32, 17), (1.55, -3), (2.10, 8), (3.00, 9), (3.80, 19), (5.80, 18), (7.00, 0), (end, 0))
    look = curve((0, 0), (0.20, 0), (1.00, -5), (1.32, -5), (1.90, -12), (2.90, -12), (3.80, -5), (6.00, -4), (7.00, 0), (end, 0))
    tilt = curve((0, 0), (2.60, 0), (3.60, -6), (5.20, -7), (6.20, 3), (7.20, 0), (end, 0))
    gaze = curve((0, 0), (0.30, 0), (0.60, 1), (6.00, 1), (6.40, 0), (end, 0))
    lids = curve((0, 0), (1.32, 0), (1.42, 1), (1.60, 0), (2.60, 0), (2.70, 1), (2.82, 0), (4.22, 0), (4.34, 0.8), (4.60, 0), (end, 0))
    smile = curve((0, 0), (4.90, 0), (5.70, 1), (6.60, 0.9), (7.40, 0), (end, 0))

    def score(now):
        turned = float(look(now))
        body = dict(fold=fold(now), chest=0.4 * fold(now), nod=nod(now), look=turned, tilt=tilt(now), shrug=shrug(now),
                    fright=0.8 * scare(now), smile=smile(now), gaze=gaze(now), aside=turned / 12 * gaze(now), lids=lids(now))
        waving = float(shake(now)) * math.sin(2 * math.pi * 3.4 * (now - 1.7))
        where = np.array([-0.150 + 0.010 * waving, 1.300, 0.300])
        # At last the palm lies down and stays.
        return body, {'R': Hand(lay(now), (-0.040, 1.125), (0.94, -0.10), 0.024 + off(now), apart=APART['soothe'], free=free(now),
                                air=(where, (0.35 + 0.35 * waving, 0.80, 0.45), (0.55, -0.45, 0.70 - 0.2 * waving))),
                      'L': Hand(0, (0, 1.1))}, {}

    return perform(rig, stance, end, belly, score) + ([(1.32, 'voe_react_2surprised')],)


def flutter(rig, stance, belly):
    """Fairies: something like wings beats in there. It tickles, and she squirms and laughs."""
    end = 6.0
    lay = {'L': curve((0, 0), (0.30, 0), (1.00, 1), (4.70, 1), (5.70, 0), (end, 0)),
           'R': curve((0, 0), (0.40, 0), (1.15, 1), (4.60, 1), (5.60, 0), (end, 0))}
    tickle = curve((0, 0), (0.20, 0), (0.70, 1), (1.60, 0.5), (2.10, 1), (3.40, 0.9), (4.40, 0), (end, 0))
    fold = curve((0, 0), (0.20, 0), (0.90, 9), (1.70, 5), (2.40, 12), (3.40, 8), (4.60, 0), (end, 0))
    nod = curve((0, 0), (0.20, 0), (0.80, 15), (1.60, 6), (2.30, 17), (3.30, 4), (4.20, 13), (5.30, 0), (end, 0))
    laugh = curve((0, 0), (0.60, 0), (0.90, 5), (1.20, 2), (1.50, 5), (1.90, 2), (2.30, 7), (2.65, 3), (3.00, 7), (3.40, 3), (4.00, 0), (end, 0))
    smile = curve((0, 0), (0.40, 0), (0.90, 1.2), (3.60, 1.4), (4.80, 1), (5.80, 0), (end, 0))
    gaze = curve((0, 0), (0.30, 0), (0.55, 1), (4.60, 1), (4.90, 0), (end, 0))
    lids = curve((0, 0), (0.70, 0), (1.00, 0.8), (1.50, 0.2), (2.20, 1), (3.20, 0.9), (3.70, 0), (end, 0))

    def score(now):
        itch = float(tickle(now))
        twist = itch * math.sin(2 * math.pi * now / 1.15)
        body = dict(left=0.020 * twist, look=7 * twist, tilt=-6 * twist, sink=-0.022 * itch, back=-0.016 * itch, fold=fold(now),
                    chest=0.5 * fold(now), nod=nod(now), shrug=7 * itch, jaw=laugh(now), smile=smile(now), gaze=gaze(now), lids=lids(now))
        return body, {'L': Hand(lay['L'](now), (0.074, 1.080), (0.90, -0.28), 0.030, apart=APART['many']),
                      'R': Hand(lay['R'](now), (-0.050, 1.145), (0.93, -0.08), 0.030, apart=APART['many'])}, {}

    return perform(rig, stance, end, belly, score) + ([],)


def hush(rig, stance, belly):
    """Aliens: she freezes as if somebody had spoken. Slowly a hand finds her belly, and the answer comes in there."""
    end = 9.0
    lay = curve((0, 0), (2.30, 0), (4.10, 1), (7.70, 1), (8.70, 0), (end, 0))
    alert = curve((0, 0), (0.20, 0), (0.50, 1), (2.60, 1), (4.20, 0.2), (5.20, 0), (end, 0))
    nod = curve((0, 0), (0.20, 0), (0.50, -7), (2.50, -7), (4.10, 10), (5.00, 14), (7.40, 13), (8.40, 0), (end, 0))
    tilt = curve((0, 0), (0.90, 0), (1.90, 11), (3.40, 11), (4.60, 5), (6.00, 8), (7.40, 5), (8.50, 0), (end, 0))
    look = curve((0, 0), (0.20, 0), (0.55, -8), (2.50, -8), (4.00, 4), (7.40, 4), (8.40, 0), (end, 0))
    aside = curve((0, 0), (0.30, 0), (0.45, -1), (1.40, -1), (1.60, 0.9), (2.40, 0.9), (2.70, 0), (end, 0))
    gaze = curve((0, 0), (2.70, 0), (3.20, 1), (7.50, 1), (7.90, 0), (end, 0))
    lids = curve((0, 0), (2.60, 0), (2.72, 1), (2.90, 0), (5.10, 0), (5.60, 0.9), (6.90, 0.8), (7.30, 0), (end, 0))
    air = curve((0, 0), (0.20, 0), (0.50, 0.6), (2.60, 0.6), (3.60, -0.3), (5.00, 0.6), (6.60, 0), (end, 0))
    smile = curve((0, 0), (4.70, 0), (5.80, 0.8), (7.60, 1), (8.80, 0), (end, 0))

    def score(now):
        body = dict(sink=0.004 * alert(now), fold=-2 * alert(now) + 0.25 * max(nod(now), 0), nod=nod(now), tilt=tilt(now), look=look(now),
                    breath=3 * air(now), fright=0.35 * alert(now), gaze=gaze(now), aside=aside(now), lids=lids(now), smile=smile(now))
        return body, {'L': Hand(lay(now), (0.040, 1.120), (0.94, -0.10), 0.024, apart=APART['soothe']),
                      'R': Hand(0, (0, 1.1))}, {}

    return perform(rig, stance, end, belly, score) + ([],)


def stand(rig, stance, belly):
    """Nothing: she just breathes, over and over."""
    end = 4.0
    return perform(rig, stance, end, belly, lambda now: (
        dict(breath=1.2 - 1.2 * math.cos(2 * math.pi * now / end)), {side: Hand(0, (0, 1.1)) for side in 'LR'}, {})) + ([],)


def _quiet(performance):
    """The same without the babies' part in it."""
    poses, hands, bulges, sounds = performance
    return poses, hands, {bone: [rows[0]] * len(rows) for bone, rows in bulges.items()}, sounds


MOVES = {'startle': startle, 'touch_l': lambda *who: touch(*who, 1), 'touch_r': lambda *who: touch(*who, -1), 'hug': hug,
         'soothe': lambda *who: _quiet(soothe(*who)), 'nudge': nudge, 'contraction': contraction, 'pang': pang,
         'drain': drain, 'barrage': barrage, 'waves': waves, 'spark': spark, 'flutter': flutter, 'hush': hush}


def perform_one(name, rig, stance):
    """What clip_writer needs for one gesture."""
    return MOVES[name](rig, stance, Belly())
