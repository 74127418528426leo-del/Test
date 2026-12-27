from unittest import TestCase
import numpy as np
from score_check import compare


class ScoreChecks(TestCase):
    def test_inspect_every_bit(self):
        src=np.zeros((2,49152),dtype='<f4')
        src[1,270]=1.
        ids=[0,270]
        self.assertTrue(compare(src,ids,src.copy(),ids)['equal'])
        other=src.copy()
        other[1,30]=-0.
        result=compare(src,ids,other,ids)
        self.assertFalse(result['equal'])
        self.assertEqual(result['identical_ids'],2)
        self.assertEqual(result['identical_scores'],98303)
        other[1,30]=np.nan
        with self.assertRaises(ValueError):compare(src,ids,other,ids)
        with self.assertRaises(ValueError):compare(src,ids,src,[0,0])
        with self.assertRaises(ValueError):compare(src,ids,src[:1],ids)
