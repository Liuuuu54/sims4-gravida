"""Belly weights that depend on position alone, so every layer of clothing moves as one."""
import numpy as np

from bones import BONES, HASHES

KEYS = list(BONES)
BONE_HASHES = list(HASHES.values())
# Where each row of bones takes hold.
ROWS = {'U': 0.0, 'M': 0.020, 'L': 0.020}
POINTS = np.array([(x, y + ROWS[key[0]]) for key, (*_, x, y, _) in BONES.items()])
TRIANGLES = np.array([[KEYS.index(k) for k in t.split()] for t in (
    'UL UC ML', 'UC MC ML', 'UC UR MR', 'UC MR MC', 'ML MC LL', 'MC LR LL', 'MC MR LR')])
HULL = [KEYS.index(k) for k in 'UL UC UR MR LR LL ML'.split()]
SHARE = 0.85
WIDE = 0.080  # metres; how far around a baby the belly gives way
OUT, ASIDE, RISE = 0.026, 0.12, 0.10


def bulge(left, height, push=1.0, wide=WIDE):
    """{belly bone: movement in the world} for a baby that pushes from inside at one point.

    The bones around it move too, each away from the middle of the belly, so the outline stays round."""
    found = {}
    for key, (x, y) in zip(KEYS, POINTS):
        near = np.exp(-0.5 * ((x - left) ** 2 + (y - height) ** 2) / wide ** 2)
        found[key] = np.array([ASIDE * x, RISE * (y - 1.13), OUT]) * near * push
    return found


def smoothstep(low, high, x):
    t = np.clip((x - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _coordinates(points, triangle):
    a, b, c = POINTS[triangle]
    solved = np.linalg.solve(np.array([a - c, b - c]).T, (points - c).T).T
    return np.column_stack([solved, 1.0 - solved.sum(axis=1)])


def _into_hull(points):
    """Move points outside the ring of bones to the nearest spot on it."""
    inside = np.zeros(len(points), bool)
    for triangle in TRIANGLES:
        inside |= (_coordinates(points, triangle) >= -1e-9).all(axis=1)
    best, where = np.full(len(points), np.inf), points.copy()
    for i, j in zip(HULL, HULL[1:] + HULL[:1]):
        a, along = POINTS[i], POINTS[j] - POINTS[i]
        t = np.clip((points - a) @ along / (along @ along), 0.0, 1.0)
        spot = a + t[:, None] * along
        far = ((points - spot) ** 2).sum(axis=1)
        nearer = far < best
        best[nearer], where[nearer] = far[nearer], spot[nearer]
    where[inside] = points[inside]
    return where


def whole(pos):
    """How much of what the hips and the spine hold at each position goes to the hips alone, 0 to 1."""
    _, y, z = pos.T
    return smoothstep(-0.03, 0.03, z) * smoothstep(0.955, 1.04, y) * (1.0 - smoothstep(1.24, 1.31, y))


def weights(pos):
    """Share of each of the 8 belly bones per position; at most three are above zero."""
    x, y, z = pos.T
    gate = (SHARE * smoothstep(0.005, 0.060, z)
            * (1.0 - smoothstep(0.080, 0.160, np.abs(x)))
            * smoothstep(0.955, 1.040, y) * (1.0 - smoothstep(1.235, 1.295, y)))
    spots = _into_hull(np.column_stack([x, y]))
    result, best = np.zeros((len(pos), len(KEYS))), np.full(len(pos), -np.inf)
    for triangle in TRIANGLES:
        shares = _coordinates(spots, triangle)
        better = shares.min(axis=1) > best + 1e-9
        best[better] = shares.min(axis=1)[better]
        round_top = smoothstep(0.0, 1.0, shares)
        round_top /= round_top.sum(axis=1, keepdims=True)
        result[better] = 0.0
        result[np.ix_(better, triangle)] = round_top[better]
    return result * gate[:, None]
