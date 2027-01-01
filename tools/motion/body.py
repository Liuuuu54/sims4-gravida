"""A dressed, pregnant body that moves the way the game would move it, to look at without the game."""
import glob
import os
import re
import struct

import numpy as np

import clothes
from bones import CASPART, GEOMETRY, HOLD, OLD
from formats import BodyMesh, DeformerMap, package_entries, read_entry
from gravida import womb
from gravida.ids import fnv64
from gravida.ledger import Fetus, Ledger
from skeleton import inv, mul, turn, unit

DEFORMER = 0xDB43E069
ARM = ('Hand', 'Forearm', 'Thumb', 'Index', 'Mid', 'Ring', 'Pinky')
SLOT = 'b__{}_BellyTarget_slot'
# What is checked by default: close to the skin, loose, thick, layered, dresses.
OUTFITS = ('yfTop_TankBra', 'yfTop_Camisole', 'yfTop_EF26HHCJacketMrCartoon', 'yfTop_SDX040CCHBlousonCropped',
           'yfBody_Bathrobe', 'yfBody_Bartender', 'yfTop_SDX017Emily', 'yfTop_TankCollar')
BOTTOMS = 'yfBottom_SkinnyLeather', 'yfBottom_Jeans'  # what every top is worn with, in turn
SWIM_BOTTOM = 'yfBottom_SwimBikiniHalter_'
# What the preview shows. Clothes from packs that are not installed are left out.
WARDROBE = {
    ('Everyday', '日常'): {
        'yfTop_TankCollar': ('Fitted top', '貼身上衣'), 'yfTop_SDX017Emily': ('Blouse', '襯衫'),
        'yfTop_EF26HHCJacketMrCartoon': ('Loose jacket', '寬鬆外套'), 'yfTop_Hoodie_': ('Hoodie', '帽T'),
        'yfTop_SweaterCableKnit_': ('Knitted sweater', '針織毛衣')},
    ('Winter', '冬裝'): {
        'yfBody_SDX036WoolCoat_': ('Wool coat', '羊毛大衣'), 'yfBody_EP05CoatBow_': ('Coat with a bow', '蝴蝶結大衣'),
        'yfBody_EP05Snowsuit_': ('Snowsuit', '雪衣'), 'yfTop_EP09ParkaPadded_': ('Padded parka', '鋪棉外套'),
        'yfTop_EP10ParkaFur_': ('Fur parka', '毛領外套')},
    ('Swimwear', '泳裝'): {
        'yfBody_EF01SwimsuitOnePiece_': ('One-piece swimsuit', '連身泳衣'), 'yfBody_EP05SwimRetro_': ('Retro swimsuit', '復古泳衣'),
        'yfTop_SwimBikiniHalter_': ('Bikini', '比基尼')},
    ('Jumpsuits', '連身褲'): {
        'yfBody_Jumpsuit_': ('Jumpsuit', '連身褲'), 'yfBody_EV0641Romper_': ('Romper', '連身短褲'),
        'yfBody_EP08OverallTank_': ('Dungarees', '吊帶褲'), 'yfBody_EP09JumpsuitUtility_': ('Work overalls', '工作服')},
    ('Dresses and robes', '洋裝與睡袍'): {
        'yfBody_DressPencil_': ('Pencil dress', '貼身洋裝'), 'yfBody_DressSweaterMini_': ('Sweater dress', '毛衣洋裝'),
        'yfBody_DressMaxi_': ('Maxi dress', '長洋裝'), 'yfBody_DressWeddingMermaid_': ('Wedding dress', '婚紗'),
        'yfBody_EP11DressPJs_': ('Nightdress', '睡裙'), 'yfBody_Bathrobe': ('Bathrobe', '浴袍')},
}
PACK = re.compile(r'[a-zA-Z]+_((?:EP|GP|SP|FP)\d\d)')


def _readable(data):
    try:
        return clothes.EditableGeom(data).has_skinning()
    except (ValueError, struct.error):
        return False  # the add-on leaves these alone too


def _most_detailed(data, group):
    """The parts one piece of clothing is made of when seen from nearby.

    Each level of detail lists the places of its parts in the table, the nearest first."""
    at = 8 + struct.unpack_from('<I', data, 4)[0]
    first = next((i for i, key in enumerate(group) if key[2] == GEOMETRY), 0)
    for count in range(min(len(group) - first, 200), 0, -1):
        if bytes([count, *range(first, first + count)]) in data[max(at - 2000, 0):at]:
            return group[first:first + count]
    return group


def meshes(game, wanted):
    """{name: its parts, the largest first} for the clothes whose names start as wanted."""
    packs = sorted({found.group(1) for found in map(PACK.match, wanted) if found})
    paths = [path for folder in [os.path.join('Data', 'Client')] + [os.path.join(*f) for p in packs for f in (('Delta', p), (p,))]
             for path in sorted(glob.glob(os.path.join(game, folder, 'Client*Build*.package')))]
    # Patches come first in the alphabet, and the first one found counts.
    keys, found = {}, {}
    for path in paths:
        with open(path, 'rb') as handle:
            for entry in [e for e in package_entries(handle) if e[0] == CASPART and e[4] > 40]:
                data = read_entry(handle, entry)
                name = clothes._caspart_name(data) if len(data) > 40 else ''
                start = next((w for w in wanted if name.startswith(w)), None)
                if start and start not in keys:
                    at = 8 + struct.unpack_from('<I', data, 4)[0]
                    keys[start] = [struct.unpack_from('<QII', data, at + 1 + 16 * i) for i in range(data[at])]
                    keys[start] = _most_detailed(data, keys[start])
    needed = {(k[0], k[1]) for group in keys.values() for k in group if k[2] == GEOMETRY}
    for path in paths:
        with open(path, 'rb') as handle:
            for entry in [e for e in package_entries(handle) if e[0] == GEOMETRY and e[4]]:
                if (entry[2], entry[1]) in needed and (entry[2], entry[1]) not in found:
                    found[entry[2], entry[1]] = read_entry(handle, entry)
    result = {}
    for name, group in keys.items():
        parts = [found[k[:2]] for k in group if k[:2] in found and _readable(found[k[:2]])]
        if parts:
            result[name] = sorted(parts, key=lambda data: -len(BodyMesh(data).positions))
    return result


def _maps(package, names):
    keys = {fnv64(name + '_Shape'): name for name in names}
    with open(package, 'rb') as handle:
        return {keys[e[2]]: DeformerMap(read_entry(handle, e))
                for e in list(package_entries(handle)) if e[0] == DEFORMER and e[2] in keys}


def _babies(age, count=1, grown=1.0, whole=False):
    babies = [Fetus(1, 0, i + 1, False, age=age, natural=grown) for i in range(count)]
    for baby, place in zip(babies, ((0.4, -0.3), (-0.5, 0.2), (0.3, 0.6))):
        baby.place = place
    return Ledger(babies)


def sliders(age, count=1, grown=1.0, whole=False):
    """What the mod sets for a baby that lies low on her left, and up to two more.

    whole: the belly at its full size, to compare."""
    ledger = _babies(age, count, grown)
    found = womb.sliders(ledger.living, age, 0, 0.6, True, ledger.belly())
    return {key: value / womb.smaller(count) for key, value in found.items()} if whole else found


def _shown(size):
    ledger = _babies(*size)
    found = womb.shown(ledger.belly(), len(ledger.living))
    return found / womb.smaller(len(ledger.living)) if len(size) > 3 else found


class Shape:
    """The belly of Gravida_Body.package with the sliders of Gravida_Motion.package."""

    def __init__(self, folder):
        self.belly, = _maps(os.path.join(folder, 'Gravida_Body.package'), ['yfBody_Pregnant']).values()
        names = {'Gravida_Belly_{}_F'.format(name): womb.SHAPE_CLOTHES[name, 'F'] for name in womb.SHAPES}
        names['Gravida_Belly_Full_F'] = womb.FULL['F']
        names['Gravida_Belly_Root_F'] = womb.ROOT['F']
        names['Gravida_Belly_Ahead_F'] = womb.AHEAD['F']
        self.sliders = {names[name]: found for name, found in _maps(
            os.path.join(folder, 'Gravida_Motion.package'), names).items()}

    def growth(self, mesh, size):
        """How far every point has moved. Belly bones not included.

        size: how far along she is, 1 being the birth, how many babies there are, and how big they grew."""
        amounts = sliders(*size)
        return sum((mesh.morph(found, amounts[key]) - mesh.positions for key, found in self.sliders.items() if key in amounts),
                   mesh.morph(self.belly, _shown(size)) - mesh.positions)


def worlds(rig, poses, belly=None):
    """{bone: (places, turns)} in the world, one row per frame."""
    found = {}

    def find(bone):
        if bone not in found:
            place = np.array([p[bone] for p, _ in poses])
            rot = np.array([q[bone] for _, q in poses])
            if belly is not None and bone in belly:
                place = np.array(belly[bone])
            if rig.parent[bone] is not None:
                p, q = find(rig.parent[bone])
                place, rot = p + turn(q, place), unit(mul(q, rot))
            found[bone] = place, rot
        return found[bone]
    for bone in rig.names:
        find(bone)
    return found


def hold(rig, poses, belly, firm, move, theirs=False):
    """The same frames once the hands have moved out with a belly that is bigger by move, {side: vector}.

    firm: how far each hand follows the belly. The game shifts the target of the hand and bends the arm
    towards the same pole again.
    theirs: these are frames of the game, made for hands that hold on to the spine.
    """
    world = worlds(rig, poses, belly)
    turned = mul(world[HOLD][1], inv(rig.world(*rig.rest(), HOLD)[1]))
    new = {}
    for side in 'LR':
        upper, lower, hand, pole = ('b__{}_{}__'.format(side, b) for b in ('UpperArm', 'Forearm', 'Hand', 'ArmExportPole'))
        (start, q_up), (elbow, q_low), (wrist, q_hand) = world[upper], world[lower], world[hand]
        on = np.asarray(firm[hand])[:, None]
        goal = wrist + turn(turned, np.broadcast_to(move[side], wrist.shape)) * on
        if theirs:
            (p0, q0), (p1, q1) = world[OLD.format(SLOT.format(side))], world[SLOT.format(side)]
            change = mul(q1, inv(q0))
            goal = goal + (p1 + turn(change, wrist - p0) - wrist) * on
            q_hand = unit(q_hand + (mul(change, q_hand) - q_hand) * on)
        a, b = (np.linalg.norm(v, axis=1, keepdims=True) for v in (elbow - start, wrist - elbow))
        line = goal - start
        reach = np.minimum(np.linalg.norm(line, axis=1, keepdims=True), (a + b) * 0.9999)
        line = unit(line)
        # The pole lies where the elbow points.
        out = elbow - (wrist + start) / 2 if pole not in world else world[pole][0] - start
        out = unit(out - line * (out * line).sum(1, keepdims=True))
        cos = (a * a + reach * reach - b * b) / (2 * a * reach)
        joint = start + line * a * cos + out * a * np.sqrt(np.clip(1 - cos * cos, 0, None))
        q_up_new = mul(_between(elbow - start, joint - start), q_up)
        q_low_new = mul(_between(wrist - elbow, start + line * reach - joint), q_low)
        new[upper] = mul(inv(world[rig.parent[upper]][1]), q_up_new)
        new[lower] = mul(inv(q_up_new), q_low_new)
        new[hand] = mul(inv(q_low_new), q_hand)
    changed = [(place, dict(rot, **{bone: rows[i] for bone, rows in new.items()})) for i, (place, rot) in enumerate(poses)]
    return worlds(rig, changed, belly)


def _between(a, b):
    a, b = unit(a), unit(b)
    return unit(np.concatenate([np.cross(a, b), 1 + (a * b).sum(1, keepdims=True)], 1))


def matrices(turns_):
    return np.stack([turn(turns_, np.broadcast_to(axis, turns_.shape[:-1] + (3,))) for axis in np.eye(3)], -1)


class Outfit:
    """One piece of clothing with the body parts that show, on the belly bones."""

    below = None  # the bottom that goes with a top
    also = ()  # cuffs, collars and other small parts

    def __init__(self, rig, name, data, shape):
        self.name = name
        geom = clothes.EditableGeom(data)
        mesh = BodyMesh(data)
        self.before = geom.get(clothes.BONES).astype(int), geom.get(clothes.WEIGHTS), [rig.by_hash.get(h) for h in geom.bone_hashes]
        self.follows = clothes.reweight_belly(geom)
        self.points, self.faces = mesh.positions, mesh.faces
        self._mesh, self._shape, self._grown = mesh, shape, {}
        names = [rig.by_hash.get(h) for h in geom.bone_hashes]
        weights = geom.get(clothes.WEIGHTS).astype(float)
        weights /= np.maximum(weights.sum(1, keepdims=True), 1)
        self.share = np.zeros((len(self.points), len(names)))
        for column in range(4):
            np.add.at(self.share, (np.arange(len(self.points)), geom.get(clothes.BONES)[:, column].astype(int)), weights[:, column])
        known = [i for i, n in enumerate(names) if n]
        self.bones, self.share = [names[i] for i in known], self.share[:, known]
        rest = {b: rig.world(*rig.rest(), b) for b in self.bones}
        self.rest = np.array([rest[b][0] for b in self.bones]), np.array([rest[b][1] for b in self.bones])
        main = [self.bones[i] for i in self.share.argmax(1)]
        self.arm = {side: np.array([b.startswith('b__' + side + '_') and any(k in b for k in ARM) for b in main]) for side in 'LR'}
        self.trunk = np.array([b.startswith(('b__Spine', 'b__Pelvis', 'b__FM_', 'b__CAS', 'b__ROOT')) for b in main])
        self.along = np.zeros(len(self.points))  # from 0 at the elbow to 1 at the wrist and beyond
        for side in 'LR':
            elbow, wrist = (rig.world(*rig.rest(), 'b__{}_{}__'.format(side, b))[0] for b in ('Forearm', 'Hand'))
            line = wrist - elbow
            self.along[self.arm[side]] = np.clip((self.points[self.arm[side]] - elbow) @ line / (line @ line), 0, 1)
        near = {side: rig.world(*rig.rest(), SLOT.format(side))[0] for side in 'LR'}
        self._near = {side: self._spots_at(where) for side, where in near.items()}

    def growth(self, size):
        if size not in self._grown:
            self._grown[size] = self._shape.growth(self._mesh, size)
        return self._grown[size]

    def morph(self, found):
        """How far a map of the game itself moves every point."""
        return self._mesh.morph(found, 1.0) - self.points

    def slot(self, size):
        """How far the places move that her hands hold on to."""
        return self.slot_of(self.growth(size))

    def slot_of(self, moved):
        return {side: moved[spots].mean(0) for side, spots in self._near.items()}

    def _spots_at(self, where):
        spots = np.flatnonzero(self.trunk)
        far = np.linalg.norm(self.points[spots] - where, axis=1)
        return spots[np.argsort(far)[:6]]

    def frames(self, world, size):
        """Every point in every frame, for a size as in Shape.growth."""
        points = self.points + self.growth(size)
        p0, q0 = self.rest
        out = np.zeros((len(next(iter(world.values()))[0]),) + points.shape)
        for i, bone in enumerate(self.bones):
            on = np.flatnonzero(self.share[:, i])
            if not len(on):
                continue
            p, q = world[bone]
            m = matrices(mul(q, inv(q0[i])))
            out[:, on] += self.share[on, i][None, :, None] * (p[:, None] + np.einsum('fij,vj->fvi', m, points[on] - p0[i]))
        return out


def wardrobe(rig, game, shape, names=OUTFITS):
    found = {}
    for name, parts in meshes(game, tuple(names) + BOTTOMS + (SWIM_BOTTOM,)).items():
        found[name], *small = [Outfit(rig, name, data, shape) for data in parts]
        found[name].also = small
    bottoms = [found.pop(name) for name in BOTTOMS if name in found]
    swim = found.pop(SWIM_BOTTOM, None)
    outfits = [found[name] for name in names if name in found]
    for i, outfit in enumerate(outfits):
        if 'Bikini' in outfit.name and swim:
            outfit.below = swim
        elif outfit.name.startswith('yfTop') and bottoms:
            outfit.below = bottoms[i % len(bottoms)]
    return outfits


def normals(points, faces):
    a, b, c = points[faces[:, 0]], points[faces[:, 1]], points[faces[:, 2]]
    flat = np.cross(b - a, c - a)
    total = np.stack([np.bincount(faces.ravel(), np.repeat(flat[:, i], 3), len(points)) for i in range(3)], 1)
    return total / (np.linalg.norm(total, axis=1, keepdims=True) + 1e-12)


def depth(outfit, points, side, below=None):
    """How deep each point of an arm lies under the clothes on the trunk; negative above them."""
    arm = points[outfit.arm[side]]
    layers = [(outfit, points)] + ([(outfit.below, below)] if below is not None else [])
    skin = np.concatenate([p[o.trunk] for o, p in layers])
    out = np.concatenate([normals(p, o.faces)[o.trunk] for o, p in layers])
    far = (arm ** 2).sum(1)[:, None] + (skin ** 2).sum(1)[None] - 2 * arm @ skin.T
    near = far.argpartition(3, 1)[:, :3]  # the average of the closest three smooths the corners
    share = 1 / (np.take_along_axis(far, near, 1).clip(0) + 1e-6)
    away = arm[:, None] - skin[near]
    signed = -(away * out[near]).sum(2)
    signed[np.linalg.norm(away, axis=2) > 0.09] = -0.09
    return (signed * share).sum(1) / share.sum(1)
