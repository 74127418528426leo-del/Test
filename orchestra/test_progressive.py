import unittest
import numpy as np
from progressive import planes, recover


class Reversible(unittest.TestCase):
    def test_all_bf16_patterns(self):
        data = np.arange(65536, dtype="<u2").tobytes()
        for drop in range(6):
            exp, core, more, last = planes(data, drop)
            self.assertEqual(recover(exp, core+more+last, 65536), data)

    def test_approximation(self):
        data = np.arange(65536, dtype="<u2")
        for drop in range(2,6):
            exp, core, more, last = planes(data.tobytes(), drop)
            for bits, d in ((core,drop),(core+more,1)):
                coarse = np.frombuffer(recover(exp,bits,len(data)), "<u2")
                np.testing.assert_array_equal(coarse >> d,data >> d)
                self.assertEqual(coarse[0],0)
                self.assertEqual(coarse[32768],32768)

    def test_corruption(self):
        e,c,f,r = planes(bytes(1024),3)
        for ex, bits in [(e[:-1], c), (e, c[1:]), (e + b"extra", c), (e, b"")]:
            with self.assertRaises(ValueError):
                recover(ex, bits, 512)
