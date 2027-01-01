"""What the babies do, as clips that the game can play on top of anything else she does.

The game shows moods on a face the same way: a clip on a track of its own, with a mask that says which bones it
may move. We copy the machine that does it and give it our clips, our mask and another track."""
import glob
import os
import re
import struct

import numpy as np

import check_clip
import clip_writer
import stirs
from bones import BONES, CLIP, CLIP_HEADER, HUMAN_RIG, RIG, in_parent, rest
from codec import PLACES, pack_places
from formats import find_resource, fnv64, package_entries, read_entry
from rig import extend
from skeleton import Rig

MACHINE, MASK = 0x02D5DF13, 0x033260E3
MODEL, STATE = 0x21C56CD5C817266E, 'FacialOverlay'
TEMPLATE = 'a_facialOverlay_sad_x'
MASK_NAME = 'Trackmask_Gravida_Belly'
# Nobody but a fairy uses the first. She has wings there, so for her it is the one for faces.
TRACKS = {'': 'wingsoverlay', '_winged': 'facialoverlay'}
# How far a baby comes, of what stirs.py says. A big one brings a poke to 19 mm and a stretch to 27.
SIZES = {'_small': 0.32, '': 0.48, '_large': 0.65}  # the endings of the names, as in gravida/stir_data.py


def clip_name(stir):
    return 'a_gravida_stir_' + stir + '_x'


def mask(game, names):
    """One share for every bone of the game's skeleton, in its order: all of the belly bones and nothing else."""
    old, _ = find_resource(game, MASK, fnv64('Trackmask_Face'))
    count, = struct.unpack_from('<I', old, 24)
    assert len(old) == 40 + 4 * count, 'the mask has changed'
    ours = {bone[0] for bone in BONES.values()}
    assert ours <= set(names[:count]), 'a mask reaches no further than the skeleton of the game'
    return old[:40] + struct.pack('<{}f'.format(count), *(float(name in ours) for name in names[:count]))


def clip(template, name, belly):
    """The clip and its header. belly: {key: how far each bone moves in the world, per frame}."""
    count, tick = len(next(iter(belly.values()))), 1 / 30
    parsed, end = check_clip.parse(template)
    assert not parsed['targets'] and not parsed['events']
    start = bytearray(template[:56])
    struct.pack_into('<f', start, 8, (count - 1) * tick)
    outer = bytes(start) + clip_writer._text(name) + template[56 + 4 + len(parsed['name']):template.index(b'_pilC3S_') - 4]
    tracks = [clip_writer._moving(BONES[key][0], 1, PLACES, pack_places,
                                  [np.add(rest(key), in_parent(BONES[key][1], *row)) for row in rows])
              for key, rows in belly.items()]
    texts = name.encode() + b'\0gravida\0'
    found = [outer + clip_writer._blob(rows, texts, len(name), tick, count) for rows in (tracks, [])]
    for each in found:
        check_clip.check(each, name)
    return found


def machine(model, name, track):
    """The game's machine for faces, with every clip, mask and track replaced. Texts are found by their distance."""
    data = bytearray(model)
    swaps = [(rb'@ClipController\(clip=\w+, loop_count=#1\)', '@ClipController(clip={}, loop_count=#1)'.format(name)),
             (rb'Trackmask_\w+', MASK_NAME), (rb'facialoverlay', track)]
    for pattern, text in swaps:
        target = len(data)
        data += text.encode() + b'\0'
        data += bytes(-len(data) % 4)
        found = list(re.finditer(rb'(?<=\0)' + pattern + rb'\0', model))
        assert found, 'the model machine has changed'
        for match in found:
            users = [i for i in range(0, match.start(), 4) if struct.unpack_from('<I', model, i)[0] == match.start() - i]
            assert len(users) == 1, 'the model machine has changed'
            struct.pack_into('<I', data, users[0], target - users[0])
    return bytes(data)


def find_model(game):
    """The machine is in the simulation data, not with the clips."""
    for folder in ('Data/Simulation', 'Data/Client'):
        for path in sorted(glob.glob(os.path.join(game, folder, '*.package'))):
            with open(path, 'rb') as handle:
                for entry in list(package_entries(handle)):
                    if (entry[0], entry[2]) == (MACHINE, MODEL) and entry[4]:
                        return read_entry(handle, entry)
    raise SystemExit("The game's machine for faces was not found.")


def build(game):
    """{resource key: data} for the clips and the mask, and {name: machine} for each way to play them."""
    names = Rig(extend(find_resource(game, RIG, HUMAN_RIG)[0])).names
    template, _ = find_resource(game, CLIP, fnv64(TEMPLATE))
    found = {(MASK, 0, fnv64(MASK_NAME)): mask(game, names)}
    model, machines = find_model(game), {}
    for stir, score in stirs.stirs().items():
        for size, share in SIZES.items():
            belly, _ = stirs.frames(*score, size=share)
            name = clip_name(stir + size)
            found[CLIP, 0, fnv64(name)], found[CLIP_HEADER, 0, fnv64(name)] = clip(template, name, belly)
            for who, track in TRACKS.items():
                machines['stir_' + stir + size + who] = machine(model, name, track)
    return found, machines
