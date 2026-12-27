"""Read and write body meshes (GEOM) without losing anything."""
import struct

import numpy as np

# Vertex fields by their number in the file.
POSITION, NORMAL, UV, BONES, WEIGHTS, TANGENT, TAG = 1, 2, 3, 4, 5, 6, 7
KNOWN = {POSITION: ('<f4', 3), NORMAL: ('<f4', 3), UV: ('<f4', 2), BONES: ('u1', 4),
         WEIGHTS: ('u1', 4), TANGENT: ('<f4', 3), TAG: ('u1', 4)}


class Geom:
    """Vertex fields are arrays in self.fields, as (kind, values) in file order.

    What follows the faces is kept as it is. It refers to vertices by number,
    so existing vertices must keep theirs; new ones go to the end.
    """

    def __init__(self, data):
        self.start, self.size = data.index(b'GEOM'), len(data)
        cursor = self.start + 16
        shader, = struct.unpack_from('<I', data, cursor)
        cursor += 4
        if shader:
            cursor += 4 + struct.unpack_from('<i', data, cursor)[0]
        cursor += 8  # merge group and sort order
        self.head = data[:cursor]
        count, kinds = struct.unpack_from('<2i', data, cursor)
        cursor += 8
        self.formats = [struct.unpack_from('<iiB', data, cursor + 9 * i) for i in range(kinds)]
        cursor += 9 * kinds
        layout = [('f{}'.format(i), *KNOWN[kind]) for i, (kind, _, _) in enumerate(self.formats)]
        dtype = np.dtype(layout)
        if [dtype[i].itemsize for i in range(kinds)] != [size for _, _, size in self.formats]:
            raise ValueError('unknown vertex layout')
        table = np.frombuffer(data, dtype, count, cursor)
        cursor += table.nbytes
        self.fields = [(kind, table['f{}'.format(i)].copy())
                       for i, (kind, _, _) in enumerate(self.formats)]
        self.dtype = dtype
        parts, size, points = struct.unpack_from('<iBi', data, cursor)
        if parts != 1 or size != 2:
            raise ValueError('unknown face layout')
        cursor += 9
        self.faces = np.frombuffer(data, '<u2', points, cursor).reshape(-1, 3).astype(int)
        self.tail = data[cursor + 2 * points:]

    def get(self, kind, which=0):
        return [values for k, values in self.fields if k == kind][which]

    def data(self):
        count = len(self.fields[0][1])
        if count > 0xFFFF:
            raise ValueError('too many vertices')
        table = np.zeros(count, self.dtype)
        for i, (_, values) in enumerate(self.fields):
            table['f{}'.format(i)] = values
        mesh = (struct.pack('<2i', count, len(self.formats))
                + b''.join(struct.pack('<iiB', *f) for f in self.formats) + table.tobytes()
                + struct.pack('<iBi', 1, 2, self.faces.size)
                + self.faces.astype('<u2').tobytes())
        result = bytearray(self.head + mesh + self.tail)
        # The sizes in front of the mesh cover everything that follows.
        grown = len(result) - self.size
        for at in (self.start - 4, self.start + 8):
            struct.pack_into('<I', result, at, struct.unpack_from('<I', result, at)[0] + grown)
        return bytes(result)

    def stitches(self):
        """{vertex: second UVs of every vertex at its position}, for shapes to meet at seams."""
        return self._read_stitches()[0]

    def _read_stitches(self):
        count, = struct.unpack_from('<i', self.tail)
        cursor, result = 4, {}
        for _ in range(count):
            vertex, size = struct.unpack_from('<2i', self.tail, cursor)
            result[vertex] = np.frombuffer(self.tail, '<f4', 2 * size, cursor + 8).reshape(-1, 2)
            cursor += 8 + 8 * size
        return result, cursor

    def bones(self):
        """Hashes of the bone names, in the order the vertices count them."""
        version, = struct.unpack_from('<I', self.head, self.start + 4)
        cursor = self._read_stitches()[1]
        for size in (6, 66 if version >= 14 else 63):  # seams, then slots
            cursor += 4 + size * struct.unpack_from('<i', self.tail, cursor)[0]
        count, = struct.unpack_from('<i', self.tail, cursor)
        return struct.unpack_from('<{}I'.format(count), self.tail, cursor + 4)

    def add_stitches(self, new):
        old, end = self._read_stitches()
        rows = b''.join(struct.pack('<2i', vertex, len(uvs)) + np.asarray(uvs, '<f4').tobytes()
                        for vertex, uvs in new.items())
        self.tail = (struct.pack('<i', len(old) + len(new)) + self.tail[4:end] + rows
                     + self.tail[end:])
