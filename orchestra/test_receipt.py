import copy
import unittest
from strict_audit import E,read,validate


@unittest.skipUnless((E/'strict.json').exists(),'requires completed CPU results')
class TestReceipts(unittest.TestCase):
    def setUp(self):
        self.doc=read(E,'strict.json')
        self.profile=read(E,'adaptive.json')

    def test_account_for_every_byte(self):
        p=copy.deepcopy(self.profile)
        p['metadata_and_index_bytes']-=1
        with self.assertRaises(ValueError):
            validate(self.doc,p)

    def test_different_scores_hidden_by_same_top_token(self):
        sample=self.doc['runs'][0]['results']['packed']['scores']
        sample['identical']-=1
        with self.assertRaises(ValueError):
            validate(self.doc,self.profile)

    def test_cherry_picked_speed(self):
        r=self.doc['runs'][0]['results']['packed']
        r['generated_s']*=10
        r['generation_speedup']*=10
        with self.assertRaises(ValueError):
            validate(self.doc,self.profile)

    def test_cannot_promote_by_flipping_a_flag(self):
        r=self.doc['runs'][0]['results']['packed']
        r['joint_on_sample']=not r['joint_on_sample']
        with self.assertRaises(ValueError):
            validate(self.doc,self.profile)
