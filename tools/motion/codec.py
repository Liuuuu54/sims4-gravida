"""Pack and unpack the tracks of a clip: places (kind 18) and turns (kind 20)."""
import struct

PLACES, TURNS = 18, 20


def pack_places(rows):
    """[(tick, (x, y, z))] as (offset, scale, frames)."""
    values = [v for _, row in rows for v in row]
    offset = (min(values) + max(values)) / 2
    scale = max((max(values) - min(values)) / 2, 1e-5)
    frames = b''
    for tick, row in rows:
        signs = packed = 0
        for i, value in enumerate(row):
            signs |= (value < offset) << i
            packed |= min(int(round(abs(value - offset) / scale * 1023)), 1023) << 10 * i
        frames += struct.pack('<HHI', tick, signs, packed)
    return float(offset), float(scale), frames


def pack_turns(rows):
    """[(tick, (x, y, z, w))] as (offset, scale, frames)."""
    scale = max(abs(v) for _, row in rows for v in row)
    frames = b''
    for tick, row in rows:
        signs = sum((value < 0) << i for i, value in enumerate(row))
        frames += struct.pack('<6H', tick, signs, *(
            min(int(round(abs(value) / scale * 4095)), 4095) for value in row))
    return 0.0, float(scale), frames


def unpack(data, at, kind, offset, scale, count):
    rows = []
    for i in range(count):
        if kind == PLACES:
            tick, signs, packed = struct.unpack_from('<HHI', data, at + 8 * i)
            shares = [(packed >> 10 * k & 1023) / 1023 for k in range(3)]
        else:
            tick, signs, *numbers = struct.unpack_from('<6H', data, at + 12 * i)
            shares = [number / 4095 for number in numbers]
        rows.append((tick, tuple(offset + (-share if signs >> k & 1 else share) * scale
                                 for k, share in enumerate(shares))))
    return rows
