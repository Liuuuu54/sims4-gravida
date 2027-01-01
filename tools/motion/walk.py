"""Let the belly give a little with every step.

The game has no soft bodies, so this works out how a heavy, firm belly lags behind the hips and adds
that to the game's own pregnant walk. Each of its clips is one step, over and over.
"""
import glob
import math
import os
import re
import struct

import numpy as np

from bones import BONES, CLIP, CLIP_HEADER, in_parent, rest
from codec import PLACES, pack_places
from formats import find_resource, fnv64, package_entries, read_entry
from gravida.ids import fnv32
from skeleton import pose

CLIPS = ['a_loco_walk_pregnant_{}Foot_{}_x'.format(side, pace) for side in 'LR' for pace in ('short', 'medium', 'long')]
FPS = 30
# How often a second the belly would swing by itself, and how fast that dies down.
SWING, DAMPING = 4.5, 0.45
KNOCK = 7.0
# How much of it shows in each third of the pregnancy. src/gravida/gait.py picks the walk.
SHOWN = {3: 0.5}
WALKSTYLE, BUILDER = 0x27C01D95, 0x053A3E7B
PARENT_KEY = b'c80f7cf2'  # the ordinary walk, which ours falls back on as well
# The top of the belly hangs from the ribs and moves less.
SHARE = {'U': 0.5, 'M': 1.0, 'L': 0.9}


def give(path, mirrored=False, shown=SHOWN[3]):
    """How far the belly lags behind a movement that repeats, or that goes the other way every second time.

    The last row of the path is the first of the next round."""
    path = np.asarray(path, float)[:-1]
    path = np.concatenate([path, -path]) if mirrored else path - path.mean()
    often = np.fft.rfftfreq(len(path), 1 / FPS)
    speed = 2 * math.pi * often
    own = 2 * math.pi * SWING
    answer = speed ** 2 / (own ** 2 - speed ** 2 + 2j * DAMPING * own * speed)
    # Flesh swallows the hard knock of the heel.
    found = np.fft.irfft(np.fft.rfft(path) * answer / (1 + (often / KNOCK) ** 2), len(path))
    count = len(path) // 2 if mirrored else len(path)
    return shown * np.concatenate([found, found[:1]])[:count + 1]


def length(clip):
    """The number of frames; the last one is the first of the next step."""
    return struct.unpack_from('<H', clip, clip.index(b'_pilC3S_') + 20)[0]


def bounce(rig, clip, shown=SHOWN[3]):
    """{belly bone: its place in every frame} for one step."""
    return lag(np.array([rig.world(*pose(rig, clip, tick)[:2], 'b__Pelvis__')[0] for tick in range(length(clip))]), shown)


def lag(hips, shown):
    """The same for any way of the hips."""
    up, side = give(hips[:, 1], False, shown), give(hips[:, 0], True, shown)
    return {name: np.array([np.add(rest(key), in_parent(parent, SHARE[key[0]] * x, SHARE[key[0]] * y, 0))
                            for x, y in zip(side, up)])
            for key, (name, parent, *_) in BONES.items()}


def add_tracks(clip, moves):
    """The same clip with places for more bones."""
    codec = clip.index(b'_pilC3S_')
    head, blob = clip[:codec - 4], clip[codec:]
    count, zero, base, floats, names, text = struct.unpack_from('<6I', blob, 24)
    end = base + 20 * count
    wider = 20 * len(moves)
    table = b''
    for i in range(count):
        at, *others = struct.unpack_from('<IIffHBB', blob, base + 20 * i)
        table += struct.pack('<IIffHBB', at + wider, *others)
    frames = blob[end:]
    frames += b'\0' * (-(end + wider + len(frames)) % 4)
    for bone, rows in moves.items():
        offset, scale, data = pack_places([(tick, tuple(row)) for tick, row in enumerate(rows)])
        table += struct.pack('<IIffHBB', end + wider + len(frames), fnv32(bone), offset, scale, len(rows), PLACES, 1)
        frames += data
    start = blob[:24] + struct.pack('<6I', count + len(moves), zero, base, floats + wider, names + wider, text + wider)
    blob = start + blob[48:base] + table + frames
    return head + struct.pack('<I', len(blob)) + blob


def _simulation(game, wanted):
    """{resource: data} from the packages the game itself runs on, patches first."""
    found = {}
    for kind in ('Delta', 'Full'):
        for path in sorted(glob.glob(os.path.join(game, 'Data', 'Simulation', 'Simulation{}Build*.package'.format(kind)))):
            with open(path, 'rb') as handle:
                for entry in [e for e in package_entries(handle) if (e[0], e[2]) in wanted and e[4]]:
                    found.setdefault((entry[0], entry[2]), read_entry(handle, entry))
    missing = wanted - set(found)
    if missing:
        raise SystemExit('The game no longer has these ways to walk: {}'.format(sorted(missing)))
    return found


def _renamed(data, level):
    """The same resource under our name, which is just as long, so that nothing in it moves."""
    ours = 'gravida{}'.format(level)
    for old, new in (('pregnant', ours), ('Pregnant', ours.capitalize())):
        data = data.replace(old.encode(), new.encode())
    return data


def _fresh_keys(data, level):
    """The editor's names for the files; two files must not share one."""
    return re.sub(rb'[0-9a-f]{8}(?=-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}@RWS)',
                  lambda m: m.group() if m.group() == PARENT_KEY else b'%08x' % (int(m.group(), 16) ^ level), data)


def build(game, rig, shown=SHOWN):
    """A copy of the pregnant walk for each level, {level: how much of the bounce shows}."""
    old, builders = 'WalkPregnant', ['walkpregnant_human_adult_female_cycle_' + side for side in 'lr']
    # The game looks a walk up by its short number, the editor by the long one.
    keys = ({(WALKSTYLE, fnv32(old)), (WALKSTYLE, fnv64(old))} | {(BUILDER, fnv64(name)) for name in builders}
            | {(CLIP_HEADER, fnv64(name)) for name in CLIPS})
    found, resources = _simulation(game, keys), {}
    clips = {name: find_resource(game, CLIP, fnv64(name))[0] for name in CLIPS}
    for level, much in shown.items():
        ours = 'gravida{}'.format(level)
        for number in (fnv32, fnv64):
            data = found[WALKSTYLE, number(old)]
            resources[WALKSTYLE, 0, number('Walk' + ours)] = _fresh_keys(_renamed(data, level), level)
        for name in builders:
            data = found[BUILDER, fnv64(name)].replace(b'walkpregnant', b'walk' + ours.encode())
            resources[BUILDER, 0, fnv64(name.replace('pregnant', ours))] = _fresh_keys(_renamed(data, level), level)
        for name, clip in clips.items():
            number = fnv64(name.replace('pregnant', ours))
            resources[CLIP, 0, number] = _renamed(add_tracks(clip, bounce(rig, clip, much)), level)
            resources[CLIP_HEADER, 0, number] = _renamed(found[CLIP_HEADER, fnv64(name)], level)
    return resources
