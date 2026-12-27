"""Render the pregnancy belly without starting the game."""
import argparse
import os

from formats import DMAP_TYPE, BodyMesh, DeformerMap, find_resource, fnv64
from render import sheet


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--mesh', required=True, help='base body .simgeom')
    parser.add_argument('--map', default='yfBelly_Big_Shape', help='deformer map name')
    parser.add_argument('--progress', type=float, nargs='+', default=[0, 1.0, 1.3])
    parser.add_argument('--output', required=True)
    options = parser.parse_args()
    with open(options.mesh, 'rb') as handle:
        mesh = BodyMesh(handle.read())
    data, source = find_resource(options.game, DMAP_TYPE, fnv64(options.map))
    deformer = DeformerMap(data)
    print('{} from {}: {}x{}, columns {}-{}, rows {}-{}, largest delta {:.3f} m'.format(
        options.map, source, deformer.width, deformer.height, deformer.min_col,
        deformer.max_col, deformer.min_row, deformer.max_row, abs(deformer.deltas).max()))
    # The game's pregnancy table applies its sliders at a scale of 1.0.
    shapes = [('progress {}'.format(p), mesh.morph(deformer, p))
              for p in options.progress]
    for label, positions in shapes:
        torso = (abs(positions[:, 0]) < 0.2) & (positions[:, 1] > 0.9) & (positions[:, 1] < 1.2)
        print('{}: torso depth {:.3f} m, front at {:.3f} m'.format(
            label, positions[torso, 2].max() - positions[torso, 2].min(), positions[torso, 2].max()))
    os.makedirs(os.path.dirname(os.path.abspath(options.output)), exist_ok=True)
    sheet(mesh, shapes, options.output)


if __name__ == '__main__':
    main()
