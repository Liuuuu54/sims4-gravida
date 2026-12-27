"""Write deformer maps and .package files."""
import struct
import zlib

import numpy as np


def used_bounds(*arrays):
    """Smallest (left, right, top, bottom) box holding data in any array."""
    used = np.argwhere(np.any([(np.abs(a) > 1e-4).any(axis=2) for a in arrays], axis=0))
    (top, left), (bottom, right) = used.min(axis=0), used.max(axis=0)
    return int(left), int(right), int(top), int(bottom)


def deformer_map(skin, robe, is_normals, age_gender, physique, bounds):
    """Encode full-size (height, width, 3) delta arrays as a version 7 map.

    A slider's shape and normal maps must share the same bounds. If they
    differ, the game silently drops every body morph on the Sim.
    """
    height, width = skin.shape[:2]
    left, right, top, bottom = bounds
    limit = float(max(np.abs(skin).max(), np.abs(robe).max())) + 0.01

    def encode(values):
        crop = values[top:bottom + 1, left:right + 1]
        pixels = np.rint((crop + limit) / (2 * limit) * 255).astype(np.uint8)
        pixels[np.abs(crop) <= 1e-4] = 0x80
        return pixels

    rows = np.concatenate([encode(skin), encode(robe)], axis=2)
    body = b''.join(struct.pack('<HBB', 4 + row.size, 0, 0) + row.tobytes() for row in rows)
    header = struct.pack('<5I2B4IB4fi', 7, width * 2, height, age_gender, 1, physique,
                         int(is_normals), left, right, top, bottom, 0,
                         -limit, 2 * limit, -limit, 2 * limit, len(body))
    return header + body


def write_package(path, resources):
    """Write {(type, group, instance): data} as a DBPF 2.1 package."""
    blobs, index, offset = [], [], 96
    for (kind, group, instance), data in sorted(resources.items()):
        packed = zlib.compress(data, 9)
        index.append(struct.pack(
            '<7I2H', kind, group, instance >> 32, instance & 0xFFFFFFFF,
            offset, len(packed) | 0x80000000, len(data), 0x5A42, 1))
        blobs.append(packed)
        offset += len(packed)
    table = struct.pack('<I', 0) + b''.join(index)
    header = bytearray(96)
    header[:4] = b'DBPF'
    struct.pack_into('<2I', header, 4, 2, 1)
    struct.pack_into('<I', header, 36, len(index))
    struct.pack_into('<I', header, 44, len(table))
    struct.pack_into('<I', header, 60, 3)
    struct.pack_into('<Q', header, 64, offset)
    with open(path, 'wb') as handle:
        handle.write(bytes(header) + b''.join(blobs) + table)
