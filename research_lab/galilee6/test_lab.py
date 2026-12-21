"""Deterministic selection and promotion tests using synthetic results in memory only."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import loop
import live
import lookahead
from policy import BASE, LOCKED, average
from rank import select, learn, CAL, bounds, features


def preview(s,i):
    return deepcopy(dict(loop.REFERENCE[s],cue=i))


def fake(task,approve=False):
    s=task['scene']
    r=preview(s,0)
    if approve:
        r['flags']=[]
        r['raw']['local_px']=max(.85,r['raw']['local_px'])
        r['metrics']['Palette']+=12
        r['score']=round(sum(r['metrics'].values())/len(r['metrics']),3)
    rec=dict(native=r,weights=dict(bf16=False,latent_sha256='a' if approve else 'b'))
    if task['pool']:
        rec['selection']=select(task,[preview(s,i) for i in task['pool']])
    return rec


class TestLab(unittest.TestCase):
    def setUp(self):
        self.st=loop.start(100)
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)
        self.step()

    def step(self,accept=None):
        if accept is None:
            loop.advance(self.st,100,self.folder)
        else:
            with patch('loop.receive',side_effect=lambda f,k,t:fake(t,accept(k))):
                loop.advance(self.st,100+len(self.st['timeline'])*600,self.folder)

    def test_controls(self):
        for s in BASE:
            self.assertIn('repeat or freeze', CAL[s]['reject_freeze'])
            loop.validate_forecast(CAL[s])
            self.assertEqual(bounds(s)['enabled'],CAL[s]['action_cos']>CAL[s]['shuffle']['action_cos']+.002)
            t=self.st['tasks'][s]
            a,b,c=[preview(s,i) for i in range(3)]
            a['unique']=1
            a['jepa']['action_cos']=1.
            b['raw']['local_px']=0.
            self.assertEqual(select(t,[a,b,c])['choice'],2)
            c['vision']['window_distance']=0
            self.assertIsNone(select(t,[a,b,c])['choice'])
            with self.assertRaises(ValueError):
                select(t,[a,b])

    def test_rejection_memory(self):
        self.step(lambda k:False)
        for s,t in self.st['tasks'].items():
            self.assertEqual(t['pool'],[3,4])
            self.assertEqual(len(t['memory']['observations']),4)
            self.assertTrue(t['memory']['feedback'])
        self.step(lambda k:False)
        self.assertFalse(self.st['tasks'])
        self.assertEqual(self.st['timeline'][-1]['confirmed'],average(BASE))

    def test_fresh_seed(self):
        self.step(lambda k:k.endswith('Boat'))
        self.assertNotIn('Boat',self.st['tasks'])
        self.assertEqual(self.st['timeline'][-1]['confirmed'],average(BASE))
        self.step(lambda k:False)
        self.assertEqual(set(self.st['tasks']),{'Boat-test','Boat-control'})
        for t in self.st['tasks'].values():
            self.assertFalse(t['pool'])
            self.assertEqual(t['seed'],LOCKED['Boat'])
        self.step(lambda k:k.endswith('test'))
        self.assertEqual(self.st['verified']['Boat'],'pass')
        self.assertGreater(self.st['timeline'][-1]['confirmed'],average(BASE))
        self.assertFalse(self.st['tasks'])

    def test_unconfirmed(self):
        self.step(lambda k:True)
        self.assertEqual(self.st['phase'],'verify')
        self.step(lambda k:False)
        self.assertEqual(self.st['timeline'][-1]['confirmed'],average(BASE))
        self.assertEqual(len(learn('Boat',self.st['attempts'])['observations']),4)
        self.assertFalse(self.st['tasks'])

    def test_no_evidence(self):
        self.step()
        self.assertFalse(self.st['tasks'])
        self.assertEqual(self.st['timeline'][-1]['confirmed'],average(BASE))

    def test_incomplete_forecast(self):
        with self.assertRaises(ValueError):
            loop.validate_forecast(CAL['Boat']['freeze'])

    def test_still_bias(self):
        self.assertTrue(bounds('Embrace')['still_bias'])
        self.assertEqual(features('Embrace',3.,1.,.9,1.)[1],0.)
        self.assertGreater(features('Boat',2.,1.,.9,1.)[1],0.)

    def test_live_probe_is_separate(self):
        self.st=loop.start(100)
        self.st.update(phase='diagnostic',diagnostic=True)
        self.step()
        data={}
        self.assertTrue(live.mutate(data,live.plan(self.st),True))
        self.assertEqual(list(data['jobs']),['v6-1-Compass'])
        self.step(lambda k:True)
        self.assertTrue(live.mutate(data,live.plan(self.st)))
        self.assertEqual(data['phase'],'done')
        self.assertEqual(data['confirmed'],average(BASE))
        self.assertIn('diagnostic only',data['jobs']['v6-1-Compass']['verdict'])
        data['run']+=1
        self.assertFalse(live.mutate(data,live.plan(self.st),True))

    def test_real_step_markers(self):
        self.assertEqual(live.progress('|=  | 2/3 - 141.25s/it',3),2)
        self.assertEqual(live.progress('ETA 1/3 or 14 minutes',3),0)
        self.assertEqual(live.progress('|===| 1/1 - 11.25s/it',3),0)

    def test_prospective_choice(self):
        p=lookahead.prepare()
        self.assertEqual((p['cached'],p['matched'],len(p['alternatives'])),(15,4,11))
        fo=p['forecast']
        self.assertEqual((fo['scene'],fo['cue']),('Compass',0))
        self.assertNotIn('observed',p)
        self.assertNotIn((fo['scene'],fo['cue']),[(r['scene'],r['cue']) for r in lookahead.ROWS if 'actual' in r])
        self.assertAlmostEqual(fo['middle'],.90731,5)
        self.assertEqual(p['replay']['pairs'],4)

    def test_forecast_does_not_score(self):
        for win in (False,True):
            self.st=loop.start(100)
            self.st['lookahead']=lookahead.prepare()
            self.step()
            self.assertEqual(list(self.st['tasks']),['Compass'])
            self.assertEqual(self.st['tasks']['Compass']['pool'],[])
            self.step(lambda k:win)
            self.assertIn('observed',self.st['lookahead'])
            self.assertAlmostEqual(self.st['timeline'][-1]['confirmed'],average(BASE))
            if win:
                self.assertEqual(set(self.st['tasks']),{'Compass-test','Compass-control'})
                self.assertEqual(self.st['tasks']['Compass-test']['choice'],0)
                self.assertEqual(self.st['tasks']['Compass-test']['seed'],LOCKED['Compass'])
                self.step(lambda k:False)
            self.assertEqual(self.st['phase'],'done')
            self.assertAlmostEqual(self.st['timeline'][-1]['confirmed'],average(BASE))

    def test_no_frozen_rescue(self):
        r=preview('Compass',0)
        r['raw'].update(local_px=.24,active=.05)
        self.assertEqual(lookahead.reserve('Compass',[r])['cue'],0)
        r['unique']=1
        self.assertIsNone(lookahead.reserve('Compass',[r]))


class TestStudio(unittest.TestCase):
    def setUp(self):
        import studio
        self.model=studio
        self.state=loop.start(1)
        self.state['studio']=studio.check_history()
        self.live={}
        self.advance()

    def advance(self,blocked=(),missing=(),duplicate=False,fail=()):
        def rec(folder,key,t):
            s=t['scene']
            if s in missing:
                raise ValueError('synthetic missing')
            approved=t['studio']!='control' and s not in fail
            r=fake(t,approved)
            m=r['native']
            m['sha256']=('c' if duplicate or t['studio']=='control' else 'e')*64
            # Synthetic evidence only, never persisted to a workflow artifact.
            extra={'Compass':[.25 if s in blocked else 0.,.31],
                   'Boat':[.9,.93,float(s in blocked)],'Embrace':[.2,.3]}[s]
            frames=[[180.,0.,0.]+extra]+[[22. if s=='Embrace' and s in blocked else 110.,50.,60.]+extra for _ in range(32)]
            m['geometry']=dict(scene=s,version=1,trace=frames)
            return r
        with patch('loop.receive',side_effect=rec):
            loop.advance(self.state,10*len(self.state['timeline'])+1,Path('.'))
        live.plan(self.state)(self.live)
        self.assertEqual(self.state['tasks'],self.model.plan(self.state))

    def test_closed_loop(self):
        self.assertEqual(set(self.state['tasks']),set(BASE))
        self.assertEqual(self.live['studio']['records'],17)
        self.assertEqual(self.live['studio']['warnings'],10)
        for s,t in self.state['tasks'].items():
            self.assertEqual(len(self.model.options(s,[])),9)
            self.assertEqual(t['choice'],0)
            self.assertFalse(t['pool'])
        self.advance(blocked=BASE)
        for a in self.state['attempts']:
            self.assertTrue(a['warnings'])
            self.assertEqual(a['benchmark'],'pass')
            self.assertNotEqual(a['verdict'],'pass')
            b=self.state['tasks'][a['task']['scene']]
            self.assertEqual(b['choice'],2)
            self.assertNotEqual(b['cfg'],a['task']['cfg'])
        self.assertAlmostEqual(self.live['confirmed'],average(BASE))
        self.advance()
        self.assertEqual(len(self.state['tasks']),6)
        self.assertEqual(self.live['phase'],'verify')
        for s in BASE:
            a,b=(self.state['tasks'][s+'-'+arm] for arm in ('control','test'))
            self.assertEqual(a['seed'],self.model.FRESH[s])
            self.assertEqual(a['seed'],b['seed'])
            self.assertEqual(b['cfg'],self.state['winners'][s]['cfg'])
        self.advance(blocked=['Boat'])
        self.assertEqual(self.live['phase'],'done')
        self.assertEqual(self.live['scores']['Boat'],BASE['Boat']['score'])
        self.assertGreater(self.live['confirmed'],average(BASE))

    def test_no_repeat_on_missing(self):
        self.advance(blocked=['Boat'],missing=['Compass'],fail=['Embrace'])
        self.assertNotIn('Compass',self.state['tasks'])
        self.assertEqual(self.state['tasks']['Embrace']['choice'],1)
        self.advance(missing=['Boat','Embrace'])
        self.assertEqual(self.live['phase'],'done')
        self.assertAlmostEqual(self.live['confirmed'],average(BASE))

    def test_duplicate(self):
        self.advance()
        self.advance(duplicate=True)
        self.assertEqual(self.live['phase'],'done')
        self.assertAlmostEqual(self.live['confirmed'],average(BASE))

    def test_no_holdout_leakage(self):
        self.advance()
        a=self.model.options('Boat',self.state['attempts'])
        self.advance()
        self.assertEqual(self.model.options('Boat',self.state['attempts']),a)

    def test_invalid_trace(self):
        self.advance()
        r=self.state['attempts'][0]
        s=r['task']['scene']
        t=r['native']
        t['geometry']['trace'][0][1]=float('nan')
        with self.assertRaises(ValueError):
            self.model.gate(s,t,'pass')
        t['geometry']['trace'].pop(0)
        with self.assertRaises(ValueError):
            self.model.gate(s,t,'pass')


if __name__=='__main__':
    unittest.main()
