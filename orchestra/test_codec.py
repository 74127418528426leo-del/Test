import itertools
import unittest
import numpy as np

import codec
import corpus
import questions
import stats


class CodecTests(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(11)
        self.x = self.rng.normal(size=(33, 128)).astype("f")

    def test_stored_values_and_lengths(self):
        x = self.rng.normal(size=(1031, 128)).astype("f")
        x[:3] = 0
        x[4] = 1e-12
        for b in codec.BITS:
            data = codec.encode(x, b)
            expect = codec.restore(*codec.quantize(x, b), b)
            self.assertEqual(len(data), 9+x.size*b//8+2*x.size//64)
            np.testing.assert_array_equal(codec.decode(data, x.shape), expect)
            self.assertTrue(np.isfinite(expect).all())

    def test_raw(self):
        x = self.x[0]
        np.testing.assert_array_equal(codec.decode(codec.encode(x, 0), x.shape), x)

    def test_invalid_payloads(self):
        payload = codec.encode(self.x, 4)
        for data in (b"", payload[:8], payload[:-1], payload+b"!", bytes([7])+payload[1:]):
            with self.assertRaises(ValueError):
                codec.decode(data, self.x.shape)
        with self.assertRaises(ValueError):
            codec.decode(payload, (33, 64))
        with self.assertRaises(ValueError):
            codec.encode(self.x[:, :63], 4)
        self.x[1, 4] = np.nan
        with self.assertRaises(ValueError):
            codec.encode(self.x, 3)

    def test_identity_feedback(self):
        initial = self.x.copy()
        h = codec.factor(np.eye(128))
        self.assertEqual(codec.encode(self.x, 4, h), codec.encode(self.x, 4))
        np.testing.assert_array_equal(self.x, initial)

    def test_correlated_inputs(self):
        latent = self.rng.normal(size=(256, 8))
        x = latent @ self.rng.normal(size=(8, 128)) + 0.05*self.rng.normal(size=(256, 128))
        h = codec.factor(x.T @ x)
        def loss(u):
            w = codec.decode(codec.encode(self.x, 4, u), self.x.shape)
            return np.linalg.norm(x @ (w-self.x).T)
        self.assertLess(loss(h), loss(None))

    def test_allocation_vs_exhaustive(self):
        n = {"a": 64, "b": 192, "c": 128}
        for _ in range(20):
            d = {k: {j: float(self.rng.random()) for j in [3, 4, 5]} for k in n}
            cap = sum(n.values())*4
            all_plans = [dict(zip(n, bs)) for bs in itertools.product(*[d[k] for k in n])]
            def cost(p):
                return sum(n[k]*p[k] for k in n)
            def score(p):
                return sum(d[k][p[k]] for k in n)
            got = codec.allocate(d, n, 4)
            self.assertLessEqual(cost(got), cap)
            self.assertAlmostEqual(score(got), min(score(p) for p in all_plans if cost(p) <= cap))

    def test_bad_budget(self):
        for value in [np.nan, 1.0]:
            with self.assertRaises(ValueError):
                codec.allocate({"x": {5: value}}, {"x": 64}, 4)


class AuditTests(unittest.TestCase):
    def test_validation_only(self):
        rows = {k: dict(kl_nats=i, ppl=10) for i, k in enumerate("xyz")}
        self.assertEqual(stats.select("xyz", rows, dict(x=8, y=4, z=4), 4), "y")

    def test_paired_screen(self):
        rows = [[2., .2, .0, 1.]]*12
        self.assertTrue(stats.passes(stats.compare(rows, rows)))
        self.assertFalse(stats.passes(stats.compare(rows, [[2.05, .2, .01, .98]]*12)))
        self.assertFalse(stats.passes(stats.compare(rows, [[2., .18, .01, .99]]*12)))
        with self.assertRaises(ValueError):
            stats.compare(rows, rows[:-1])

    def test_equal_accuracy_can_hide_changes(self):
        delta = questions.changes(np.array([1, 1]), np.array([1, 0]), np.array([0, 1]))
        self.assertEqual((delta["lost"], delta["gained"], delta["switches"]), (1, 1, 2))

    def test_split_leakage(self):
        with self.assertRaises(ValueError):
            corpus.disjoint([[1, 2]], [[1, 2]])
