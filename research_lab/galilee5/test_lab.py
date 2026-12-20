"""Temporary fixtures test failure behavior and can never enter the report branch."""
import copy
import io
import json
import math
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout
from statistics import mean
from xml.etree import ElementTree
from controller import new,advance,check_result
from policy import BASE, FIT, SEEDS, LOCKED, learn, memory, plan, decide, average, veto
from board import publish


class Lab(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.st=new(0)
        advance(self.st,0,self.root)

    def fixture(self,task,gain):
        b=copy.deepcopy(BASE[task['scene']])
        b['flags']=[]
        b['metrics']={k:min(100,v+gain) for k,v in b['metrics'].items()}
        b['score']=round(mean(b['metrics'].values()),3)
        active=task['cfg']['alpha']>0
        init=FIT['initial_sha256']
        weights=dict(base=init,active=FIT['adapted_sha256'] if active else init,
                     latent_sha256='1'*64,bf16=False)
        r=dict(task=task,weights=weights,native=b)
        if active:
            r['stock']=dict(b,sha256='2'*64)
        return r

    def batch(self,gain):
        n=len(self.st['timeline'])
        for k,t in self.st['tasks'].items():
            r=self.fixture(t,0 if k.endswith('-control') else gain)
            f=self.root/f'v5-{n}-{k}'
            f.mkdir()
            (f/'result.json').write_text(json.dumps(r))
        advance(self.st,n*3100,self.root)

    def test_frozen_starter(self):
        self.assertAlmostEqual(average(BASE),66.1223333,5)
        self.assertEqual(len(memory(self.st)),11)
        self.assertFalse(set(SEEDS.values())&set(LOCKED.values()))
        self.assertTrue(FIT['eligible'])
        self.assertTrue(all(v['gain_db']>0 for v in FIT['holdout'].values()))

    def test_ignore_failures(self):
        with redirect_stdout(io.StringIO()):
            advance(self.st,10,self.root)
            self.assertTrue(all(t['cfg']['guidance']==0 for t in self.st['tasks'].values()))
            advance(self.st,20,self.root)
        self.assertFalse(self.st['tasks'])
        self.assertEqual(self.st['leaders'],BASE)

    def test_learn_and_stop(self):
        prev=self.st['tasks']
        self.batch(0)
        self.assertNotEqual(prev,self.st['tasks'])
        self.assertEqual(len(memory(self.st)),17)
        self.batch(0)
        self.batch(0)
        self.assertEqual(self.st['phase'],'done')
        self.assertFalse(self.st['tasks'])
        self.assertEqual(self.st['leaders'],BASE)

    def test_quarantine(self):
        t=self.st['tasks']['Boat']
        r=self.fixture(t,4)
        check_result(r,t)
        r['weights']['active']=r['weights']['base']
        with self.assertRaises(ValueError):
            check_result(r,t)
        b=BASE['Boat']
        for field,value in [('window_distance',0),('head_coverage',0),('action_margin',-8),
                            ('head_similarity',.1),('late_change',0)]:
            probe=copy.deepcopy(self.fixture(t,8)['native'])
            probe['vision'][field]=value
            self.assertNotEqual(decide(b,probe,None),'pass')
        for k in ['blur','repeat or freeze','weak local action','cut or severe discontinuity']:
            self.assertNotEqual(decide(b,dict(r['native'],flags=[k]),None),'pass')

    def test_confirm_only_on_holdout(self):
        self.batch(8)
        for _ in range(3):
            self.batch(0)
        self.assertEqual(self.st['phase'],'verify')
        self.assertEqual(len(self.st['tasks']),6)
        self.assertEqual(self.st['timeline'][-1]['confirmed'],average(BASE))
        for s in SEEDS:
            p=self.st['tasks']
            self.assertEqual(p[s+'-control']['seed'],p[s+'-test']['seed'])
            self.assertEqual(p[s+'-control']['seed'],LOCKED[s])
        self.batch(8)
        self.assertEqual(self.st['phase'],'done')
        self.assertTrue(all(v=='pass' for v in self.st['verified'].values()))
        self.assertGreater(self.st['timeline'][-1]['confirmed'],average(BASE))
        publish(self.st,self.root,'test/lab','1','x')
        ElementTree.parse(self.root/'chart-5.svg')

    def test_discard_when_holdout_fails(self):
        self.batch(8)
        for _ in range(4):
            self.batch(0)
        self.assertEqual(self.st['phase'],'done')
        self.assertEqual(self.st['timeline'][-1]['confirmed'],average(BASE))

    def test_prior_errors_penalized(self):
        s=memory(self.st)
        mdl=learn(s)
        self.assertLess(mdl('Boat',s[3][1])[0],mdl('Boat',s[1][1])[0])


if __name__=='__main__':
    unittest.main()
