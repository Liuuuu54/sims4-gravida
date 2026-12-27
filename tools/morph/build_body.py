"""Build the dedicated pregnancy shape and point the game's pregnancy table at it.

The game ships an empty "Body_Pregnant" morph and uses the ordinary fat belly
instead. This fills in the empty maps and swaps the slider in the table, so
Sims who are not pregnant keep their normal belly shape.
"""
import argparse
import os
import struct

import numpy as np

from formats import DMAP_TYPE, BodyMesh, DeformerMap, find_resource, fnv64
from writer import deformer_map, used_bounds, write_package

SIMDATA_TYPE = 0x545AC67A
TABLE_GROUP = 0x00ABFFCF
TABLE = fnv64('Client_CASModifierPregnancy')
SLIDER_TYPE = 0xC5F6763E
# Slider definitions (SMOD), found by the maps they reference.
BELLY_SLIDER = 0xE37B382389423F69     # uses yfBelly_Big_Shape and _Normals
PREGNANT_SLIDER = 0x6C874DCFC7513A5E  # uses yfBody_Pregnant_Shape and _Normals
# The empty maps are typed as the unused "pregnant" body blend (4) and their
# slider sits in its own region (28). Use what working belly sliders use.
SLIDER_MAP = 9
FEMALE_TEEN_TO_ELDER = 0x2078
PREGNANT_REGION, BELLY_REGION = 28, 23

FORWARD = 0.80  # share of the stock forward push that is kept
WIDTH = 0.030   # extra outward push at the flanks and upper abdomen, in metres


def outward_push(points):
    """Displacement of base body points, in metres, before scaling by WIDTH."""
    x, y, z = np.moveaxis(points, -1, 0)
    torso = (np.abs(x) < 0.2) & (y > 0.95) & (y < 1.4)
    angle = np.degrees(np.arctan2(np.abs(x), z + 0.01))  # 0 = front, 90 = side
    # Fade in slowly above the hips and spread over a tall band. A narrow band
    # leaves a sharp ridge around the waist at large belly sizes.
    rise = np.clip((y - 0.97) / 0.18, 0, 1)
    above_hips = rise * rise * (3 - 2 * rise)
    flank = np.exp(-((angle - 45) / 36) ** 2) * np.exp(-((y - 1.17) / 0.13) ** 2)
    upper = np.exp(-(angle / 60) ** 2) * np.exp(-((y - 1.25) / 0.08) ** 2) * 0.5
    radial = np.stack([x, np.zeros_like(x), z + 0.01], axis=-1)
    radial /= np.linalg.norm(radial, axis=-1, keepdims=True) + 1e-9
    return radial * ((flank + upper) * above_hips * torso)[..., None]


def position_map(mesh, width, height):
    """Rasterise base positions of the +X half into the map's UV space."""
    points = np.zeros((height, width, 3))
    covered = np.zeros((height, width), bool)
    uv = mesh.uv1 * (width, height) - 1.0
    for face in mesh.faces[(mesh.uv1[mesh.faces][:, :, 0] >= 0).all(axis=1)]:
        corners = uv[face]
        low = np.maximum(np.floor(corners.min(axis=0)).astype(int), 0)
        high = np.minimum(np.ceil(corners.max(axis=0)).astype(int), (width - 1, height - 1))
        matrix = np.array([corners[1] - corners[0], corners[2] - corners[0]]).T
        if abs(np.linalg.det(matrix)) < 1e-9:
            continue
        grid = np.stack(np.meshgrid(np.arange(low[0], high[0] + 1),
                                    np.arange(low[1], high[1] + 1)), axis=-1).reshape(-1, 2)
        b, c = np.linalg.solve(matrix, (grid - corners[0]).T)
        inside = (b >= -0.01) & (c >= -0.01) & (b + c <= 1.01)
        column, row = grid[inside].T
        weights = np.stack([1 - b - c, b, c], axis=1)[inside]
        points[row, column] = weights @ mesh.positions[face]
        covered[row, column] = True
    return points, covered


def bleed(values, covered, steps=6):
    """Extend values past UV borders so clothing with looser UVs stays covered."""
    values, covered = values.copy(), covered.copy()
    for _ in range(steps):
        total, count = np.zeros_like(values), np.zeros(covered.shape)
        for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            near = np.roll(covered, shift, axis)
            total += np.roll(values, shift, axis) * near[..., None]
            count += near
        edge = ~covered & (count > 0)
        values[edge] = total[edge] / count[edge][:, None]
        covered |= edge
    return values


def blur(values, steps=2):
    for _ in range(steps):
        for axis in (0, 1):
            values = (np.roll(values, 1, axis) + 2 * values + np.roll(values, -1, axis)) / 4
    return values


def surface_normals(points):
    normal = np.cross(np.gradient(points, axis=0), np.gradient(points, axis=1))
    return normal / (np.linalg.norm(normal, axis=-1, keepdims=True) + 1e-9)


def build(game, mesh):
    load = lambda name: DeformerMap(find_resource(game, DMAP_TYPE, fnv64(name))[0])
    shape, normals = load('yfBelly_Big_Shape'), load('yfBelly_Big_Normals')
    points, covered = position_map(mesh, shape.width, shape.height)
    # Maps store negated displacements: the game subtracts them.
    extra = -bleed(outward_push(points) * covered[..., None], covered) * WIDTH
    stock = shape.full(shape.deltas) * FORWARD
    before = surface_normals(points - stock)
    after = surface_normals(points - stock - extra)
    change = blur(np.where(covered[..., None], after - before, 0))
    change[(np.abs(blur(extra)) < 1e-4).all(axis=-1)] = 0
    # Orient the finite-difference normals like the mesh's own (outwards).
    outward = np.sign((before * (points - (0, 0, 0)) * (1, 0, 1)).sum(axis=-1)[covered].sum())
    extra_normals = -bleed(change * outward, covered)
    maps = {}
    for source, addition, suffix in ((shape, extra, '_Shape'), (normals, extra_normals, '_Normals')):
        maps[suffix] = (source.full(source.deltas) * FORWARD + addition,
                        source.full(source.robe_deltas) * FORWARD + addition)
    bounds = used_bounds(*maps['_Shape'], *maps['_Normals'])
    resources = {
        (DMAP_TYPE, 0, fnv64('yfBody_Pregnant' + suffix)): deformer_map(
            skin, robe, suffix == '_Normals', FEMALE_TEEN_TO_ELDER, SLIDER_MAP, bounds)
        for suffix, (skin, robe) in maps.items()}
    slider = find_resource(game, SLIDER_TYPE, PREGNANT_SLIDER)[0]
    # Age/gender flags followed by the region.
    old, new = (struct.pack('<2I', 0x207C, region) for region in (PREGNANT_REGION, BELLY_REGION))
    if slider.count(old) != 1:
        raise SystemExit('The pregnancy slider changed in this game version; check it first.')
    resources[SLIDER_TYPE, 0, PREGNANT_SLIDER] = slider.replace(old, new)
    table = bytearray(find_resource(game, SIMDATA_TYPE, TABLE)[0])
    old = struct.pack('<Q', BELLY_SLIDER)
    if table.count(old) != 1:
        raise SystemExit('The pregnancy table changed in this game version; check it first.')
    at = table.index(old)
    table[at:at + 8] = struct.pack('<Q', PREGNANT_SLIDER)
    resources[SIMDATA_TYPE, TABLE_GROUP, TABLE] = bytes(table)
    return resources


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--mesh', required=True, help='base body .simgeom')
    parser.add_argument('--output', required=True)
    options = parser.parse_args()
    with open(options.mesh, 'rb') as handle:
        mesh = BodyMesh(handle.read())
    os.makedirs(os.path.dirname(os.path.abspath(options.output)), exist_ok=True)
    resources = build(options.game, mesh)
    write_package(options.output, resources)
    for key, data in resources.items():
        print('{:08x}:{:08x}:{:016x} {} bytes'.format(*key, len(data)))


if __name__ == '__main__':
    main()
