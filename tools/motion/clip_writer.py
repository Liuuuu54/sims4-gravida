"""Writes a list of poses as a clip of the game: header, hand and foot targets, and tracks."""
import struct

import numpy as np

import check_clip
from codec import PLACES, TURNS, pack_places, pack_turns
from gravida.ids import fnv32
from skeleton import inv, mul, turn

HANDS = ('b__L_Hand__', 'b__R_Hand__')
FEET = ('b__L_Foot__', 'b__R_Foot__')
SLOTS = {hand: ('b__ROOT__', hand[:5] + 'BellyTarget_slot', hand[:5] + 'HandDangle_slot') for hand in HANDS}
# chain, number of the target within the chain, bone it follows
TARGETS = [(4, 0, 'b__ROOT__'), (1, 1, SLOTS[HANDS[1]][1]), (1, 2, SLOTS[HANDS[1]][2]),
           (3, 0, 'b__ROOT__'), (2, 0, 'b__ROOT__'), (0, 1, SLOTS[HANDS[0]][1]), (0, 2, SLOTS[HANDS[0]][2])]

# While she sits: hips and feet belong to the chair, and idle hands to her thighs.
CHAIR = 'sitTemplate'
SEATED_SLOTS = {hand: ('b__ROOT__', slots[1], hand[:5] + 'ThighFrontTarget_slot') for hand, slots in SLOTS.items()}
SEATED_TARGETS = [(4, 1, '_IKtarget_butt_'), (3, 1, '_IKtarget_R_foot_'), (2, 1, '_IKtarget_L_foot_')] + [
    (chain, number, SEATED_SLOTS[HANDS[chain]][number]) for chain in (1, 0) for number in (1, 2)]


def _text(value):
    return struct.pack('<I', len(value)) + value.encode()


def _constant(bone, use, value):
    return fnv32(bone), value, 1.0, 0, 9, use, b''


def _moving(bone, use, kind, pack, rows):
    rows = _steady(rows)
    offset, scale, frames = pack(rows)
    return fnv32(bone), offset, scale, len(rows), kind, use, frames


def _numbers(bone, use, values):
    frames = b''.join(struct.pack('<3H', t, int(v < 0.5), min(int(round(abs(v - 0.5) * 2 * 65535)), 65535))
                      for t, v in enumerate(values))
    return fnv32(bone), 0.5, 0.5, len(values), 5, use, frames


def _steady(rows):
    """Keep one frame of a track that never moves; keep turns on the same side of zero."""
    rows = np.array(rows, float)
    if rows.shape[1] == 4:
        for i in range(1, len(rows)):
            if rows[i] @ rows[i - 1] < 0:
                rows[i] = -rows[i]
    if np.abs(rows - rows[0]).max() < 2e-5:
        rows = rows[:1]
    return [(t, tuple(r)) for t, r in enumerate(rows)]


def _on_the_chair(seat):
    """How hips and feet hold on to the chair in the first frame of a clip of the game, for good."""
    fixed = {fnv32(bone) for bone in FEET + ('b__ROOT_bind__',)}
    for target, offset, scale, frames, kind, use, data in _raw(seat):
        if target in fixed and use >= 14:
            size = {PLACES: 8, TURNS: 12}.get(kind, 6) if frames else 0
            yield target, offset, scale, min(frames, 1), kind, use, data[:size]


def _hands_and_feet(rig, poses, belly, seat=None):
    """Where the hands, feet and hips go, seen from what they hold on to."""
    tracks = list(_on_the_chair(seat)) if seat else []
    for hand in HANDS:
        weight = np.asarray(belly[hand])
        tracks.append(_constant(hand, 14, 0.0))
        tracks.append(_numbers(hand, 15, weight))
        tracks.append(_numbers(hand, 16, 1.0 - weight))
    others = () if seat else FEET + ('b__ROOT_bind__',)
    for bone in others:
        tracks.append(_constant(bone, 14, 1.0))
    for bone, slots in list((SEATED_SLOTS if seat else SLOTS).items()) + [(b, ('b__ROOT__',)) for b in others]:
        for number, slot in enumerate(slots):
            where, facing = [], []
            for place, rot in poses:
                p, q = rig.world(place, rot, bone)
                sp, sq = rig.world(place, rot, slot)
                where.append(turn(inv(sq), p - sp))
                facing.append(mul(inv(sq), q))
            tracks.append(_moving(bone, 26 + 2 * number, TURNS, pack_turns, facing))
            tracks.append(_moving(bone, 25 + 2 * number, PLACES, pack_places, where))
    return tracks


def _targets(seated=False):
    targets = SEATED_TARGETS if seated else TARGETS
    return struct.pack('<I', len(targets)) + b''.join(
        struct.pack('<2H', c, n) + _text(CHAIR if b.startswith('_IK') else 'x') + _text(b) for c, n, b in targets)


def _blob(rows, texts, name_size, tick, count, palette=b''):
    """The tracks. texts: the clip's name and the file it was made from. palette: numbers that
    some tracks of the game point into, such as the length of a step."""
    base = 48
    names = base + 20 * len(rows)
    floats = names + len(texts) + -(names + len(texts)) % 4
    table, frames = b'', b''
    for target, offset, scale, frame_count, kind, use, data in rows:
        table += struct.pack('<IIffHBB', floats + len(palette) + len(frames), target, offset, scale, frame_count, kind, use)
        frames += data + b'\0' * (-len(data) % 4)
    head = struct.pack('<8sIIfHHIIIIII', b'_pilC3S_', 2, 0, tick, count, 0, len(rows), len(palette) // 4,
                       base, floats, names, names + name_size + 1)
    blob = head + table + texts + b'\0' * (floats - names - len(texts)) + palette + frames
    return struct.pack('<I', len(blob)) + blob


def _raw(clip):
    """Every track as it is stored, also those of kinds we do not know."""
    data = clip[clip.index(b'_pilC3S_'):]
    count, _, base, floats, names, _ = struct.unpack_from('<6I', data, 24)
    found = [struct.unpack_from('<IIffHBB', data, base + 20 * i) for i in range(count)]
    ends = sorted({at for at, *_ in found} | {len(data)} | {names if names > floats else len(data)})
    for at, target, offset, scale, frames, kind, use in found:
        end = next(e for e in ends if e > at) if frames else at
        yield target, offset, scale, frames, kind, use, data[at:end]


def _palette(clip):
    data = clip[clip.index(b'_pilC3S_'):]
    size, _, start = struct.unpack_from('<3I', data, 28)
    return data[start:start + 4 * size]


def rewrite(rig, clip, header, old, name, poses, belly, bulges):
    """A clip of the game with another pose in every frame; its sounds and everything unknown stay.

    The new name is as long as the old one."""
    assert len(name) == len(old)
    moved = {fnv32(b): b for b in HANDS + FEET + ('b__ROOT_bind__',)}
    ours = {fnv32(b) for b in rig.names}
    tracks = [row for row in _raw(clip) if not (row[0] in moved and row[5] >= 14 or row[0] in ours and row[5] in (1, 2))]
    tracks += _hands_and_feet(rig, poses, belly)
    for bone in rig.names:
        if bone == 'b__ROOT__' or bone.endswith('_slot') or bone in bulges:
            continue
        for part, rest, use, kind, pack in ((0, rig.place, 1, PLACES, pack_places), (1, rig.rot, 2, TURNS, pack_turns)):
            rows = [p[part][bone] for p in poses]
            if np.abs(np.array(rows) - rest[bone]).max() > 1e-5:
                tracks.append(_moving(bone, use, kind, pack, rows))
    for bone, rows in bulges.items():
        tracks.append(_moving(bone, 1, PLACES, pack_places, rows))

    def outer(data):
        """What comes before the tracks, with the targets that hands on a belly need."""
        parsed, _ = check_clip.parse(data)
        assert not parsed['others']
        at = 56 + 4 + len(old) + 4 + len(parsed['actor']) + 4
        end = at + 4 + sum(4 + 4 + len(actor) + 4 + len(bone) for _, _, actor, bone in parsed['targets'])
        codec = data.index(b'_pilC3S_')
        return (data[:at] + _targets() + data[end:codec - 4]).replace(old.encode(), name.encode())

    data = clip[clip.index(b'_pilC3S_'):]
    tick, count = struct.unpack_from('<fH', data, 16)
    texts = name.encode() + b'\0gravida\0'
    new = outer(clip) + _blob(tracks, texts, len(name), tick, count, _palette(clip))
    # The header only has the few tracks that we do not know.
    top = outer(header) + _blob(list(_raw(header)), texts, len(name), tick, count, _palette(header))
    for each in (new, top):
        check_clip.check(each, name)
    return new, top


def write(rig, template, name, poses, belly, bulges, sounds=(), seat=None):
    """The clip and its header. poses: (place, rot) per frame.

    belly: {hand: how firmly it follows the belly, per frame}. bulges: {bone: place per frame}.
    The template only lends its version, its flags and the length of a frame. seat: a clip of the
    game in which she sits, when she does here; it knows where the chair is.
    """
    tracks = []

    def places(bone, rows, use):
        tracks.append(_moving(bone, use, PLACES, pack_places, rows))

    def turns(bone, rows, use):
        tracks.append(_moving(bone, use, TURNS, pack_turns, rows))

    tracks += _hands_and_feet(rig, poses, belly, seat)
    for bone in rig.names:
        if bone == 'b__ROOT__' or bone.endswith('_slot') or bone.startswith('b__FM_'):
            continue
        place = [p[bone] for p, _ in poses]
        rot = [q[bone] for _, q in poses]
        if any(np.abs(p - rig.place[bone]).max() > 1e-5 for p in place):
            places(bone, place, 1)
        if any(np.abs(q - rig.rot[bone]).max() > 1e-5 for q in rot):
            turns(bone, rot, 2)
    for bone, rows in bulges.items():
        places(bone, rows, 1)

    tick, count = 1 / 30, len(poses)
    template = seat or template
    codec = template.index(b'_pilC3S_')
    # Everything ahead of the clip's name, with the length replaced.
    start = bytearray(template[:56])
    struct.pack_into('<f', start, 8, (count - 1) * tick)
    actors = ('x', CHAIR) if seat else ('x',)
    outer = (bytes(start) + _text(name) + _text('x') + struct.pack('<I', len(actors)) + b''.join(map(_text, actors))
             + _targets(bool(seat))
             + struct.pack('<I', len(sounds))
             + b''.join(struct.pack('<5If', 3, 16 + len(sound), i + 1, 0, 0, 0)[:16] + struct.pack('<f', second)
                        + _text(sound) for i, (second, sound) in enumerate(sounds))
             + template[codec - 12:codec - 4])  # part of every clip of this version
    texts = name.encode() + b'\0' + b'gravida\0'

    clip, header = (outer + _blob(rows, texts, len(name), tick, count) for rows in (tracks, []))
    check_clip.check(clip, name)
    check_clip.check(header, name)
    return clip, header
