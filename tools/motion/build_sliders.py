"""Build Gravida_Motion.package: the sliders that move the belly with the babies.

Bulges at eight spots, and four shapes of the whole belly: high, low, wide and hard. They
move the belly bones of the add-on. The shapes also move the skin and all clothes the usual
way, so they show without it. A fifth, which fills the belly up to the ribs, only does that.
"""
import argparse
import os
import struct

import numpy as np

import field
from bones import BONES, HASHES, in_parent
from build_body import bleed, blur, position_map, surface_normals
from formats import DMAP_TYPE, DeformerMap, MergedMesh, find_casparts, find_resource, fnv64
from gravida.womb import AHEAD, BULGES, FULL, ROOT, SHAPE, SHAPE_CLOTHES
from writer import deformer_map, used_bounds, write_package

SMOD_TYPE, BOND_TYPE = 0xC5F6763E, 0x0355E0A6
CHEST_LARGE_SMOD, HIPS_WIDE_SMOD = 0x8D010D847D674F6A, 0x4A9506622D0FEFF6
BELLY_REGION, SLIDER_MAP_PHYSIQUE = 23, 9
# How much of the shapes below is used. All of it gives the belly corners.
GENTLE = 0.5
BULGE = 0.6  # of a kick
# Where the full belly gains most, how far that fades upwards and downwards, and how much it is, in metres.
FULL_AT, FULL_UP, FULL_DOWN, FULL_OUT = 1.240, 0.070, 0.070, 0.022
# The same for the lower abdomen, and how wide it is at the pubic bone and above the groins.
ROOT_AT, ROOT_UP, ROOT_DOWN, ROOT_OUT = 0.962, 0.036, 0.036, 0.034
ROOT_NARROW, ROOT_WIDE = 0.050, 0.115
# The long belly of several babies, blunt in front.
AHEAD_AT, AHEAD_HIGH, AHEAD_WIDE, AHEAD_OUT = 1.130, 0.125, 0.135, 0.058
TIP_AT, TIP_WIDE, TIP_IN = 1.100, 0.056, 0.030
ALL_GENDERS_TEEN_ELDER, FEMALE_TEEN_ELDER, MALE_TEEN_ELDER = 0x307C, 0x2078, 0x1078

# How the four shapes move the belly bones: left, up, front.
WHOLE = {
    SHAPE['High']: {
        'UL': (+0.010, +0.026, +0.034),
        'UC': ( 0.000, +0.030, +0.042),
        'UR': (-0.010, +0.026, +0.034),
        'LL': ( 0.000, +0.010, -0.016),
        'LR': ( 0.000, +0.010, -0.016),
    },
    SHAPE['Low']: {
        'UL': (-0.008, -0.024, -0.024),
        'UC': ( 0.000, -0.028, -0.026),
        'UR': (+0.008, -0.024, -0.024),
        'MC': ( 0.000, -0.022, +0.024),
        'LL': (+0.010, -0.032, +0.048),
        'LR': (-0.010, -0.032, +0.048),
    },
    SHAPE['Wide']: {
        'ML': (+0.018,  0.000, +0.030),
        'MR': (-0.018,  0.000, +0.030),
        'UL': (+0.012,  0.000, +0.018),
        'UR': (-0.012,  0.000, +0.018),
        'MC': ( 0.000,  0.000, -0.014),
    },
    SHAPE['Tight']: {
        # Flanks and corners clamp inward while central dome peaks hard & taut!
        'UL': (-0.024, -0.016, +0.014),
        'UC': ( 0.000, -0.010, +0.044),
        'UR': (+0.024, -0.016, +0.014),
        'ML': (-0.034, +0.004, -0.012),
        'MC': ( 0.000, +0.004, +0.062),
        'MR': (+0.034, +0.004, -0.012),
        'LL': (-0.020, +0.016, +0.012),
        'LR': (+0.020, +0.016, +0.012),
    },
}


def moves(slider):
    """{belly bone: movement in the world} of a slider at 1."""
    if slider in WHOLE:
        return {key: GENTLE * np.array(move) for key, move in WHOLE[slider].items()}
    key, = (key for key, bulge in BULGES.items() if bulge == slider)
    return field.bulge(*field.POINTS[field.KEYS.index(key)], BULGE)


def shape(amounts):
    """The same for several sliders at once, {slider: amount}."""
    total = {key: np.zeros(3) for key in BONES}
    for slider, amount in amounts.items():
        if slider in WHOLE or slider in BULGES.values():
            for key, move in moves(slider).items():
                total[key] += amount * move
    return total


def make_bond_resource(instance_id, deltas_world):
    """Build a valid RCOL v3 BoneDelta (0x0355E0A6) resource from {bone_key: (dx, dy, dz)} in World metres."""
    entries_bin = bytearray()
    count = 0
    for key, (dx, dy, dz) in deltas_world.items():
        bhash = HASHES[key]
        ox, oy, oz = in_parent(BONES[key][1], dx, dy, dz)
        # 44-byte BoneDelta entry: slot_hash(I), offset(3f), scale_delta(3f), quat_delta(4f)
        entries_bin += struct.pack('<I10f', bhash, ox, oy, oz, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
        count += 1
    payload = struct.pack('<2I', 1, count) + bytes(entries_bin)
    rcol_header = struct.pack(
        '<5IQ4I',
        3, 1, 0, 0, 1,
        instance_id, BOND_TYPE, 0,
        44, len(payload),
    )
    return rcol_header + payload


def make_bond_smod(template_smod, slider_id, bond_id):
    """Clone CHEST_LARGE SimModifier, set universal age_gender + BELLY_REGION, and point at bond_id."""
    data = bytearray(template_smod)
    # Replace internal chunk TGI instance at offset 20
    struct.pack_into('<Q', data, 20, slider_id)
    # At payload offset 44: context_ver(44), age_gender(48), region(52)
    struct.pack_into('<2I', data, 48, ALL_GENDERS_TEEN_ELDER, BELLY_REGION)
    old_bond_ref = struct.pack('<QI', CHEST_LARGE_SMOD, BOND_TYPE)
    new_bond_ref = struct.pack('<QI', bond_id, BOND_TYPE)
    if data.count(old_bond_ref) != 1:
        raise RuntimeError('Unexpected SMOD template layout for CHEST_LARGE')
    idx = data.index(old_bond_ref)
    data[idx:idx + 12] = new_bond_ref
    return bytes(data)


def make_dmap_smod(template_smod, slider_id, shape_id, normals_id, age_gender):
    """Clone HIPS_WIDE SimModifier with updated age_gender, BELLY_REGION, and DMap references."""
    data = bytearray(template_smod)
    struct.pack_into('<Q', data, 20, slider_id)
    struct.pack_into('<2I', data, 48, age_gender, BELLY_REGION)
    old_shape = struct.pack('<Q', fnv64('yfHips_Wide_Shape'))
    old_norm = struct.pack('<Q', fnv64('yfHips_Wide_Normals'))
    if data.count(old_shape) != 1 or data.count(old_norm) != 1:
        raise RuntimeError('Unexpected SMOD template layout for HIPS_WIDE')
    s_idx = data.index(old_shape)
    data[s_idx:s_idx + 8] = struct.pack('<Q', shape_id)
    n_idx = data.index(old_norm)
    data[n_idx:n_idx + 8] = struct.pack('<Q', normals_id)
    return bytes(data)


def build_uv1_belly_dmaps(game, smod_hips_template, is_male=False):
    """Build the UV1 DeformerMap sliders (High, Low, Wide, Tight, Full, Root, Ahead) for skin and clothes."""
    prefix = 'ym' if is_male else 'yf'
    age_gender = MALE_TEEN_ELDER if is_male else FEMALE_TEEN_ELDER
    sex = 'M' if is_male else 'F'
    ids = [(SHAPE_CLOTHES[name, sex], 'Gravida_Belly_{}_{}'.format(name, sex))
           for name in ('High', 'Low', 'Wide', 'Tight')] + [(FULL[sex], 'Gravida_Belly_Full_' + sex),
                                                                (ROOT[sex], 'Gravida_Belly_Root_' + sex),
                                                                (AHEAD[sex], 'Gravida_Belly_Ahead_' + sex)]
    belly_dmap = DeformerMap(find_resource(game, DMAP_TYPE, fnv64(prefix + 'Belly_Big_Shape'))[0])
    parts = find_casparts(game, 'BG', lambda nm: nm in (prefix + 'Top_Nude', prefix + 'Bottom_Nude'))
    if len(parts) < 2:
        return {}
    mesh = MergedMesh(list(parts.values()))
    points, covered = position_map(mesh, belly_dmap.width, belly_dmap.height)
    x, y, z = np.moveaxis(points, -1, 0)
    front = covered & (np.abs(x) < 0.18) & (y > 0.96) & (y < 1.30) & (z > 0.01)

    # Smooth outward unit direction
    radial = np.stack([x * 0.7, np.zeros_like(y), np.maximum(z, 0.03)], axis=-1)
    radial /= np.linalg.norm(radial, axis=-1, keepdims=True) + 1e-9
    fwd = np.stack([np.zeros_like(x), np.zeros_like(y), np.ones_like(z)], axis=-1)
    up = np.stack([np.zeros_like(x), np.ones_like(y), np.zeros_like(z)], axis=-1)
    lat = np.stack([np.sign(x), np.zeros_like(y), np.zeros_like(z)], axis=-1)

    bell_x = np.exp(-((x / 0.11) ** 2))
    front_gate = np.clip((z - 0.015) / 0.055, 0.0, 1.0) * front

    # 1. High fundus belly
    w_high = np.exp(-(((y - 1.215) / 0.065) ** 2)) * bell_x * front_gate
    disp_high = (0.042 * radial + 0.018 * up) * w_high[..., None]

    # 2. Dropped / engaged belly
    w_drop_lo = np.exp(-(((y - 1.045) / 0.065) ** 2)) * bell_x * front_gate
    w_drop_hi = np.exp(-(((y - 1.225) / 0.055) ** 2)) * bell_x * front_gate
    disp_drop = (0.040 * fwd - 0.024 * up) * w_drop_lo[..., None] - (0.018 * fwd) * w_drop_hi[..., None]

    # 3. Transverse / wide multi-fetus flanks
    w_flank = np.exp(-(((np.abs(x) - 0.095) / 0.055) ** 2)) * np.exp(-(((y - 1.135) / 0.085) ** 2)) * front_gate
    disp_wide = (0.044 * lat + 0.022 * radial) * w_flank[..., None]

    # 4. Contraction tightening (flanks & top/bottom pull inward, center dome peaks hard forward!)
    w_peak = np.exp(-((x / 0.070) ** 2)) * np.exp(-(((y - 1.140) / 0.065) ** 2)) * front_gate
    disp_tight = (0.046 * fwd) * w_peak[..., None] - (0.024 * lat) * w_flank[..., None]

    # 5. Full up to the ribs: a dome instead of a slope
    around = np.exp(-((np.degrees(np.arctan2(np.abs(x), np.maximum(z, 0) + 0.02)) / 62) ** 2))
    dome = np.exp(-(((y - FULL_AT) / np.where(y > FULL_AT, FULL_UP, FULL_DOWN)) ** 2)) * (1 - field.smoothstep(1.285, 1.335, y))
    disp_full = FULL_OUT * radial * (around * dome * np.clip((z + 0.01) / 0.06, 0, 1) * covered)[..., None]

    # 6. Out of the pelvis: a triangle between the groins that leaves the thighs alone
    wide = ROOT_NARROW + (ROOT_WIDE - ROOT_NARROW) * field.smoothstep(0.92, 0.985, y)
    low = np.exp(-(((y - ROOT_AT) / np.where(y > ROOT_AT, ROOT_UP, ROOT_DOWN)) ** 2)) * field.smoothstep(0.88, 0.92, y)
    disp_root = ROOT_OUT * radial * (np.exp(-((x / wide) ** 2)) * low * np.clip((z + 0.01) / 0.05, 0, 1) * covered)[..., None]

    # 7. Several babies
    around_tip = np.exp(-(((y - AHEAD_AT) / AHEAD_HIGH) ** 2 + (x / AHEAD_WIDE) ** 2) ** 1.8)
    # The whole belly grows most at its tip. Less there, more around it, keeps the front blunt.
    tip = np.exp(-((y - TIP_AT) / TIP_WIDE) ** 2 - (x / TIP_WIDE) ** 2)
    disp_ahead = fwd * ((AHEAD_OUT * around_tip - TIP_IN * tip) * np.clip((z + 0.01) / 0.05, 0, 1) * covered)[..., None]

    resources = {}
    stock = belly_dmap.full(belly_dmap.deltas) * 0.5
    before_n = surface_normals(points - stock)
    outward_sign = np.sign((before_n * points * (1, 0, 1)).sum(axis=-1)[covered].sum())

    for (slider_id, base_name), disp in zip(ids, [GENTLE * d for d in (disp_high, disp_drop, disp_wide, disp_tight)] + [disp_full, disp_root, disp_ahead]):
        # Remember Sims 4 DMaps subtract stored deltas!
        neg_shape = -bleed(disp, covered)
        after_n = surface_normals(points - stock - neg_shape)
        change_n = blur(np.where(covered[..., None], after_n - before_n, 0.0))
        change_n[(np.abs(blur(neg_shape)) < 1e-4).all(axis=-1)] = 0.0
        neg_norm = -bleed(change_n * outward_sign, covered)

        bounds = used_bounds(neg_shape, neg_norm)
        sh_id = fnv64(base_name + '_Shape')
        nm_id = fnv64(base_name + '_Normals')
        resources[(DMAP_TYPE, 0, sh_id)] = deformer_map(
            neg_shape, neg_shape, False, age_gender, SLIDER_MAP_PHYSIQUE, bounds)
        resources[(DMAP_TYPE, 0, nm_id)] = deformer_map(
            neg_norm, neg_norm, True, age_gender, SLIDER_MAP_PHYSIQUE, bounds)
        resources[(SMOD_TYPE, 0, slider_id)] = make_dmap_smod(
            smod_hips_template, slider_id, sh_id, nm_id, age_gender)
    return resources


def build_sliders_package(game, output):
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    smod_chest, _ = find_resource(game, SMOD_TYPE, CHEST_LARGE_SMOD)
    smod_hips, _ = find_resource(game, SMOD_TYPE, HIPS_WIDE_SMOD)
    resources = {}

    # 1. Eight bulges. Each takes its neighbours along.
    for sid in BULGES.values():
        resources[(BOND_TYPE, 0, sid)] = make_bond_resource(sid, moves(sid))
        resources[(SMOD_TYPE, 0, sid)] = make_bond_smod(smod_chest, sid, sid)

    # 2. 4 Global Multi-Bone Belly & Contraction Sliders
    for sid in SHAPE.values():
        delta_map = moves(sid)
        resources[(BOND_TYPE, 0, sid)] = make_bond_resource(sid, delta_map)
        resources[(SMOD_TYPE, 0, sid)] = make_bond_smod(smod_chest, sid, sid)

    # 3. UV1 DeformerMap fallbacks for Female & Male CC outfits
    resources.update(build_uv1_belly_dmaps(game, smod_hips, is_male=False))
    resources.update(build_uv1_belly_dmaps(game, smod_hips, is_male=True))

    write_package(output, resources)
    print('built', output, len(resources), 'resources')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    build_sliders_package(args.game, args.output)


if __name__ == '__main__':
    main()
