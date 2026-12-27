"""Give the chest of the female werewolf's beast form more polygons.

An optional file: the game's mesh is too coarse there for a round shape. Every
triangle of the chest becomes four, and the new points are placed on a curve
through their neighbours. The clothes have meshes of their own and stay as they are.
"""
import argparse
import glob
import os
from collections import defaultdict

import numpy as np

from formats import GEOM_TYPE, package_entries, read_entry
from geom import BONES, NORMAL, POSITION, TANGENT, UV, WEIGHTS, Geom
from writer import write_package

# yfTop_Werewolf_GP12Nude_base, the most detailed of its four meshes.
TOP = (GEOM_TYPE, 0x00637BD9, 0xAB9AA7C4A16C92C4)
WIDTH, LOW, HIGH = 0.175, 1.27, 1.51  # the chest, in metres
ROUNDNESS = 0.75
SMOOTH = 0.7  # normals closer than this belong to one smooth surface


def find_top(game):
    """The mesh as last patched."""
    for folder in ('Delta/GP12', 'GP12'):
        for path in glob.glob(os.path.join(game, folder, 'Client*Build*.package')):
            with open(path, 'rb') as handle:
                for entry in list(package_entries(handle)):
                    if entry[:3] == TOP and entry[4]:
                        return read_entry(handle, entry)
    raise SystemExit('The beast form was not found. This needs the Werewolves pack.')


def _unit(values):
    return values / (np.linalg.norm(values, axis=-1, keepdims=True) + 1e-12)


def _curved(a, b, normal_a, normal_b):
    """The middle of an edge, moved onto a curve that follows both normals."""
    middle = (a + b) / 2
    onto = [middle - np.dot(middle - p, n) * n for p, n in ((a, normal_a), (b, normal_b))]
    return middle + ROUNDNESS * (sum(onto) / 2 - middle)


def _blend_bones(bones, weights):
    """Average two vertices' bones; the four strongest stay and add up to 255."""
    total = defaultdict(float)
    for bone, weight in zip(bones.ravel().tolist(), weights.ravel().tolist()):
        total[bone] += weight / 2
    best = sorted(((w, b) for b, w in total.items() if w > 0), reverse=True)[:4]
    scale = 255 / sum(w for w, _ in best)
    shares = [int(w * scale) for w, _ in best]
    shares[0] += 255 - sum(shares)
    empty = [0] * (4 - len(best))
    return [b for _, b in best] + empty, shares + empty


def _in_chest(points):
    x, y, z = points.T
    return (np.abs(x) < WIDTH) & (y > LOW) & (y < HIGH) & (z > 0)


def densify(geom):
    positions, normals = geom.get(POSITION).astype(float), geom.get(NORMAL).astype(float)
    # Vertices split for their UVs or normals share a place and must stay together.
    _, place = np.unique(positions.round(5), axis=0, return_inverse=True)
    place = place.ravel()
    # Tufts of fur have creases on purpose; edges that touch one stay straight.
    first = np.zeros(place.max() + 1, int)
    first[place] = np.arange(len(place))
    creased = np.zeros(len(first), bool)
    creased[place[(normals * normals[first[place]]).sum(axis=1) < SMOOTH]] = True
    chosen = _in_chest(positions[geom.faces].mean(axis=1))
    sides = defaultdict(set)  # edge between places: the vertex pairs that lie on it
    faces_at = defaultdict(int)
    split = set()
    for face, inside in zip(geom.faces, chosen):
        for a, b in zip(face, np.roll(face, -1)):
            edge = frozenset((place[a], place[b]))
            sides[edge].add(frozenset((a, b)))
            faces_at[edge] += 1
            if inside:
                split.add(edge)
    # The border of the mesh must keep matching the head, arms and bottom.
    split = {edge for edge in split if faces_at[edge] == 2 and len(edge) == 2}

    middle, stitches = {}, {}
    added = [[] for _ in geom.fields]
    count = len(positions)
    for edge in sorted(split, key=sorted):
        pairs = [sorted(p) for p in sorted(sides[edge], key=sorted)]
        a, b = pairs[0]
        point = (positions[a] + positions[b]) / 2
        if not (creased[place[a]] or creased[place[b]]) and normals[a] @ normals[b] > SMOOTH:
            point = _curved(positions[a], positions[b], normals[a], normals[b])
        new = []
        for a, b in pairs:
            bones, weights = _blend_bones(geom.get(BONES)[[a, b]], geom.get(WEIGHTS)[[a, b]])
            for rows, (kind, values) in zip(added, geom.fields):
                if kind == POSITION:
                    rows.append(point)
                elif kind in (NORMAL, TANGENT):
                    rows.append(_unit(values[a].astype(float) + values[b]))
                elif kind == BONES:
                    rows.append(bones)
                elif kind == WEIGHTS:
                    rows.append(weights)
                else:
                    rows.append((values[a].astype(float) + values[b]) / 2)
            middle[frozenset((a, b))] = count
            new.append(count)
            count += 1
        if len(new) > 1:
            uvs = [(geom.get(UV, 1)[a] + geom.get(UV, 1)[b]) / 2 for a, b in pairs]
            for vertex in new:
                stitches[vertex] = [(abs(u), v) for u, v in uvs]

    faces = []
    for face in geom.faces.tolist():
        halves = [middle.get(frozenset((face[i], face[(i + 1) % 3]))) for i in range(3)]
        cuts = sum(h is not None for h in halves)
        if cuts == 0:
            faces.append(face)
        elif cuts == 3:
            (a, b, c), (ab, bc, ca) = face, halves
            faces += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
        else:
            # Turn the triangle so its first edge is cut and its last is not.
            turn = next(i for i in range(3) if halves[i] is not None and halves[i - 1] is None)
            a, b, c = face[turn:] + face[:turn]
            ab, bc, _ = halves[turn:] + halves[:turn]
            faces += ([[a, ab, c], [ab, b, c]] if cuts == 1
                      else [[ab, b, bc], [a, ab, bc], [a, bc, c]])
    geom.fields = [(kind, np.concatenate([values, np.array(rows).astype(values.dtype)]))
                   for (kind, values), rows in zip(geom.fields, added)]
    geom.faces = np.array(faces)
    geom.add_stitches(stitches)
    return geom


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--output', required=True)
    options = parser.parse_args()
    geom = Geom(find_top(options.game))
    before = len(geom.faces)
    data = densify(geom).data()
    os.makedirs(os.path.dirname(os.path.abspath(options.output)), exist_ok=True)
    write_package(options.output, {TOP: data})
    print('built {}: {} -> {} triangles'.format(options.output, before, len(geom.faces)))


if __name__ == '__main__':
    main()
