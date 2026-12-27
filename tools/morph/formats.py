"""Readers for the Sims 4 resources needed to preview body morphs offline."""
import glob
import os
import struct
import zlib

import numpy as np

DMAP_TYPE = 0xDB43E069


def fnv64(text):
    value = 0xCBF29CE484222325
    for byte in text.lower().encode('ascii'):
        value = (value * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
        value ^= byte
    return value


def package_entries(handle):
    header = handle.read(96)
    count = struct.unpack_from('<I', header, 36)[0]
    offset = (struct.unpack_from('<Q', header, 64)[0]
              or struct.unpack_from('<I', header, 40)[0])
    handle.seek(offset)
    flags = struct.unpack('<I', handle.read(4))[0]
    constant = {i: struct.unpack('<I', handle.read(4))[0]
                for i in range(3) if flags >> i & 1}
    for _ in range(count):
        kind, group, high = [
            constant[i] if i in constant else struct.unpack('<I', handle.read(4))[0]
            for i in range(3)]
        low, start, size, _ = struct.unpack('<4I', handle.read(16))
        compression = struct.unpack('<HH', handle.read(4))[0] if size >> 31 else 0
        yield kind, group, high << 32 | low, start, size & 0x7FFFFFFF, compression


def find_resource(game, kind, instance, pack=None):
    """Return a client resource, preferring patched (Delta) data."""
    delta, full = ('Delta/' + pack, pack) if pack else ('Data/Client',) * 2
    packages = (sorted(glob.glob(os.path.join(game, delta, 'ClientDelta*.package')))
                + sorted(glob.glob(os.path.join(game, full, 'ClientFull*.package'))))
    for path in packages:
        with open(path, 'rb') as handle:
            for entry in list(package_entries(handle)):
                if entry[0] == kind and entry[2] == instance and entry[4]:
                    handle.seek(entry[3])
                    data = handle.read(entry[4])
                    if entry[5] == 0x5A42:
                        data = zlib.decompress(data)
                    if data:
                        return data, os.path.basename(path)
    raise LookupError('resource {:#x}:{:#018x} not found'.format(kind, instance))


class DeformerMap:
    """Per-pixel position deltas addressed by a mesh's second UV set."""

    def __init__(self, data):
        version, doubled_width, self.height, self.age_gender = struct.unpack_from('<4I', data)
        position = 16
        if version > 5:
            position += 4
        self.physique, self.is_normals = data[position], data[position + 1]
        position += 2
        self.min_col, self.max_col, self.min_row, self.max_row = struct.unpack_from(
            '<4I', data, position)
        position += 16
        robe = data[position]
        position += 1
        low, span = robe_low, robe_span = (-0.75, 1.5) if self.is_normals else (-0.2, 0.4)
        if version > 6:
            low, span = robe_low, robe_span = struct.unpack_from('<2f', data, position)
            position += 8
            if robe == 0:
                robe_low, robe_span = struct.unpack_from('<2f', data, position)
                position += 8
        total = struct.unpack_from('<i', data, position)[0]
        position += 4
        self.width = doubled_width // 2
        columns = self.max_col - self.min_col + 1
        rows = self.max_row - self.min_row + 1
        pixels = np.full((rows, columns, 3), 0x80, np.uint8)
        # Loose clothing such as skirts follows a second "robe" channel.
        robes = pixels.copy()
        for row in range(rows if total else 0):
            size, compression = struct.unpack_from('<HB', data, position)
            end = position + size
            if compression != 2:
                channel = data[position + 3]  # 0 present, 1 dropped, 2 same as skin
                stride = 6 if channel == 0 else 3
                if compression == 0:
                    raw = np.frombuffer(data, np.uint8, columns * stride, position + 4)
                    pixels[row] = raw.reshape(columns, stride)[:, :3]
                    if channel == 0:
                        robes[row] = raw.reshape(columns, stride)[:, 3:]
                else:
                    cursor = position + 5 + 4 * data[position + 4]
                    column = 0
                    while column < columns and cursor < end:
                        run = data[cursor]
                        pixels[row, column:column + run] = list(data[cursor + 1:cursor + 4])
                        if channel == 0:
                            robes[row, column:column + run] = list(data[cursor + 4:cursor + 7])
                        column += run
                        cursor += 1 + stride
                if channel == 2:
                    robes[row] = pixels[row]
            position = end
        self.deltas = np.where(pixels == 0x80, 0.0, low + pixels / 255.0 * span)
        self.robe_deltas = np.where(robes == 0x80, 0.0, robe_low + robes / 255.0 * robe_span)

    def full(self, values):
        """Expand cropped deltas to the whole map."""
        result = np.zeros((self.height, self.width, 3))
        result[self.min_row:self.max_row + 1, self.min_col:self.max_col + 1] = values
        return result

    def sample(self, uv, mirrored):
        x = (np.abs(self.width * uv[:, 0]) - self.min_col - 0.5).astype(int)
        y = (self.height * uv[:, 1] - self.min_row - 0.5).astype(int)
        inside = ((x >= 0) & (x < self.deltas.shape[1])
                  & (y >= 0) & (y < self.deltas.shape[0]))
        result = np.zeros((len(uv), 3))
        result[inside] = self.deltas[y[inside], x[inside]]
        result[mirrored, 0] *= -1
        return result


class BodyMesh:
    def __init__(self, data):
        cursor = data.index(b'GEOM') + 16
        shader, = struct.unpack_from('<I', data, cursor)
        cursor += 4
        if shader:
            cursor += 4 + struct.unpack_from('<i', data, cursor)[0]
        cursor += 8
        count, elements = struct.unpack_from('<2i', data, cursor)
        cursor += 8
        fields = []
        uv_sets = 0
        for index in range(elements):
            kind, _, size = struct.unpack_from('<iiB', data, cursor)
            cursor += 9
            if kind in (1, 2):
                fields.append(({1: 'position', 2: 'normal'}[kind], '<f4', 3))
            elif kind == 3:
                fields.append(('uv{}'.format(uv_sets), '<f4', 2))
                uv_sets += 1
            elif kind == 7:
                fields.append(('tag', '<u4'))
            else:
                fields.append(('skip{}'.format(index), 'V{}'.format(size)))
        vertices = np.frombuffer(data, np.dtype(fields), count, cursor)
        cursor += vertices.nbytes + 4
        index_size = data[cursor]
        points, = struct.unpack_from('<i', data, cursor + 1)
        self.faces = np.frombuffer(data, '<u{}'.format(index_size), points,
                                   cursor + 5).reshape(-1, 3).astype(int)
        self.positions = vertices['position'].astype(float)
        self.uv1 = vertices['uv1'].astype(float)
        self.weights = np.minimum((vertices['tag'] >> 8 & 0xFF) / 64.0, 1.0)
        # Vertices split along UV seams share a position and must move together.
        _, self.weld = np.unique(self.positions.round(5), axis=0, return_inverse=True)
        self.weld = self.weld.ravel()

    def morph(self, deformer, weight):
        delta = deformer.sample(self.uv1, self.positions[:, 0] < 0)
        return self.positions - self.average(delta * self.weights[:, None]) * weight

    def average(self, values):
        total = np.zeros((self.weld.max() + 1, 3))
        np.add.at(total, self.weld, values)
        return (total / np.bincount(self.weld)[:, None])[self.weld]


class MergedMesh(BodyMesh):
    """Several body parts treated as one model, e.g. top, bottom and feet."""

    def __init__(self, parts):
        offsets = np.cumsum([0] + [len(p.positions) for p in parts])
        self.faces = np.concatenate([p.faces + o for p, o in zip(parts, offsets)])
        self.positions = np.concatenate([p.positions for p in parts])
        self.uv1 = np.concatenate([p.uv1 for p in parts])
        self.weights = np.concatenate([p.weights for p in parts])
        _, self.weld = np.unique(self.positions.round(4), axis=0, return_inverse=True)
        self.weld = self.weld.ravel()


CASPART_TYPE = 0x034AEECB
GEOM_TYPE = 0x015A1849


def read_entry(handle, entry):
    handle.seek(entry[3])
    data = handle.read(entry[4])
    return zlib.decompress(data) if entry[5] == 0x5A42 else data


def _caspart_name(data):
    length, start = data[12], 13
    if length & 0x80:
        length, start = (length & 0x7F) | data[13] << 7, 14
    return data[start:start + length].decode('utf-16-be', 'replace')


def find_casparts(game, pack, matches):
    """Return {name: most detailed mesh} for body parts of one pack."""
    keys, meshes = {}, {}
    folders = ('Data/Client',) if pack == 'BG' else (pack, 'Delta/' + pack)
    paths = [p for f in folders for p in glob.glob(os.path.join(game, f, 'Client*Build*.package'))]
    for path in paths:
        with open(path, 'rb') as handle:
            for entry in list(package_entries(handle)):
                if entry[0] != CASPART_TYPE or entry[4] < 40:
                    continue
                data = read_entry(handle, entry)
                name = _caspart_name(data) if len(data) > 40 else ''
                if matches(name):
                    start = 8 + struct.unpack_from('<I', data, 4)[0]
                    keys[name] = [struct.unpack_from('<QII', data, start + 1 + 16 * i)
                                  for i in range(data[start])]
    wanted = {k[0] for group in keys.values() for k in group if k[2] == GEOM_TYPE}
    for path in paths + glob.glob(os.path.join(game, 'Data/Client/Client*Build*.package')):
        with open(path, 'rb') as handle:
            for entry in list(package_entries(handle)):
                if entry[0] == GEOM_TYPE and entry[2] in wanted and entry[4]:
                    meshes.setdefault((entry[2], entry[1]), read_entry(handle, entry))
    result = {}
    for name, group in keys.items():
        found = [BodyMesh(meshes[i, g]) for i, g, k in group
                 if k == GEOM_TYPE and (i, g) in meshes]
        if found:
            result[name] = max(found, key=lambda mesh: len(mesh.positions))
    return result
