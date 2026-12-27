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

    def test_identical_scores_inconsistent_argmax(self):
        r=self.doc['runs'][0]['results']['packed']
        r['samples'][0]['ids'][0]^=1
        r['top_matches']-=1
        r['tests']['all_choices']=False
        with self.assertRaises(ValueError):
            validate(self.doc,self.profile)

    def test_cross_cpu_control_uses_identical_inputs(self):
        from strict_audit import cross_cpu
        intel=self.doc['runs'][-1]['reference']
        amd=read(E,'bpe.json')['runs'][0]['reference']
        cross_cpu(intel,amd)
        amd['inputs'][0][1]+=1
        with self.assertRaises(ValueError):
            cross_cpu(intel,amd)
