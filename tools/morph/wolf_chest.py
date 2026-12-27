"""Give the female werewolf's beast form a chest.

Her mesh has one, but the game puts a body shape over every female beast that
widens the shoulders, straightens the waist and flattens the chest. Shapes add
up, so one slider here takes that shape back on the chest alone. The other one
grows the chest the way the human chest slider does. That one scales bones,
which the beast mesh does not follow, so its effect is copied from the human mesh.
"""
import copy
import struct

import numpy as np

from formats import DMAP_TYPE, DeformerMap, MergedMesh, find_casparts, find_resource, fnv64
from gravida.ids import fnv32
from geom import BONES, POSITION, WEIGHTS, Geom
from writer import deformer_map, used_bounds

PARTS = ('yfTop_Werewolf_GP12Nude_base', 'yfBottom_Werewolf_GP12Nude_base')
BEAST_SHAPE, BEAST_NORMALS = 0xBEF5A7CF3ED74EAE, 0x19909D3B46370BF5
CHEST_OUT = 0x8D2CFD847D8C6EBC  # a stock slider that uses yfChest_Out maps
WOLF_CHEST_SLIDER = fnv64('Gravida_WolfChest')
WOLF_GROWTH_SLIDER = fnv64('Gravida_WolfGrowth')
BREASTS = 'b__CAS_L_Breast__', 'b__CAS_R_Breast__'
RIG_TYPE, ADULT_RIG = 0x8EAF13DE, 0xD057FCC534C1BCBB
PACK = 'GP12'


def _window(points):
    """1 on the breasts, fading out towards collarbone, belly, armpits and back."""
    x, y, z = np.moveaxis(points, -1, 0)
    def fade(low, high, value):
        t = np.clip((value - low) / (high - low), 0, 1)
        return t * t * (3 - 2 * t)
    return (fade(1.22, 1.31, y) * fade(1.56, 1.40, y) * fade(0.19, 0.13, np.abs(x))
            * fade(0.0, 0.06, z))


def _raster(mesh, values, width, height):
    """Spread per-vertex values over the map."""
    from build_body import position_map
    carrier = copy.copy(mesh)
    carrier.positions = values
    return position_map(carrier, width, height)


def _rotation(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _rest_pose(rig):
    """{bone: (turn, place)} in the world, from the adult skeleton."""
    count, = struct.unpack_from('<I', rig, 8)
    cursor, world, names = 12, [], []
    for _ in range(count):
        values = struct.unpack_from('<7f', rig, cursor)
        length, = struct.unpack_from('<i', rig, cursor + 40)
        names.append(rig[cursor + 44:cursor + 44 + length].decode())
        parent, = struct.unpack_from('<i', rig, cursor + 48 + length)
        turn, place = _rotation(values[3:]), np.array(values[:3])
        if parent >= 0:
            turn, place = world[parent][0] @ turn, world[parent][1] + world[parent][0] @ place
        world.append((turn, place))
        cursor += 60 + length
    return dict(zip(names, world))


def _human_growth(game, geom):
    """How far each point of the human mesh moves at the end of the chest slider."""
    from build_body import BONE_POSE_TYPE, CHEST_LARGE
    pose = find_resource(game, BONE_POSE_TYPE, CHEST_LARGE)[0]
    scales = {}
    for i in range(struct.unpack_from('<I', pose, 48)[0]):
        bone, = struct.unpack_from('<I', pose, 52 + 44 * i)
        scales[bone] = np.array(struct.unpack_from('<3f', pose, 68 + 44 * i))
    rest = _rest_pose(find_resource(game, RIG_TYPE, ADULT_RIG)[0])
    places, bones = geom.get(POSITION).astype(float), geom.bones()
    moved = np.zeros_like(places)
    for name in BREASTS:
        turn, place = rest[name]
        share = ((geom.get(BONES) == bones.index(fnv32(name)))
                 * (geom.get(WEIGHTS) / 255.0)).sum(axis=1)
        local = (places - place) @ turn
        moved += (local * scales[fnv32(name)]) @ turn.T * share[:, None]
    return moved


def _slider(game, name, key, shape, normals, robes=None):
    """A slider and its two maps. All values are as stored: the game subtracts them."""
    from build_body import (FEMALE_TEEN_TO_ELDER, SLIDER_MAP, SLIDER_TYPE, renamed_slider,
                            replace_once)
    robes = robes or (shape, normals)
    bounds = used_bounds(shape, normals, *robes)
    slider, resources = find_resource(game, SLIDER_TYPE, CHEST_OUT)[0], {}
    for suffix, skin, robe in (('_Shape', shape, robes[0]), ('_Normals', normals, robes[1])):
        target = fnv64(name + suffix)
        resources[DMAP_TYPE, 0, target] = deformer_map(
            skin, robe, suffix == '_Normals', FEMALE_TEEN_TO_ELDER, SLIDER_MAP, bounds)
        slider = replace_once(slider, struct.pack('<Q', fnv64('yfChest_Out' + suffix)),
                              struct.pack('<Q', target))
    resources[SLIDER_TYPE, 0, key] = renamed_slider(slider, CHEST_OUT, key)
    return resources


def wolf_chest(game, human, human_geom):
    """The resources of both sliders, or none without the Werewolves pack."""
    from build_body import bleed
    parts = find_casparts(game, PACK, PARTS.__contains__)
    if len(parts) != len(PARTS):
        return {}
    wolf = MergedMesh(list(parts.values()))
    beast, beast_normals = (DeformerMap(find_resource(game, DMAP_TYPE, key, PACK)[0])
                            for key in (BEAST_SHAPE, BEAST_NORMALS))
    size = beast.width, beast.height
    points, covered = _raster(wolf, wolf.positions, *size)
    window = bleed(_window(points)[..., None] * covered[..., None], covered)
    undo = [-source.full(values) * window for source in (beast, beast_normals)
            for values in (source.deltas, source.robe_deltas)]
    resources = _slider(game, 'Gravida_WolfChest', WOLF_CHEST_SLIDER,
                        undo[0], undo[2], (undo[1], undo[3]))

    growth = _human_growth(game, human_geom)
    before, after = (_vertex_normals(human, p) for p in (human.positions, human.positions + growth))
    maps = []
    for values in (growth, after - before):
        spread, covered = _raster(human, values, *size)
        maps.append(-bleed(spread, covered))
    resources.update(_slider(game, 'Gravida_WolfGrowth', WOLF_GROWTH_SLIDER, *maps))
    return resources


def _vertex_normals(mesh, positions):
    corners = positions[mesh.faces]
    flat = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    total = np.zeros_like(positions)
    for corner in range(3):
        np.add.at(total, mesh.faces[:, corner], flat)
    total = mesh.average(total)
    return total / (np.linalg.norm(total, axis=1, keepdims=True) + 1e-12)
