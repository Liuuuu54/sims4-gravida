"""Read the game's skeletons and add the belly bones to them."""
import struct

from bones import BONES, HASHES, HELD, HOLD, LENT, OLD, PARENTS, fnv32, rest

FLAGS = 0x1223C


def parse(data):
    """The bones of a skeleton, and what comes after them."""
    count, = struct.unpack_from('<I', data, 8)
    at, bones = 12, []
    for _ in range(count):
        floats = struct.unpack_from('<10f', data, at)
        size, = struct.unpack_from('<I', data, at + 40)
        name = data[at + 44:at + 44 + size].decode('ascii')
        at += 44 + size
        opposite, parent, name_hash, flags = struct.unpack_from('<iiII', data, at)
        at += 16
        bones.append(dict(name=name, floats=floats, opposite=opposite, parent=parent,
                          hash=name_hash, flags=flags))
    return bones, data[at:]


def _original(bones):
    """Without anything that was added here before."""
    ours = {bone[0] for bone in BONES.values()} | {HOLD}
    if any(bone['name'] == OLD.format(HELD[0]) for bone in bones):
        ours |= set(HELD)
    names = [bone['name'] for bone in bones]
    lent = {}
    for key, slot in LENT.items():
        ours_at = names.index(BONES[key][0]) if BONES[key][0] in names else -1
        if 0 <= ours_at < (names.index(slot) if slot in names else -1):
            lent[names.index(slot)] = ours_at
    bones = [dict(bone, opposite=lent.get(bone['opposite'], bone['opposite'])) for bone in bones]
    for now, before in lent.items():
        bones[before] = bones[now]
    bones = [bone for i, bone in enumerate(bones) if bone['name'] not in ours and i not in lent]
    old = {OLD.format(name): name for name in HELD}
    for bone in bones:
        if bone['name'] in old:
            bone['name'] = old[bone['name']]
            bone['hash'] = fnv32(bone['name'])
    return bones


def extend(data):
    """The same skeleton with the belly bones in it, or None if it is no adult body.

    Movements that play on top of others only reach as many bones as the game's own skeleton has. So the
    belly bones take the numbers of places on her legs, and those move to the end.
    """
    bones, tail = parse(data)
    bones = _original(bones)
    places = {bone['name']: i for i, bone in enumerate(bones)}
    if 'b__Spine0__' not in places or 'b__Pelvis__' not in places:
        return None
    lend = all(places.get(slot, 0) > places['b__Pelvis__'] for slot in LENT.values())
    first = {key: places[LENT[key]] if lend else len(bones) + i for i, key in enumerate(BONES)}
    slots = {first[key]: len(bones) + i for i, key in enumerate(BONES)} if lend else {}
    bones = [dict(bone, opposite=slots.get(bone['opposite'], bone['opposite'])) for bone in bones]
    bones += [bones[place] for place in slots]
    for key, (name, parent, opposite, *_) in BONES.items():
        bone = dict(name=name, floats=rest(key) + (0, 0, 0, 1, 1, 1, 1), flags=FLAGS,
                    opposite=first[opposite], parent=places[parent], hash=HASHES[key])
        if lend:
            bones[first[key]] = bone
        else:
            bones.append(bone)
    # Parents have to come first and the hips come late, so the slots move to the end as well. Others
    # know bones by their number, so something else stays behind in their place.
    hold = len(bones)
    up = PARENTS['b__Spine0__'] - PARENTS['b__Pelvis__']
    bones.append(dict(name=HOLD, floats=(-up, 0, 0, 0, -1, 0, 0, 1, 1, 1), flags=FLAGS, opposite=hold,
                      parent=places['b__Pelvis__'], hash=fnv32(HOLD)))
    held = [name for name in HELD if name in places]
    moved = {places[name]: len(bones) + i for i, name in enumerate(held)}
    for name in held:
        bone = bones[places[name]]
        bones.append(dict(bone, parent=hold, opposite=moved.get(bone['opposite'], bone['opposite'])))
        bone['name'] = OLD.format(name)
        bone['hash'] = fnv32(bone['name'])
    body = b''.join(
        struct.pack('<10fI', *bone['floats'], len(bone['name'])) + bone['name'].encode()
        + struct.pack('<iiII', bone['opposite'], bone['parent'], bone['hash'], bone['flags'])
        for bone in bones)
    return data[:8] + struct.pack('<I', len(bones)) + body + tail
