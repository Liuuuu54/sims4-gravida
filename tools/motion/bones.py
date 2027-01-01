"""The eight belly bones, and the kinds of resources the movement tools read and write."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'morph'), os.path.join(HERE, '..', '..', 'src')]

from gravida.ids import fnv32  # noqa: E402

RIG, GEOMETRY, CASPART = 0x8EAF13DE, 0x015A1849, 0x034AEECB
CLIP, CLIP_HEADER = 0x6B20C4F3, 0xBC4A5044
HUMAN_RIG = 0xD057FCC534C1BCBB
# Where each parent sits, and its axes in the world: left, up, front.
PARENTS = {'b__Spine0__': 1.1292, 'b__Pelvis__': 1.1232}
# All of them hang from the hips. The hips and the spine turn against each other as soon as she bends,
# so a belly that is shared out between them is squeezed flat.
# key: (name, parent, the bone on the other side, left, up, front)
BONES = {
    'UL': ('b__FM_UL__', 'b__Pelvis__', 'UR', 0.072, 1.225, 0.088),
    'UC': ('b__FM_UC__', 'b__Pelvis__', 'UC', 0.000, 1.232, 0.098),
    'UR': ('b__FM_UR__', 'b__Pelvis__', 'UL', -0.072, 1.225, 0.088),
    'ML': ('b__FM_ML__', 'b__Pelvis__', 'MR', 0.084, 1.140, 0.088),
    'MC': ('b__FM_MC__', 'b__Pelvis__', 'MC', 0.000, 1.140, 0.105),
    'MR': ('b__FM_MR__', 'b__Pelvis__', 'ML', -0.084, 1.140, 0.088),
    'LL': ('b__FM_LL__', 'b__Pelvis__', 'LR', 0.064, 1.050, 0.086),
    'LR': ('b__FM_LR__', 'b__Pelvis__', 'LL', -0.064, 1.050, 0.086),
}
# What hands hold on to in front of her belly. They hung from the spine; now they go with the belly, on a
# bone that turns like the spine did, because clothes tell the game in those directions where to put them.
HOLD, OLD = 'b__FM_Hold__', 'b__FM_Old_{}__'
HELD = tuple('b__{}_{}Target_slot'.format(side, spot) for side in 'LR' for spot in ('Belly', 'frontBelly'))
# The places on her legs whose numbers the belly bones take in the skeleton.
LENT = {key: 'b__{}_{}Target_slot'.format(side, spot) for key, side, spot in (
    ('UL', 'L', 'frontCalf'), ('UR', 'R', 'frontCalf'), ('ML', 'L', 'inCalf'), ('MR', 'R', 'inCalf'),
    ('LL', 'L', 'outThigh'), ('LR', 'R', 'outThigh'), ('UC', 'L', 'ThighFront'), ('MC', 'R', 'ThighFront'))}
HASHES = {key: fnv32(bone[0]) for key, bone in BONES.items()}


def in_parent(parent, left, up, front):
    """A movement in the world, seen from the bone's parent."""
    return (up, front, left) if parent == 'b__Spine0__' else (-up, front, -left)


def rest(key):
    """Where a belly bone sits within its parent."""
    _, parent, _, left, up, front = BONES[key]
    return in_parent(parent, left, up - PARENTS[parent], front)
