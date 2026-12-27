from itertools import permutations
import math
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from storage import rank
from storage import factors as ft


class FactorTests(unittest.TestCase):
    def test_distance_even_for_nan_and_negative_zero(self):
        a=np.arange(65536,dtype='<u2')
        for b in [a[::-1],np.zeros_like(a),np.roll(a,4721)]:
            self.assertEqual(a.tobytes(),ft.undo(ft.delta(a,b),b).tobytes())

    def test_prediction_uses_only_stored_factors(self):
        a=np.arange(64,dtype='f8').reshape(16,4)*.0123
        b=np.ones((4,64))*.331
        packet=ft.factors(a,b,3)
        p=ft.prediction(packet,16,64)
        self.assertEqual(p.shape,(16,64))
        self.assertTrue(np.all(p==p[:,:1]))
        self.assertRaises(ValueError,ft.prediction,packet,16,63)
        a.fill(0);b.fill(0)
        self.assertEqual(p.tobytes(),ft.prediction(packet,16,64).tobytes())


@unittest.skipUnless(shutil.which('g++'),'requires g++')
class MinorTests(unittest.TestCase):
    def test_exact_polynomial(self):
        rng=np.random.default_rng(409)
        with TemporaryDirectory() as td:
            det=rank.build(Path(td))
            for k in range(1,6):
                for _ in range(12):
                    a=rng.integers(0,65536,(k,k),dtype='<u2')
                    a[((a>>7)&255)==255]=1
                    # Independent exact integer arithmetic via the FP32 value.
                    values=(a.astype('<u4')<<16).view('<f4')
                    z=[[int(math.ldexp(float(v),133)) for v in row] for row in values]
                    expected=0
                    for perm in permutations(range(k)):
                        sign=(-1)**sum(perm[i]>perm[j] for i in range(k) for j in range(i+1,k))
                        expected+=sign*math.prod(z[i][perm[i]] for i in range(k))
                    self.assertEqual(det(a,k),expected%rank.P)
                    if k>1:
                        a[0]=a[-1]
                        self.assertEqual(det(a,k),0)
            self.assertEqual(det(np.array([0x7f80],dtype='<u2'),1),-1)
