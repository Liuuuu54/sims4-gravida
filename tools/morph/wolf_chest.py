"""Give the female werewolf's beast form a chest.

The game flattens it to the shape of the male beast, so the male mesh is the
starting point here, and the adult human woman the goal.
"""
import re
import struct

import numpy as np

from formats import DMAP_TYPE, MergedMesh, DeformerMap, find_casparts, find_resource, fnv64
from writer import deformer_map, used_bounds

PARTS = re.compile(r'ym(Top|Bottom)_Werewolf_GP12Nude_base$')
CHEST_OUT = 0x8D2CFD847D8C6EBC  # a stock slider that uses yfChest_Out maps
WOLF_CHEST_SLIDER = fnv64('Gravida_WolfChest')

STEP = 0.004  # metres between the points of the height field
LEFT, LOW, HIGH = 0.20, 1.15, 1.60
# At 1.0 the chest is fuller than the default woman's; about 0.57 matches her.
FULL = 1.75
SMOOTHING = 14


def _smooth(field):
    padded = np.pad(field, 1, 'edge')
    return (padded[:-2, 1:-1] + padded[2:, 1:-1] + padded[1:-1, :-2]
            + padded[1:-1, 2:] + 4 * field) / 8


def _front(mesh, xs, ys):
    """How far forward the body reaches at each x and y."""
    field = np.full((len(ys), len(xs)), np.nan)
    for corners in mesh.positions[mesh.faces]:
        x, y, z = corners.T
        if z.mean() < 0 or y.max() < LOW or y.min() > HIGH or x.max() < -0.01:
            continue
        matrix = np.array([corners[1, :2] - corners[0, :2], corners[2, :2] - corners[0, :2]]).T
        if abs(np.linalg.det(matrix)) < 1e-10:
            continue
        columns = np.where((xs >= x.min()) & (xs <= x.max()))[0]
        rows = np.where((ys >= y.min()) & (ys <= y.max()))[0]
        for row in rows:
            for column in columns:
                u, v = np.linalg.solve(matrix, (xs[column], ys[row]) - corners[0, :2])
                if u >= -0.02 and v >= -0.02 and u + v <= 1.02:
                    depth = z[0] + u * (z[1] - z[0]) + v * (z[2] - z[0])
                    field[row, column] = np.fmax(field[row, column], depth)
    return field


def _height_field(human, wolf):
    xs, ys = np.arange(0, LEFT, STEP), np.arange(LOW, HIGH, STEP)
    field = np.nan_to_num(_front(human, xs, ys) - _front(wolf, xs, ys))
    for _ in range(3):
        field = _smooth(field)
    x, y = np.meshgrid(xs, ys)
    # Only the breast itself: fade out towards belly, collarbone and armpit.
    window = (np.clip((y - 1.285) / 0.035, 0, 1) * np.clip((1.50 - y) / 0.06, 0, 1)
              * np.clip((0.165 - x) / 0.03, 0, 1))
    field = np.clip(field, 0, None) * window
    height = field.max()
    for _ in range(SMOOTHING):
        field = _smooth(field)
    return field * height / field.max() * FULL


def _push(field, points):
    """Forward displacement of points on the body, in metres."""
    x, y, z = np.moveaxis(points, -1, 0)
    column = np.clip(np.abs(x) / STEP, 0, field.shape[1] - 1.001)
    row = np.clip((y - LOW) / STEP, 0, field.shape[0] - 1.001)
    i, j = column.astype(int), row.astype(int)
    a, b = column - i, row - j
    amount = ((field[j, i] * (1 - a) + field[j, i + 1] * a) * (1 - b)
              + (field[j + 1, i] * (1 - a) + field[j + 1, i + 1] * a) * b)
    amount = amount * np.clip(z / 0.03, 0, 1) * ((y > LOW + 0.01) & (y < HIGH - 0.02))
    return np.stack([np.zeros_like(amount), np.zeros_like(amount), amount], axis=-1)


def wolf_chest(game, human):
    """The resources of the slider, or none without the Werewolves pack."""
    from build_body import (FEMALE_TEEN_TO_ELDER, SLIDER_MAP, SLIDER_TYPE, bleed, blur,
                            position_map, renamed_slider, replace_once, surface_normals)
    parts = find_casparts(game, 'GP12', PARTS.match)
    if len(parts) != 2:
        return {}
    wolf = MergedMesh(list(parts.values()))
    stock = DeformerMap(find_resource(game, DMAP_TYPE, fnv64('yfBelly_Big_Shape'))[0])
    points, covered = position_map(wolf, stock.width, stock.height)
    # Maps store negated displacements: the game subtracts them.
    push = _push(_height_field(human, wolf), points) * covered[..., None]
    shape = -bleed(push, covered)
    before = surface_normals(points)
    change = blur(np.where(covered[..., None], surface_normals(points - shape) - before, 0))
    change[(np.abs(blur(shape)) < 1e-4).all(axis=-1)] = 0
    outward = np.sign((before * points * (1, 0, 1)).sum(axis=-1)[covered].sum())
    maps = {'_Shape': shape, '_Normals': -bleed(change * outward, covered)}
    bounds = used_bounds(*maps.values())
    slider = find_resource(game, SLIDER_TYPE, CHEST_OUT)[0]
    resources = {}
    for suffix, values in maps.items():
        name = fnv64('Gravida_WolfChest' + suffix)
        resources[DMAP_TYPE, 0, name] = deformer_map(
            values, values, suffix == '_Normals', FEMALE_TEEN_TO_ELDER, SLIDER_MAP, bounds)
        slider = replace_once(slider, struct.pack('<Q', fnv64('yfChest_Out' + suffix)),
                              struct.pack('<Q', name))
    resources[SLIDER_TYPE, 0, WOLF_CHEST_SLIDER] = renamed_slider(
        slider, CHEST_OUT, WOLF_CHEST_SLIDER)
    return resources
