import copy,unittest,tempfile
from common import *
sys.path.insert(0,str(VAULT/'tests'))
from fixture import fixture
import graph,sweep,shoe,experiment as ex,bench,evidence,loads6
import numpy as np

class Kinematics(unittest.TestCase):
    def test_loops(self):
        for angle in (.21,.4,.98):
            for name,g in graph.examples(angle).items():
                state=next(iter(g['bodies'].values()))
                target=state[0]
                state[0]+=.03
                result=graph.Graph(g).inspect(True)
                self.assertEqual(result['status'],'locally-determined',name)
                self.assertAlmostEqual(next(iter(result['poses'].values()))[0],target,places=6)
    def test_hidden_dof_and_wrong_stop(self):
        g=graph.examples()['slider-crank']
        g['constraints'][-1]['maximum']=40
        self.assertEqual(graph.Graph(g).inspect()['status'],'stop-exceeded')
        g['constraints']=g['constraints'][1:-1]
        self.assertEqual(graph.Graph(g).inspect()['localFree'],1)
        g['bodies']['loose']=[0,0,0]
        self.assertEqual(graph.Graph(g).inspect()['status'],'disconnected')
    def test_rename(self):
        w=graph.examples()['wheel']
        sig=graph.Graph(w).signature()
        w['bodies']['other']=w['bodies'].pop('disk')
        for e in w['constraints']:e['b']='other'
        self.assertEqual(graph.Graph(w).signature(),sig)
        w['constraints'].append(w['constraints'][0])
        self.assertEqual(graph.Graph(w).inspect()['status'],'singular-or-redundant')
    def test_bad_source(self):
        with self.assertRaises(ValueError):st.parse(b'{"a":1,"a":2}')
        with self.assertRaises(ValueError):graph.Graph(dict(bodies={'a':[0,0,0]},constraints=[{'type':'guess'}]))
        with self.assertRaises(ValueError):shoe.validate(dict(shoe.spec(),seatK=float('inf')))
    def test_tunneling(self):
        # Cross near t=.3004. The endpoints and all 721 equally spaced samples miss.
        fixed=[.0001,.01,[.3004,0,0],[.3004,0,0]]
        moving=[.0001,.01,[0,0,0],[1,0,0]]
        self.assertGreater(min(abs(i/720-.3004) for i in range(721)),.0002)
        self.assertEqual(sweep.affine_sweep(fixed,moving)['state'],'collision')
        self.assertEqual(sweep.affine_sweep(fixed,moving,budget=1)['state'],'unresolved')
        self.assertEqual(sweep.affine_sweep(fixed,[.1,.1,[0,1,0],[1,2,4]])['state'],'bounded')
    def test_patch(self):
        self.assertAlmostEqual(shoe.threshold(),.00674854,6)
        self.assertEqual(sweep.root_sweep(20,.005)['state'],'collision')
        self.assertEqual(sweep.root_sweep(24.375,.0109)['state'],'bounded')
        self.assertEqual(sweep.root_sweep(24.375,.012)['state'],'collision')
        self.assertEqual(sweep.root_sweep(24.375,.009,budget=1)['state'],'unresolved')

class Support(unittest.TestCase):
    def setUp(self):
        self.s=dict(shoe.spec(),web=.36,preload=.95)
        self.force=[[-.36,.0114],[-.0061,.31]]
    def test_restoring_force(self):
        for i,d in enumerate(self.s['directions']):
            for f in (-1.,-.01,.01,1.):
                r=shoe.response(self.s,i,.2,-.003,f)
                restoring=shoe.stiffness(self.s)*(r['shift']-.2+d*self.s['preload'])
                self.assertAlmostEqual(restoring,f+d*r['contactN'],11)
                self.assertEqual(r['seated'],f*d<.1)
    def test_failure_corners(self):
        self.assertFalse(shoe.variation(self.s,self.force)['rejected'])
        for tweak in [dict(directions=[1,1]),dict(drag=.12),dict(retained=.1),dict(islandError=.9)]:
            self.assertTrue(shoe.variation(dict(self.s,**tweak),self.force)['rejected'])
    def test_cut_and_optimizer(self):
        a,b=shoe.outline(self.s,1)
        self.assertEqual((min(x for x,y in a),max(x for x,y in a)),(-11,11))
        self.assertEqual(max(y for x,y in a),20.5)
        self.assertGreater(len(b),10)
        self.assertIsNone(shoe.optimize(self.s,self.force,20)['candidate'])
        self.assertIsNotNone(shoe.optimize(self.s,self.force,24.375)['candidate'])
    def test_planner(self):
        order=[x['id'] for x in bench.plan()['sequence']]
        self.assertLess(order.index('island'),order.index('keeper'))
        self.assertLess(order.index('release'),order.index('return'))
        with self.assertRaises(ValueError):bench.plan([('release','island')])
    def test_observations(self):
        model=dict(shoe=self.s,loadModel=dict(axialBoundsN=self.force))
        model['printed']=dict(reinforcementPatches=dict(RF=dict(start=24.375)))
        d=bench.template(model)
        with self.assertRaises(ValueError):bench.evaluate(model,d)
        for step in ('calibration','validation'):
            for r in d[step]:
                r.update(build=step,builder=step,grain='along',adhesive='sample',webMm=.36,stockMm=.4,
                        humidityPct=50,offsetMm=0,uncertaintyMm=.001,fixtureRemoved=True,print50Mm=50)
                for v in r['forceLoop']:
                    v.update(loadingN=.06+.07*v['travelMm'],unloadingN=.05+.07*v['travelMm'])
                for c in r['cycles']:c.update(stopShiftMm=0,returnErrorMm=0,catch=False,lift=False,tear=False)
        result=bench.evaluate(model,d)
        self.assertEqual(result['flags'],[])
        self.assertEqual(result['repair']['screened'],360)
        d['validation'][0]['cycles'][25]['lift']=True
        self.assertTrue(bench.evaluate(model,d)['flags'])
        self.assertEqual(bench.evaluate(model,d)['repair'],result['repair'])
        self.assertFalse(bench.evaluate(model,d)['release'])
        d['validation'][1]['fixtureRemoved']=False
        with self.assertRaises(ValueError):bench.evaluate(model,d)
    def test_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)
            save(p/'one.json',dict(counter=1))
            h=evidence.lock(p)
            evidence.check(p,h)
            with self.assertRaises(ValueError):evidence.lock(p)
            save(p/'extra.json',{})
            with self.assertRaises(ValueError):evidence.check(p,h)
            (p/'extra.json').unlink()
            save(p/'one.json',dict(counter=2))
            with self.assertRaises(ValueError):evidence.check(p,h)
    def test_counts(self):
        a=[dict(id='a',ok=False)]
        with self.assertRaises(ValueError):ex.compare(a,a*2)
        with self.assertRaises(ValueError):ex.compare(a*2,a*2)
        with self.assertRaises(ValueError):ex.compare(a,[dict(id='b',ok=True)])

class Worker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.exe=ex.compile_worker(Path(cls.tmp.name))
        d=fixture()
        d['lanes']={k:[3.5+23*i,25.5+23*i] for i,k in enumerate('RB RF U1 S0 U0 S1 V0 V1'.split())}
        for k in ('RF','RB'):d['reinforcementPatches'][k].update(width=14.4,start=24.375)
        cls.d=d;cls.s=dict(shoe.spec(),web=.36,preload=.95)
        cls.path=ex.frames(np.zeros((2,721,2)))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_worker_roundtrip(self):
        a,t=ex.simulate(self.exe,self.d,self.s,[ex.nominal()],[[0,0]],self.path,1,True)
        self.assertTrue(a[0]['ok'],a)
        self.assertEqual(len(t),2894)
        self.assertLess(graph.verify_motion(self.d,t)['jointErrorMm'],1e-8)
        for i,d in enumerate([1,-1]):
            self.assertAlmostEqual(t[-1]['offset'][i],shoe.response(self.s,i,0,0,d*self.s['drag'])['shift'],10)
    def test_failed_controls_and_threads(self):
        q=[ex.nominal(),dict(ex.nominal(),id='other',stock=[.22,.1,.02,.55])]
        run=lambda n:ex.simulate(self.exe,self.d,dict(self.s,retained=.02),q,[[0,0]]*2,self.path,n)[0]
        self.assertEqual(run(1),run(4))
        self.assertEqual([v['stage'] for v in run(1)],['unseated','thickness'])
        q[0]['jig']=False
        with self.assertRaises(ValueError):run(1)
    def test_shifted_plate(self):
        r,_=ex.simulate(self.exe,self.d,self.s,[ex.nominal()],[[-.015,.015]],self.path,1)
        self.assertFalse(r[0]['ok'])
        self.assertEqual(r[0]['firstAngle'],0.)
        self.assertIn('RF-patch',r[0]['parts'])
if __name__=='__main__':unittest.main()
