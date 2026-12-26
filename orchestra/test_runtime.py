from pathlib import Path
import unittest
import numpy as np

import codec
import runtime


class RuntimeTests(unittest.TestCase):
    def test_shapes(self):
        shapes = runtime.inventory()
        self.assertEqual(sum(int(np.prod(t)) for t in shapes.values()), 134515008)
        self.assertEqual(sum(len(s) == 2 for s in shapes.values()), 211)

    def test_rotate(self):
        rng = np.random.default_rng(1)
        x = rng.normal(size=(9, 64))
        phase = rng.normal(size=32)
        y = runtime.rotate(x, np.cos(phase), np.sin(phase))
        np.testing.assert_allclose(np.linalg.norm(x, axis=-1), np.linalg.norm(y, axis=-1))

    @unittest.skipUnless(Path(__file__).with_name("kernel.so").exists(), "compile kernel.cpp first")
    def test_native_dot(self):
        rng = np.random.default_rng(91)
        kernel = runtime.native()
        for b in codec.BITS:
            w = rng.standard_normal((1027, 576), dtype=np.float32)
            x = rng.standard_normal(576, dtype=np.float32)
            data = codec.encode(w, b)
            q = runtime.Projection(data, w.shape, kernel)
            dense = codec.decode(data, w.shape)
            self.assertLess(q.nbytes, dense.nbytes)
            np.testing.assert_array_equal(dense[1025], q[1025])
            np.testing.assert_allclose(dense @ x, q @ x, rtol=1e-5, atol=6e-5)
            with self.assertRaises(ValueError):
                q @ x[:200]
            with self.assertRaises(ValueError):
                runtime.Projection(data[:-1], w.shape, kernel)
