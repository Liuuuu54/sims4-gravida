"""Measure how jerky the arms of every gesture are, before anything is packed.

A hanging arm is almost straight, so small errors at the wrist throw the elbow about, which
looks like trembling. The game's own clips stay below 17 millimetres.

A hand that lies on the belly must not shake with every kick either.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import os

import numpy as np

import clips
from choreography import soften

LIMIT = 0.017
SHAKE, SLOW = 0.003, 0.1
SPIN = 30  # degrees in one frame; more is a flip, not a movement


def jerk(rig, poses, bone):
    path = np.array([rig.world(place, rot, bone)[0] for place, rot in poses])
    size = np.linalg.norm(np.diff(path, 3, axis=0), axis=1)
    return size.max(), int(size.argmax())


def spin(rig, poses):
    """The furthest that a part of the arms turns from one frame to the next."""
    most = 0.0
    for bone in ('UpperArm', 'ShoulderTwist', 'Forearm', 'ForearmTwist', 'Hand'):
        for side in 'LR':
            turns = np.array([rig.world(place, rot, 'b__{}_{}__'.format(side, bone))[1] for place, rot in poses])
            same = np.abs((turns[1:] * turns[:-1]).sum(1)).clip(0, 1)
            most = max(most, 2 * np.degrees(np.arccos(same)).max())
    return most


def shake(rig, poses, bone, held):
    """How far a hand strays, on average, from its own softened path while it lies on the belly."""
    path = np.array([rig.world(place, rot, bone)[0] for place, rot in poses])
    strays = np.linalg.norm(path - soften(path, SLOW), axis=1)
    # Coming and going is quick, so leave out the third of a second next to it.
    held = np.convolve(held, np.ones(21), 'same') > 20.5
    return np.sqrt((strays[held] ** 2).mean()) if held.any() else 0.0


def measure(rig, performance):
    poses, weight = performance
    found = {bone: jerk(rig, poses, 'b__{}__'.format(bone)) for bone in ('L_Forearm', 'R_Forearm', 'L_Hand', 'R_Hand')}
    shaky = max(shake(rig, poses, hand, np.array(rows) > 0.95) for hand, rows in weight.items())
    return found, max(found, key=lambda bone: found[bone][0]), shaky, spin(rig, poses)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('gestures', nargs='*')
    options = parser.parse_args()
    rig, _, gestures = clips.performances(options.game, options.gestures)
    bad = 0
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        rows = list(pool.map(measure, [rig] * len(gestures), [frames[:2] for _, frames in gestures]))
    for (name, _), (found, worst, shaky, turned) in zip(gestures, rows):
        bad += found[worst][0] > LIMIT or shaky > SHAKE or turned > SPIN
        print('{:12} {:.0f} mm at {} ({:.2f} s), shakes {:.1f} mm, turns {:.0f} degrees'.format(
            name, 1000 * found[worst][0], worst, found[worst][1] / 30, 1000 * shaky, turned))
    raise SystemExit(1 if bad else 0)


if __name__ == '__main__':
    main()
