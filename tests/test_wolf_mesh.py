"""Run with numpy: python -m unittest tests/test_wolf_mesh.py"""
import os
import struct
import sys
import unittest
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'morph'))

from geom import BONES, NORMAL, POSITION, TAG, TANGENT, UV, WEIGHTS, Geom  # noqa: E402
from wolf_mesh import densify  # noqa: E402

FORMATS = ((POSITION, 1, 12), (NORMAL, 1, 12), (UV, 1, 8), (UV, 1, 8), (TAG, 3, 4),
           (BONES, 2, 4), (WEIGHTS, 2, 4), (TANGENT, 1, 12))
SIDE = 9


def sample():
    """A curved patch over the chest, cut along the middle like a UV seam."""
    rows, faces = [], []
    for half in (-1, 1):
        start = len(rows)
        for i in range(SIDE):
            for j in range(SIDE):
                x, y = half * i * 0.03, 1.2 + j * 0.05
                normal = np.array([x * 4, 0, 1]) / np.hypot(x * 4, 1)
                rows.append(struct.pack(
                    '<3f3f2f2f4B4B4B3f', x, y, 0.1 - 2 * x * x, *normal, x, y, half * (0.1 + i / 20),
                    j / 10, 0, 255, 0, 6, i, i + 1, 0, 0, 155, 100, 0, 0, 1, 0, 0))
        for i in range(SIDE - 1):
            for j in range(SIDE - 1):
                a = start + i * SIDE + j
                b, c, d = a + 1, a + SIDE, a + SIDE + 1
                faces += [(a, c, b), (b, c, d)] if half > 0 else [(a, b, c), (b, d, c)]
    stitches = b''.join(struct.pack('<2i4f', side * SIDE * SIDE + j, 2, 0.1, j / 10, 0.1, j / 10)
                        for side in (0, 1) for j in range(SIDE))
    tail = struct.pack('<i', 2 * SIDE) + stitches + b'the rest'
    body = (struct.pack('<2i', len(rows), len(FORMATS))
            + b''.join(struct.pack('<iiB', *f) for f in FORMATS) + b''.join(rows)
            + struct.pack('<iBi', 1, 2, 3 * len(faces)) + np.array(faces, '<u2').tobytes() + tail)
    mesh = b'GEOM' + struct.pack('<6I', 14, len(body), 52, 0, 0, 0) + body
    return bytes(40) + struct.pack('<I', len(mesh)) + mesh


def open_edges(geom):
    _, place = np.unique(geom.get(POSITION).round(5), axis=0, return_inverse=True)
    place = place.ravel()
    edges = Counter(frozenset(place[[f[i], f[i - 1]]]) for f in geom.faces for i in range(3))
    return Counter(edges.values())


class WolfMesh(unittest.TestCase):
    def setUp(self):
        self.raw = sample()
        self.before = Geom(self.raw)
        self.after = Geom(densify(Geom(self.raw)).data())

    def test_unchanged_mesh_is_written_back_exactly(self):
        self.assertEqual(self.before.data(), self.raw)

    def test_more_triangles_without_holes(self):
        self.assertGreater(len(self.after.faces), 2 * len(self.before.faces))
        self.assertEqual(open_edges(self.after)[1], open_edges(self.before)[1])
        self.assertEqual(set(open_edges(self.after)), {1, 2})

    def test_old_vertices_keep_their_numbers(self):
        for (_, old), (_, new) in zip(self.before.fields, self.after.fields):
            np.testing.assert_array_equal(old, new[:len(old)])

    def test_new_vertices_are_complete(self):
        self.assertEqual(set(self.after.get(WEIGHTS).sum(axis=1)), {255})
        np.testing.assert_allclose(np.linalg.norm(self.after.get(NORMAL), axis=1), 1, atol=1e-5)

    def test_faces_keep_their_direction(self):
        p, f = self.after.get(POSITION), self.after.faces
        facing = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        self.assertTrue((facing[:, 2] > 0).all())

    def test_new_points_follow_the_curve(self):
        new = self.after.get(POSITION)[len(self.before.get(POSITION)):]
        between = new[np.abs(np.abs(new[:, 0]) / 0.03 % 1 - 0.5) < 0.1]
        flat = 0.1 - 2 * (between[:, 0] ** 2 + 0.015 ** 2)
        self.assertTrue((between[:, 2] > flat).all())

    def test_seams_and_sizes_are_updated(self):
        stitches = self.after.stitches()
        self.assertGreater(len(stitches), 2 * SIDE)
        for vertex in stitches:
            self.assertAlmostEqual(self.after.get(POSITION)[vertex][0], 0, places=6)
        self.assertTrue(self.after.tail.endswith(b'the rest'))
        data = self.after.data()
        size, = struct.unpack_from('<I', data, self.after.start - 4)
        self.assertEqual(size, len(data) - self.after.start)


if __name__ == '__main__':
    unittest.main()
