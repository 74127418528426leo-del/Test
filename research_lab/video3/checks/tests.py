"""Fast tests for motion behavior, geometry, phase signs, and frozen-weight I/O."""
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from models import (detail_model, motion_model, load, HERE, reflect, mix,
                    fuse, features, correction, fields, reconstruct, v2_mix)
from evaluate import degrade, intervals, context, measure


class Invariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.detail, cls.motion = detail_model(), motion_model()
        for kind, model in [('detail', cls.detail), ('motion', cls.motion)]:
            load(model, HERE/'weights'/f'{kind}.npz')
            assert all(torch.isfinite(p).all() for p in model.parameters())
        x, y = np.meshgrid(np.arange(114), np.arange(204))
        cls.a = ((x*2 + y*5) % 255).astype(np.uint8)
        cls.b = np.roll(cls.a, 2, axis=1)

    def test_flip_phase(self):
        x = torch.randn(8, 12, 20)
        f = reflect(x, [1, 2])
        self.assertTrue(torch.equal(reflect(f, [1, 2]), x))
        for k in range(8):
            self.assertTrue(torch.equal(f[k], (-1 if k in (3,4,6,7) else 1)*x[k].flip([0,1])))

    def test_no_neighbors(self):
        x = features(self.a)
        self.assertEqual(x[2:].abs().max().item(), 0)
        self.assertEqual(correction(self.detail, x).shape, (510, 285))

    def test_known_time(self):
        p = fields(self.a, self.b)
        for t, expected in [(0, self.a), (1, self.b)]:
            np.testing.assert_array_equal(v2_mix(self.a, self.b, p, t), expected)

    def test_fusion(self):
        w, residual = fuse(torch.randn(1, 7, 12, 18), torch.zeros(1, 12, 18))
        self.assertTrue(torch.allclose(w.sum(1), torch.ones_like(residual)))
        self.assertTrue((w >= 0).all() and (residual.abs() <= 8).all())

    def test_static_tone(self):
        gray = np.full((204,114), 120, np.uint8)
        large = reconstruct(gray, self.detail, gray, gray)
        mid = mix(self.motion, gray, gray, fields(gray,gray), 1/3, large, large)
        self.assertLessEqual(float(np.abs(large.astype(float)-120).max()), 3)
        self.assertLessEqual(float(np.abs(mid.astype(float)-120).max()), 4)

    def test_windows(self):
        hi, lo = degrade([np.zeros((512,288), np.uint8)])
        self.assertEqual(lo[0].shape, (204,114))
        self.assertEqual(hi[0].shape, (510,285))
        self.assertEqual(context(hi, 0), (None,None))
        cases = list(intervals(9, 3))
        self.assertEqual(len(cases), 12)
        for a, b, y, t in cases:
            self.assertTrue(a < y < b)
            self.assertAlmostEqual((1-t)*a+t*b, y)

    def test_identity(self):
        result = measure([self.a], [self.a])
        self.assertEqual(result['mae'], 0)
        self.assertAlmostEqual(result['ssim'], 1, places=4)


if __name__ == '__main__':
    unittest.main()
