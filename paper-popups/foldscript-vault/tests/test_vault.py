"""Public checks use a synthetic endpoint construction, no private card."""
import collections
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fixture import fixture, independently_solve
import studies as st
import run


class TestVault(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe,_ = run.worker()
        cls.design=fixture()
        cls.config=st.design_text(cls.design)

    def solve(self,jobs,mode=1,workers=2,division=1):
        return run.run_batch(self.exe,self.config,jobs,mode,workers,division)

    def test_trajectory_and_material_registration(self):
        for division,size in ((1,729),(2,1447)):
            samples=self.solve([],2,division=division)
            self.assertEqual(len(samples),size)
            self.assertEqual(samples[0]['protrusionMm'],0)
            self.assertEqual(samples[0]['solids'],88)
            self.assertGreater(samples[0]['testedPairs'],800)
            for p in samples:
                self.assertIsNone(p['firstContact'])
                expected=independently_solve(p['angle'],self.design)
                for key,z in expected.items():
                    self.assertLess(abs(z-complex(*p['joints'][key])),1e-8)

    def test_real_failures_not_relabelled_as_progress(self):
        jobs=list(st.historical())
        self.assertEqual(len(jobs),2460)
        a=self.solve(jobs,0,1)
        b=self.solve(jobs,0,4)
        self.assertEqual(a,b)
        # Synthetic control, computed using the original Python tolerance
        # model on fixture(). Normalize 0 and 0.0 in the JSON angle field.
        decisions=[[r['magnitude'],r['family'],r['label'],r['mode'],r['lock'],
                    r['result']['stage'],r['result'].get('part'),r['result'].get('parts'),
                    float(r['result'].get('angle',-1)),r['result'].get('reason')] for r in a]
        self.assertEqual(st.sha(run.dump(decisions)),
                         '1e0544634ccc754dd52d653921f2ffcea5d887c98e058a0eeb461332d93b41f5')
        hit=a[0]['result']
        self.assertEqual(hit['parts'],['RF-patch','front'])
        self.assertEqual(hit['angle'],0)
        self.assertAlmostEqual(hit['depth'],.11414802106613,10)
        self.assertTrue(a[1]['result']['ok'])
        self.assertFalse(a[2]['result']['ok'])
        self.assertTrue(all(r['tested']['solidPoses']==16 for r in a if r['result']['ok']))
        self.assertEqual(sum(1 for r in a if r['mode']=='fixed' and r['family']=='single-stop'),96)
        self.assertEqual(sum(1 for r in a if r['result']['stage']=='jig-seat'),100)
        self.assertEqual(sum(1 for r in a if r['result']['stage']=='reach'),303)

    def test_materials_and_dense_grid(self):
        rows=self.solve(st.materials())
        self.assertEqual(len(rows),108)
        self.assertEqual(sum(r['result']['ok'] for r in rows),45)
        self.assertTrue(all(r['tested']['solidPoses']==729 for r in rows if r['result']['ok']))
        thick=[x for x in rows if x['cover']>.50]
        self.assertEqual(len(thick),27)
        self.assertFalse(any(x['result']['ok'] for x in thick))
        self.assertEqual(thick[0]['result']['parts'],['spine','back'])
        self.assertEqual(thick[0]['result']['angle'],155.5)

    def test_no_hidden_assumption_changes(self):
        for key,value in [('paper',.1),('coverComposite',.4),('gap',4.2),('unknown',1)]:
            d=fixture()
            d['assumptions'][key]=value
            with self.assertRaises(ValueError):st.design_text(d)
        d=fixture()
        d['lanes']['RF']=d['lanes']['RB']
        with self.assertRaises(ValueError):st.design_text(d)
        d=fixture()
        d['config']['third']['branch']=0
        with self.assertRaises(ValueError):st.design_text(d)
        for data in (b'{"a":1,"a":3}',b'{"a":NaN}'):
            with self.assertRaises(ValueError):st.parse(data)

    def test_archive_is_data_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            z=Path(tmp)/'input.zip'
            with zipfile.ZipFile(z,'w') as f:
                f.writestr('one/third-stage/design.json',json.dumps(self.design))
                f.writestr('../../bad.py','raise RuntimeError')
                f.writestr('one/third-stage/solid.py','raise RuntimeError')
            src=run.Inputs(z)
            self.assertEqual(src.load('design.json'),self.design)
            src.archive.close()
            with zipfile.ZipFile(z,'a') as f:
                f.writestr('two/third-stage/design.json','{}')
            with self.assertRaises(ValueError):run.Inputs(z)

    def test_independent_columns_and_no_aliases(self):
        trials=list(st.balanced(.1,.025))
        matrix=[tuple(1 if n>0 else -1 for n in data[1:33]) for _,data in trials]
        self.assertEqual(len(set(matrix)),64)
        for i in range(32):
            for j in range(i):
                counts=collections.Counter((row[i],row[j]) for row in matrix)
                self.assertEqual(sorted(counts.values()),[16]*4)
        self.assertEqual(len(set(tuple(v[1:33]) for _,v in trials)),64)

    def test_pairing_index_matches_exhaustive_enumeration(self):
        rows=self.solve(st.drift())
        ranking=st.rank_pairs(rows)
        self.assertEqual(len(ranking['ranked']),1680)
        patterns={r['mask']:r['result']['ok'] for r in rows if r['mm']==.01}
        for policy in ranking['ranked']:
            ids=[(st.FEET.index(a),st.FEET.index(b),s) for a,b,s in policy['pairs']]
            compatible=[i for i in range(256) if all((1 if (i>>a&1)==(i>>b&1) else -1)==s for a,b,s in ids)]
            self.assertEqual(len(compatible),16)
            self.assertEqual(sum(patterns[i] for i in compatible),policy['counts'][3])
        for bad in (rows[:-1], rows+[rows[0]]):
            with self.assertRaises(ValueError):st.rank_pairs(bad)

    def test_custom_cases_are_frozen(self):
        plan=[dict(id='untouched',jig=False,errors={},stops={},slip={},stock=list(st.STOCK)),
              dict(id='subject',jig=True,errors={'a':-.025},stops={},slip={'a':-.025},stock=list(st.STOCK))]
        initial=copy.deepcopy(plan)
        rows=self.solve(st.custom(plan))
        self.assertEqual(initial,plan)
        self.assertTrue(rows[0]['result']['ok'])
        self.assertEqual(rows[1]['result']['parts'],['RF-patch','front'])
        self.assertAlmostEqual(rows[1]['moves']['a'],.025,10)
        for x in [dict(slip={'a':.001}),dict(errors={'fake':.2}),dict(certified=True),
                  dict(stock=[.2]),dict(errors={'a':float('inf')})]:
            with self.assertRaises(ValueError):list(st.custom([{**plan[0],**x}]))

    def test_incorrect_reference_stops_comparison(self):
        rows=self.solve(list(st.historical())[:3],0)
        ref=dict(fields=st.FIELDS,targetFields=st.STOPS,
                 rows=[copy.deepcopy({k:v for k,v in r.items() if k!='tested'}) for r in rows])
        self.assertEqual(run.match_reference(rows,ref)['matched'],3)
        ref['rows'][0]['result']['depth']+=.02
        with self.assertRaises(ValueError):run.match_reference(rows,ref)


if __name__=='__main__':
    unittest.main()
