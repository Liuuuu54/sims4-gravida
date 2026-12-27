"""Run with Python 3.12 and numpy; the probe tests use the game's Python 3.7."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'morph'))

from formats import DeformerMap
from writer import deformer_map, used_bounds


class SliderMapTest(unittest.TestCase):
    def test_shape_and_normals_share_bounds_and_round_trip(self):
        shape, normals = np.zeros((64, 32, 3)), np.zeros((64, 32, 3))
        shape[20:30, 4:10] = (0.01, -0.02, -0.1)
        normals[18:33, 2:15] = (0.3, 0.1, -0.5)
        bounds = used_bounds(shape, normals)
        self.assertEqual(bounds, (2, 14, 18, 32))
        decoded = [DeformerMap(deformer_map(a, a, n, 0x2078, 9, bounds))
                   for a, n in ((shape, False), (normals, True))]
        boxes = {(d.min_col, d.max_col, d.min_row, d.max_row) for d in decoded}
        self.assertEqual(boxes, {bounds})
        for original, result in zip((shape, normals), decoded):
            np.testing.assert_allclose(result.full(result.deltas), original, atol=0.003)
            np.testing.assert_allclose(result.full(result.robe_deltas), original, atol=0.003)


if __name__ == '__main__':
    unittest.main()
