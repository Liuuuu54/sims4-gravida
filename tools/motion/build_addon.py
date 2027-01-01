"""Build the optional movement add-on from the player's own game: a skeleton with belly bones,
clothes that follow them, a pregnant walk that makes the belly give with every step, and a run
that holds it.

Pass --mods so that the skeletons of other mods, such as WickedWhims, keep their own bones.
"""
import argparse
import glob
import os

import clothes
import run
import walk
from bones import HUMAN_RIG, RIG
from formats import find_resource, package_entries, read_entry
from rig import extend
from skeleton import Rig
from writer import write_package

OURS = 'Gravida_Motion'
ADULT = (b'b__Spine0__', b'b__CAS_L_Breast__')  # bones that only adult bodies have together


def _packages(game):
    # Later ones win, so patches come last.
    for pattern in ('Data/Client/ClientFullBuild*', '*/ClientFullBuild*',
                    'Data/Client/ClientDeltaBuild*', 'Delta/*/ClientDeltaBuild*'):
        yield from sorted(glob.glob(os.path.join(game, pattern + '.package')))


def _mods(folder):
    for path in sorted(glob.glob(os.path.join(folder, '**', '*.package'), recursive=True)):
        name = os.path.basename(path)
        if not name.startswith(OURS) and 'FetalMotion' not in name:
            yield path


def skeletons(game, mods=None):
    found = {}
    for path in list(_packages(game)) + (list(_mods(mods)) if mods else []):
        with open(path, 'rb') as handle:
            for entry in [e for e in package_entries(handle) if e[0] == RIG and e[4]]:
                data = read_entry(handle, entry)
                if all(bone in data for bone in ADULT):
                    found[entry[:3]] = data
    extended = {key: extend(data) for key, data in found.items()}
    return {key: data for key, data in extended.items() if data is not None}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--mods', help='your Mods folder')
    parser.add_argument('--output', required=True, help='folder for the packages')
    parser.add_argument('--only', choices=('skeleton', 'clothes', 'walk'))
    parser.add_argument('--all-packs', action='store_true', help='clothes of every pack')
    parser.add_argument('--clothes', nargs='+', metavar='PACKAGE',
                        help='clothes made by others, instead of those of the game')
    options = parser.parse_args()
    os.makedirs(options.output, exist_ok=True)

    def write(name, resources):
        path = os.path.join(options.output, '{}_{}.package'.format(OURS, name))
        write_package(path, resources)
        print('built', path, len(resources), 'resources')
    if options.clothes:
        write('OtherClothes', clothes.from_packages(options.clothes))
        return
    if options.only in (None, 'skeleton'):
        write('Skeleton', skeletons(options.game, options.mods))
    if options.only in (None, 'clothes'):
        write('Clothes', clothes.from_game(options.game, options.all_packs))
    if options.only in (None, 'walk'):
        rig = Rig(extend(find_resource(options.game, RIG, HUMAN_RIG)[0]))
        write('Walk', {**walk.build(options.game, rig), **run.build(options.game, rig)})


if __name__ == '__main__':
    main()
