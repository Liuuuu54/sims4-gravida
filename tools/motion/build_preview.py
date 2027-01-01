"""Write a web page that plays what the babies do and what she does, each chosen on its own, without the game.

It needs no connection. Arms that sink into the clothes turn red.
"""
import argparse
import base64
from concurrent.futures import ProcessPoolExecutor
import json
import os
import struct
import zlib

import numpy as np

import body
import build_sliders
import check_clip
import clips
import reactions
import run
import overlay
import stirs
import walk
from bones import BONES, CLIP, in_parent
from formats import DeformerMap, find_resource, fnv64
from gravida.ids import fnv32
from gravida.ledger import LARGEST, SMALLEST
from skeleton import inv, mul, pose, turn

# How far along, how many babies, how big they grew. preview.html shows rows of them side by side:
# one baby early, middle, late and just before the birth; two and three babies late and just
# before the birth; and one, two and three just before the birth, cared for badly and well.
SIZES = ((0.25, 1), (0.5, 1), (0.88, 1), (1.0, 1), (0.88, 2), (1.0, 2), (0.88, 3), (1.0, 3),
         (1.0, 2, SMALLEST), (1.0, 2, LARGEST), (1.0, 3, SMALLEST), (1.0, 3, LARGEST), (1.0, 1, SMALLEST), (1.0, 1, LARGEST),
         (1.0, 1, 1.0, True), (1.0, 2, 1.0, True), (1.0, 3, 1.0, True))  # and these at their full size, to compare
# After those, the belly the game gives everybody, on clothes that were not changed.
GAMES_OWN = len(SIZES)
# Motions of the game: name, clip, does it repeat, does she lie down, and the pack if it needs one.
BENDS = (('eat', 'a2o_bowl_eat_chopstick_normal_seated_x', True, False), ('yoga_tree', 'a2o_yoga_treePose_x', False, False, 'GP02'),
         ('nausea', 'a_idle_pregnancy_nauseous_long_x', False, False), ('vomit', 'a_react_vomit_x', False, False),
         ('back_rub', 'a_idle_pregnancy_rubBack_x', False, False),
         ('nausea_seated', 'a_idle_pregnancy_nauseous_long_seated_x', False, False),
         ('relax_in_bed', 'a2o_bed_relax_idle_breathe_x', True, True), ('nap', 'a2o_bed_nap_idle_breathe_x', True, True))
LABELS = {name: (group, label) for group, names in body.WARDROBE.items() for name, label in names.items()}
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview.html')


def _pack(values, kind):
    return base64.b64encode(np.asarray(values, kind).tobytes()).decode()


def moves(rig, world, names):
    """Per frame and bone: where the origin goes, and the turn. As whole numbers."""
    rows = []
    for bone in names:
        p0, q0 = rig.world(*rig.rest(), bone)
        p, q = world[bone]
        q = mul(q, inv(q0))
        rows.append(np.concatenate([(p - turn(q, np.broadcast_to(p0, p.shape))) / 4, q], 1))
    return np.clip(np.round(np.stack(rows, 1) * 32767), -32767, 32767)


def _four(share, index):
    """The four bones that hold most of each point."""
    share = np.pad(share, ((0, 0), (0, max(4 - share.shape[1], 0))))  # small parts have fewer bones
    index = np.pad(index, (0, share.shape[1] - len(index)))
    most = np.argsort(-share, axis=1)[:, :4]
    share = np.take_along_axis(share, most, 1)
    return dict(bones=_pack(index[most], 'u1'), share=_pack(share / share.sum(1, keepdims=True), '<f4'))


def _before(piece, names):
    """The same for the weights the game gave it."""
    bones, weights, own = piece.before
    known = np.array([names.index(b) if b in names else 0 for b in own])
    return dict(bones=_pack(known[np.minimum(bones, len(own) - 1)], 'u1'),
                share=_pack(weights / np.maximum(weights.sum(1, keepdims=True), 1), '<f4'))


def grip(clip):
    """{hand: how firmly it holds on to the belly in every frame} in a clip of the game."""
    count, = struct.unpack_from('<H', clip, clip.index(b'_pilC3S_') + 20)
    codec = clip[clip.index(b'_pilC3S_'):]
    table, _, start = struct.unpack_from('<III', codec, 24)
    uses = {(fnv32('b__{}_Hand__'.format('LR'[chain])), 14 + number) for chain, number, _, slot in check_clip.parse(clip)[0]['targets']
            if chain < 2 and slot.endswith('BellyTarget_slot')}
    found = {'b__{}_Hand__'.format(side): np.zeros(count) for side in 'LR'}
    for i in range(table):
        at, target, offset, scale, frames, _, use = struct.unpack_from('<IIffHBB', codec, start + 20 * i)
        if (target, use) not in uses:
            continue
        rows = [struct.unpack_from('<3H', codec, at + 6 * k) for k in range(frames)] or [(0, 0, 0)]
        values = [offset + (-1 if sign else 1) * share / 65535 * scale for _, sign, share in rows]
        hand, = (hand for hand in found if fnv32(hand) == target)
        found[hand] = found[hand] + np.interp(np.arange(count), [row[0] for row in rows], values)
    return found


def middle(rig, poses, lies):
    """The same frames in the middle of the picture."""
    hips = np.array([rig.world(*p, 'b__Pelvis__')[0] for p in poses]).mean(0)
    for place, _ in poses:
        place['b__ROOT__'] = place['b__ROOT__'] - (hips[0], hips[1] - 1.1 if lies else 0, hips[2])
    return poses


def bend(rig, game, clip, lies, pack=None):
    """The frames of one of the game's own motions, moved to the middle of the picture, and how its hands hold on."""
    clip, _ = find_resource(game, CLIP, fnv64(clip), pack)
    count, = struct.unpack_from('<H', clip, clip.index(b'_pilC3S_') + 20)
    poses = [pose(rig, clip, tick)[:2] for tick in range(count)]
    return middle(rig, poses, lies), grip(clip)


def _worn(top):
    return [part for piece in (top, top.below) if piece for part in (piece, *piece.also)]


def lying(size):
    """How far the sliders move each belly bone."""
    found = build_sliders.shape(body.sliders(*size))
    return {name: np.array(in_parent(parent, *found[key])) for key, (name, parent, *_) in BONES.items()}


def _play(job):
    """One motion for every size of belly. slots: how far the places move that her hands hold on to."""
    rig, names, slots, name, poses, firm, belly, loop, lies_down, theirs = job
    frames = []
    for size, slot in zip(SIZES + (None,), slots):
        lies = lying(size) if size else dict.fromkeys(belly, 0)
        shaped = {bone: np.array(rows) + lies[bone] for bone, rows in belly.items()}
        frames.append(moves(rig, body.hold(rig, poses, shaped, firm, slot, theirs), names))
    # Only arms and belly differ between sizes, so the rest packs into almost nothing.
    frames = np.array(frames, '<i2')
    frames[1:] -= frames[0]
    return dict(name=name, count=len(poses), loop=loop, wide=lies_down, on=_pack(np.stack([firm['b__L_Hand__'], firm['b__R_Hand__']], 1), '<f4'),
                frames=_pack(frames, '<i2'))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--game', required=True, help='The Sims 4 install folder')
    parser.add_argument('--packages', required=True, help='folder with Gravida_Body and Gravida_Motion')
    parser.add_argument('--output', required=True)
    parser.add_argument('--only', nargs='*', default=(), help='only these motions, for a quick look')
    options = parser.parse_args()
    rig, template, gestures = clips.performances(options.game, options.only)
    gestures = [(name, frames, name == 'stand', name.endswith('_lying')) for name, frames in
                [('stand', reactions.stand(rig, pose(rig, template, 0)[:2], reactions.Belly()))]
                + list(gestures)]
    outfits = body.wardrobe(rig, options.game, body.Shape(options.packages), tuple(LABELS))
    pieces = list({id(o): o for top in outfits for o in _worn(top)}.values())
    names = sorted({bone for piece in pieces for bone in (*piece.bones, *piece.before[2]) if bone} | {'b__Head__'})
    game_belly = DeformerMap(find_resource(options.game, body.DEFORMER, fnv64('yfBelly_Big_Shape'))[0])
    data = dict(shares=list(overlay.SIZES.values()), sizes=SIZES + (None,), game=GAMES_OWN, bones=len(names), head=names.index('b__Head__'),
                headAt=rig.world(*rig.rest(), 'b__Head__')[0].tolist(), pieces=[], outfits=[], plays=[], stirs=[],
                belly=[names.index(bone[0]) for bone in BONES.values()])
    for name, stir in stirs.stirs().items():
        if name == 'answer':  # a push that waits for her hand
            continue
        belly, palms = stirs.frames(*stir)
        data['stirs'].append(dict(name=name, frames=_pack(np.stack([*belly.values(), palms['L'], palms['R']], 1), '<f4')))
    for piece in pieces:
        index = np.array([names.index(b) for b in piece.bones])
        grown = [piece.growth(size) for size in SIZES] + [piece.morph(game_belly)]
        data['pieces'].append(dict(
            low=piece.name.startswith('yfBottom'),
            points=_pack(piece.points, '<f4'), growth=[_pack(rows, '<f4') for rows in grown], faces=_pack(piece.faces, '<u2'), along=_pack(piece.along, '<f4'),
            now=_four(piece.share, index), before=_before(piece, names),
            part=_pack(piece.trunk + 2 * piece.arm['L'] + 4 * piece.arm['R'], 'u1')))
    for top in outfits:
        data['outfits'].append(dict(group=LABELS[top.name][0], name=LABELS[top.name][1], pieces=[
            i for i, p in enumerate(pieces) if any(p is part for part in _worn(top))]))

    games_slot = outfits[0].slot_of(outfits[0].morph(game_belly))

    slots = [outfits[0].slot(size) for size in SIZES] + [games_slot]
    jobs = []

    def add(name, poses, firm, belly, loop=False, lies_down=False, theirs=False):
        if options.only and name not in options.only and name != 'eat':  # the page looks for eating
            return
        jobs.append((rig, names, slots, name, poses, firm, belly, loop, lies_down, theirs))
    for name, (poses, firm, belly, _), loop, lies_down in gestures:
        if lies_down:
            poses = middle(rig, poses, True)
        add(name, poses, firm, belly, loop, lies_down)
    still = {bone[0]: rig.place[bone[0]] for bone in BONES.values()}
    for name, clip, loop, lies_down, *pack in BENDS:
        poses, firm = bend(rig, options.game, clip, lies_down, *pack)
        add(name, poses, firm,
            {bone: np.tile(place, (len(poses), 1)) for bone, place in still.items()}, loop, lies_down, True)
    # Two steps make a round, and three rounds give the eye time.
    for name, bounces in (('walk', False), ('walk_bounce', True)):
        poses, belly = [], {bone[0]: [] for bone in BONES.values()}
        for side in ('L', 'R') * 3:
            clip, _ = find_resource(options.game, CLIP, fnv64('a_loco_walk_pregnant_{}Foot_medium_x'.format(side)))
            count, = struct.unpack_from('<H', clip, clip.index(b'_pilC3S_') + 20)
            step = walk.bounce(rig, clip)
            for tick in range(count - 1):
                poses.append(pose(rig, clip, tick)[:2])
                for bone, rows in belly.items():
                    rows.append(step[bone][tick] if bounces else rig.place[bone])
        add(name, poses, {hand: np.zeros(len(poses)) for hand in ('b__L_Hand__', 'b__R_Hand__')}, belly, True)
    for level in run.HOLDS:
        runner, _ = run.runner(options.game, rig, level)
        steps = [runner.poses(side) for side in 'LR']
        bounces = [runner.bounce(step) for step in steps]
        poses = [frame for step in steps for frame in step[:-1]] * 4
        belly = {bone: np.concatenate([each[bone][:-1] for each in bounces] * 4) for bone in bounces[0]}
        add('run_{}'.format(level), poses, runner.firm(len(poses)), belly, True)
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        data['plays'] = list(pool.map(_play, jobs))
    with open(PAGE, encoding='utf-8') as handle:
        page = handle.read()
    with open(options.output, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(page.replace('/*DATA*/', _pack(np.frombuffer(zlib.compress(json.dumps(data, separators=(',', ':')).encode(), 3), 'u1'), 'u1')))
    print('built', options.output, os.path.getsize(options.output) // 1024, 'KB')


if __name__ == '__main__':
    main()
