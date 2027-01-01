"""Reads the header of a clip strictly, the way the game does, so a stray byte shows up here first."""
import struct


def parse(data):
    at = [56]

    def number():
        value, = struct.unpack_from('<I', data, at[0])
        at[0] += 4
        return value

    def text():
        size = number()
        assert size < 300, 'text of {} letters at {}'.format(size, at[0] - 4)
        at[0] += size
        return data[at[0] - size:at[0]].decode('ascii')

    out = {'name': text(), 'actor': text(), 'others': [text() for _ in range(number())], 'targets': [], 'events': []}
    for _ in range(number()):
        chain, slot = struct.unpack_from('<2H', data, at[0])
        at[0] += 4
        out['targets'].append((chain, slot, text(), text()))
    for _ in range(number()):
        kind, size = number(), number()
        out['events'].append((kind, size))
        at[0] += size
    return out, at[0]


def check(data, name=None):
    out, end = parse(data)
    codec = data.index(b'_pilC3S_')
    size, = struct.unpack_from('<I', data, codec - 4)
    assert size == len(data) - codec, 'length of the tracks'
    version, = struct.unpack_from('<I', data)
    assert codec - 4 - end == {14: 0, 18: 8}[version], 'header ends at {}, tracks start at {}'.format(end, codec)
    assert name is None or out['name'] == name, out['name']
    out['gap'] = codec - 4 - end
    return out
