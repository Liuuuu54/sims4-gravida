"""The adult skeleton: reading clips into poses and working out where every bone ends up."""
import struct

import numpy as np

from codec import PLACES, TURNS, unpack
from rig import parse
from gravida.ids import fnv32  # found through bones


def mul(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a, float), -1, 0)
    bx, by, bz, bw = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def inv(q):
    return np.asarray(q, float) * (-1, -1, -1, 1)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def turn(q, v):
    v = np.asarray(v, float)
    return mul(mul(q, np.concatenate([v, np.zeros(v.shape[:-1] + (1,))], -1)), inv(q))[..., :3]


def about(axis, degrees):
    half = np.radians(degrees) / 2
    return np.append(unit(axis) * np.sin(half), np.cos(half))


def between(a, b):
    """The shortest turn that takes direction a to direction b."""
    a, b = unit(a), unit(b)
    return unit(np.append(np.cross(a, b), 1.0 + a @ b))


class Rig:
    def __init__(self, data):
        bones, _ = parse(data)
        self.names = [b['name'] for b in bones]
        self.parent = {b['name']: self.names[b['parent']] if b['parent'] >= 0 else None
                       for b in bones}
        self.place = {b['name']: np.array(b['floats'][:3]) for b in bones}
        self.rot = {b['name']: np.array(b['floats'][3:7]) for b in bones}
        self.by_hash = {fnv32(n): n for n in self.names}

    def rest(self):
        return dict(self.place), dict(self.rot)

    def world(self, place, rot, bone):
        """Position and rotation of a bone in model space."""
        chain = []
        while bone is not None:
            chain.append(bone)
            bone = self.parent[bone]
        p, q = np.zeros(3), np.array([0, 0, 0, 1.0])
        for b in reversed(chain):
            p, q = p + turn(q, place[b]), unit(mul(q, rot[b]))
        return p, q


def channels(clip):
    s3 = clip[clip.index(b'_pilC3S_'):]
    count, _, start = struct.unpack_from('<III', s3, 24)
    for i in range(count):
        at, target, offset, scale, frames, kind, use = struct.unpack_from('<IIffHBB', s3, start + 20 * i)
        if kind in (PLACES, TURNS) and frames:
            rows = unpack(s3, at, kind, offset, scale, frames)
        else:
            rows = [(0, offset)] if not frames else None
        yield target, kind, use, rows


def sample(rows, tick):
    ticks = [t for t, _ in rows]
    i = np.searchsorted(ticks, tick)
    if i == 0 or i == len(ticks):
        return np.array(rows[min(i, len(ticks) - 1)][1], float)
    (t0, a), (t1, b) = rows[i - 1], rows[i]
    a, b = np.array(a, float), np.array(b, float)
    if len(a) == 4 and a @ b < 0:
        b = -b
    v = a + (b - a) * (tick - t0) / (t1 - t0)
    return unit(v) if len(a) == 4 else v


def pose(rig, clip, tick):
    """Local place and rotation of every bone at a tick, and the hand and foot targets."""
    place, rot = rig.rest()
    aims = {}
    for target, kind, use, rows in channels(clip):
        bone = rig.by_hash.get(target)
        if bone is None or not rows or kind not in (PLACES, TURNS):
            continue
        if use == 1:
            place[bone] = sample(rows, tick)
        elif use == 2:
            rot[bone] = sample(rows, tick)
        elif use >= 25:
            aims[bone, (use - 25) // 2, 'rot' if use % 2 == 0 else 'place'] = sample(rows, tick)
    return place, rot, aims
