"""Do hands and forearms sink into the clothes, or float above them? Without starting the game.

Every gesture is played on several pieces of clothing and several sizes of belly.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import os

import numpy as np

import body
import clips

LIMIT = 0.035  # measured like this, the game's own back rub sinks in up to 41 millimetres
# Small, up to the ribs, sunk before the birth; and three babies.
SIZES = ((0.35, 1), (0.88, 1), (1.0, 1), (1.0, 2), (0.88, 3), (1.0, 3))
_state = {}


def _start(state):
    _state.update(state)


def measure(gesture, every=6):
    poses, firm, belly, _ = _state['gestures'][gesture]
    pick = np.arange(0, len(poses), every)
    poses = [poses[i] for i in pick]
    belly = {bone: np.array(rows)[pick] for bone, rows in belly.items()}
    firm = {hand: np.array(rows)[pick] for hand, rows in firm.items()}
    rows = []
    for size in SIZES:
        grown = _state['outfits'][0].slot(size)
        world = body.hold(_state['rig'], poses, belly, firm, grown)
        for outfit in _state['outfits']:
            frames = outfit.frames(world, size)
            under = outfit.below.frames(world, size) if outfit.below else [None] * len(frames)
            for side in 'LR':
                hand = outfit.along[outfit.arm[side]] >= 1
                deep = np.array([body.depth(outfit, points, side, below) for points, below in zip(frames, under)])
                on = firm['b__{}_Hand__'.format(side)] > 0.95
                # Sleeves may rest against her before she moves, so that does not count.
                sunk = [(deep[:, part] - deep[0, part].clip(0)).max(1) for part in (hand, ~hand)]
                rows.append((outfit.name, size, side, sunk[0].max(), pick[sunk[0].argmax()] / 30, sunk[1].max(),
                             pick[sunk[1].argmax()] / 30, -deep[on][:, hand].max(1).min() if on.any() else 0.0))
    return gesture, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--packages', required=True, help='folder with Gravida_Body and Gravida_Motion')
    parser.add_argument('--all', action='store_true', help='show every outfit, not only the worst')
    parser.add_argument('--wardrobe', action='store_true', help='check the clothes of the preview instead of the usual ones')
    parser.add_argument('gestures', nargs='*')
    options = parser.parse_args()
    from gravida.gesture_data import LYING, OWN
    rig, _, gestures = clips.performances(options.game, options.gestures)
    state = dict(rig=rig, gestures=dict(gestures),
                 outfits=body.wardrobe(rig, options.game, body.Shape(options.packages),
                                       tuple(n for names in body.WARDROBE.values() for n in names) if options.wardrobe else body.OUTFITS))
    bad = 0
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1), initializer=_start, initargs=(state,)) as pool:
        for gesture, rows in pool.map(measure, options.gestures or list(OWN) + [name + '_seated' for name in OWN] + [name + '_lying' for name in LYING]):
            worst = max(rows, key=lambda row: max(row[3], row[5]))
            bad += max(worst[3], worst[5]) > LIMIT
            for name, size, side, hand, when, arm, then, gap in rows if options.all else [worst]:
                print('{:12} {:32} belly {:.2f} x{} {} hand {:3.0f} mm at {:.1f} s, forearm {:3.0f} mm at {:.1f} s'.format(
                    gesture, name, *size[:2], side, 1000 * hand, when, 1000 * arm, then), flush=True)
    raise SystemExit(1 if bad else 0)


if __name__ == '__main__':
    main()
