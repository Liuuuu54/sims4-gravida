"""A pregnant Sim runs with her hands under the belly.

Legs, feet and speed are those of the game's own jog; the arms, the back and the bounce are ours.
"""
import re
import struct

import numpy as np

import clip_writer
import walk
from bones import BONES, CLIP, CLIP_HEADER
from choreography import Actor, on_belly, Belly
from clips import STANCE
from formats import find_resource, fnv64
from gravida.ids import fnv32
from skeleton import about, inv, mul, pose, turn, unit

SEXES = {'female': 'gravi{}', 'male': 'grv{}'}  # and what we call them, just as long
STEPS = ['a_loco_jog_{{}}_{}Foot{}_x'.format(side, pace) for side in 'LR' for pace in ('', '_short')]
FRONT = (0, 1, 0)  # of an arm bone
ASIDE = 6  # degrees a free arm is held out


class Hold:
    """How she runs in one third of the pregnancy.

    hands: the ones that hold the belly, and where. swing: how much a free arm still swings.
    calm: the share of the up and down that goes. lean: degrees back. still: how little the back
    twists. shown: how much of the bounce of the belly shows."""

    def __init__(self, hands, swing, calm, lean, still, shown):
        self.hands, self.swing, self.calm, self.lean, self.still, self.shown = hands, swing, calm, lean, still, shown


HOLDS = {2: Hold({'L': (0.030, 1.040)}, 0.55, 0.12, 2.0, 0.35, 0.12),
         3: Hold({'L': (0.062, 1.040), 'R': (-0.062, 1.040)}, 0.0, 0.32, 5.0, 0.6, 0.16)}


def _towards(q, goal, share):
    goal = np.where(q @ goal < 0, -goal, goal)
    return unit(q + (goal - q) * share)


def _middle(rows):
    rows = np.array(rows)
    return unit(np.where((rows @ rows[0])[:, None] < 0, -rows, rows).mean(0))


class Runner:
    """Both steps of one jog, held in one way."""

    def __init__(self, rig, stance, steps, hold):
        self.rig, self.stance, self.hold = rig, stance, hold
        self.steps = {side: [pose(rig, clip, tick)[:2] for tick in range(walk.length(clip))] for side, clip in steps.items()}
        every = [p for poses in self.steps.values() for p in poses[:-1]]
        self.middle = {bone: _middle([rot[bone] for _, rot in every]) for bone in rig.names}
        heights = [place['b__ROOT_bind__'][1] for place, _ in every]
        self.low = min(heights)

    def poses(self, side):
        return [self._frame(*frame) for frame in self.steps[side]]

    def _frame(self, place, rot):
        hold, rig = self.hold, self.rig
        a = Actor(rig, self.stance)
        a.place, a.rot = {k: v.copy() for k, v in place.items()}, {k: v.copy() for k, v in rot.items()}
        a.feet = {s: rig.world(place, rot, 'b__{}_Foot__'.format(s)) for s in 'LR'}
        root = a.place['b__ROOT_bind__']
        root[1] -= hold.calm * (root[1] - self.low)
        for bone in ('b__Spine0__', 'b__Spine1__', 'b__Spine2__'):
            a.rot[bone] = _towards(a.rot[bone], self.middle[bone], hold.still)
        a.bend('Spine0', -0.5 * hold.lean)
        a.bend('Spine1', -0.5 * hold.lean)
        a.bend('Neck', 0.6 * hold.lean)  # she still looks where she goes
        a.stand()
        belly, rest = Belly(), rig.world(*self.stance, 'b__Pelvis__')
        for side in 'LR':
            sign, name = 1 if side == 'L' else -1, 'b__{}_{}__'.format
            if side in hold.hands:
                a.rot[name(side, 'Clavicle')] = self.stance[1][name(side, 'Clavicle')].copy()
                wrist, facing = on_belly(a, belly, rest, side, hold.hands[side], (0.90, -0.38), 0.022)
                a.reach(side, wrist, facing, np.array([sign, 0.0, -0.55]))
                a.fingers(side, 0.0, 12, 3)
            else:
                for bone in ('Clavicle', 'UpperArm', 'Forearm', 'Hand'):
                    full = name(side, bone)
                    a.rot[full] = _towards(a.rot[full], self.middle[full], 1 - hold.swing)
                # Out of the way of her sides, which are wider now.
                full = name(side, 'UpperArm')
                q = a.world(rig.parent[full])[1]
                a.rot[full] = mul(inv(q), mul(about((0, 0, 1), sign * ASIDE), mul(q, a.rot[full])))
                # The game bends the arm towards this point.
                elbow, q = a.world(name(side, 'Forearm'))
                p, q0 = a.world(rig.parent[name(side, 'ArmExportPole')])
                a.place[name(side, 'ArmExportPole')] = turn(inv(q0), elbow - turn(q, FRONT) - p)
        return a.place, a.rot

    def bounce(self, poses):
        return walk.lag(np.array([self.rig.world(*p, 'b__Pelvis__')[0] for p in poses]), self.hold.shown)

    def firm(self, count):
        return {hand: np.full(count, float(hand[3] in self.hold.hands)) for hand in clip_writer.HANDS}


def runner(game, rig, level, sex='female', pace=''):
    """A Runner with the game's own clips."""
    stance = pose(rig, find_resource(game, CLIP, fnv64(STANCE))[0], 0)[:2]
    steps = {side: find_resource(game, CLIP, fnv64('a_loco_jog_{}_{}Foot{}_x'.format(sex, side, pace)))[0] for side in 'LR'}
    return Runner(rig, stance, steps, HOLDS[level]), steps


def build(game, rig, levels=HOLDS):
    """A jog for each level: the way of moving, its steps and their clips."""
    builders = ['jog_human_adult_{}_cycle_{}'.format(sex, side) for sex in SEXES for side in 'lr']
    keys = ({(walk.WALKSTYLE, number('Jog')) for number in (fnv32, fnv64)} | {(walk.BUILDER, fnv64(name)) for name in builders}
            | {(CLIP_HEADER, fnv64(step.format(sex))) for step in STEPS for sex in SEXES})
    found, resources = walk._simulation(game, keys), {}
    for level in levels:
        ours = 'JogGravida{}'.format(level)

        def renamed(data):
            for sex, short in SEXES.items():
                data = data.replace(b'a_loco_jog_' + sex.encode(), b'a_loco_jog_' + short.format(level).encode())
            data = data.replace(b'jog_human_adult', ours.lower().encode() + b'_human_adult').replace(b'name="Jog"', b'name="%s"' % ours.encode())
            # Only what is ours gets new keys: its own, and those of the steps for adults.
            return re.sub(rb'(name="%s\w*" (?:asset_)?(?:name_)?key=")([0-9a-f]{8})' % ours.encode(),
                          lambda m: m.group(1) + b'%08x' % (int(m.group(2), 16) ^ level << 4), data, flags=re.I)
        for number in (fnv32, fnv64):
            resources[walk.WALKSTYLE, 0, number(ours)] = renamed(found[walk.WALKSTYLE, number('Jog')])
        for name in builders:
            resources[walk.BUILDER, 0, fnv64(name.replace('jog', ours.lower(), 1))] = renamed(found[walk.BUILDER, fnv64(name)])
        for sex, short in SEXES.items():
            for pace in ('', '_short'):
                one, steps = runner(game, rig, level, sex, pace)
                for side, clip in steps.items():
                    old = 'a_loco_jog_{}_{}Foot{}_x'.format(sex, side, pace)
                    name = old.replace(sex, short.format(level))
                    poses = one.poses(side)
                    resources[CLIP, 0, fnv64(name)], resources[CLIP_HEADER, 0, fnv64(name)] = clip_writer.rewrite(
                        rig, clip, found[CLIP_HEADER, fnv64(old)], old, name, poses, one.firm(len(poses)), one.bounce(poses))
    return resources
