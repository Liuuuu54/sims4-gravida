"""Does the belly keep its shape when she bends, sits or lies down? Without starting the game.

Plays motions of the game itself and compares the height of the belly with that of a Sim who stands still.
It also tells how deep an arm sinks in, which counts for nothing here: many of these hands hold on to other things.
"""
import argparse

import numpy as np

import body
import clips
from bones import BONES
from build_preview import BENDS, bend, lying

LOWEST = 0.80  # the game's own belly goes down to 0.6
SIZES = ((0.5, 1), (1.0, 1), (1.0, 2), (1.0, 3))
OUTFITS = 'yfBody_EF01SwimsuitOnePiece_', 'yfTop_TankCollar', 'yfBody_Bathrobe'


def height(still, points):
    """Of the front of the belly, along its own axes, whichever way it has turned."""
    a, b = still - still.mean(0), points - points.mean(0)
    u, _, vt = np.linalg.svd(a.T @ b)
    b = b @ (u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt).T
    front = a[:, 2] > np.quantile(a[:, 2], 0.6)
    return np.ptp(b[front, 1]) / np.ptp(a[front, 1])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--packages', required=True, help='folder with Gravida_Body and Gravida_Motion')
    options = parser.parse_args()
    rig, _, _ = clips.performances(options.game, ('startle',))
    outfits = body.wardrobe(rig, options.game, body.Shape(options.packages), OUTFITS)
    failed = False
    for name, clip, _, lies, *pack in BENDS:
        poses, firm = bend(rig, options.game, clip, lies, *pack)
        poses, firm = poses[::10], {hand: rows[::10] for hand, rows in firm.items()}
        worst, sunk = (9.0,), (-9.0,)
        for size in SIZES:
            belly = {b: np.tile(rig.place[b] + lying(size)[b], (len(poses) + 1, 1)) for b, *_ in BONES.values()}
            world = body.worlds(rig, [rig.rest()] + poses, belly)
            held = {bone: rows[1:] for bone, rows in belly.items()}
            held = body.hold(rig, poses, held, firm, outfits[0].slot(size), True)
            for outfit in outfits:
                for i, points in enumerate(outfit.frames(held, size)):
                    for side in 'LR':
                        deep = body.depth(outfit, points, side)
                        if len(deep):
                            sunk = max(sunk, (deep.max(), side, outfit.name, size, 10 * i / 30))
                far = np.linalg.norm(outfit.growth(size), axis=1)
                on = (far > 0.3 * far.max()) & outfit.trunk
                still, *moving = outfit.frames(world, size)[:, on]
                worst = min([worst] + [(height(still, points), outfit.name, size, 10 * i / 30) for i, points in enumerate(moving)])
        failed |= worst[0] < LOWEST
        print('{:14} {:3.0f}% {} belly {} at {:.1f} s{}'.format(
            name, 100 * worst[0], worst[1], worst[2], worst[3], '  FLAT' if worst[0] < LOWEST else ''))
        print('{:14} {} arm {:.0f} mm deep, {} belly {} at {:.1f} s'.format('', sunk[1], 1000 * sunk[0], *sunk[2:]))
    raise SystemExit(int(failed))


if __name__ == '__main__':
    main()
