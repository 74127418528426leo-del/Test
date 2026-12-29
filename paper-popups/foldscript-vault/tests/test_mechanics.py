"""The optional load checks use manufactured rectangles on a synthetic geometry."""
import importlib.util
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import run
import studies as st
from fixture import fixture

@unittest.skipUnless(importlib.util.find_spec('scipy') and importlib.util.find_spec('numpy'),
                     'Optional NumPy and SciPy needed for the load model')
class TestMechanics(unittest.TestCase):
    def test_uniform_beam_and_linear_response(self):
        import loads
        E=500
        expected=math.pi**2*E*22*.22**3/12/55**2
        observed=loads.beam(55,22,1,0,0,0)*E
        self.assertLess(abs(observed/expected-1),.00001)
        d=fixture()
        lengths=[55,55,*d['config']['lengths'],*d['config']['third']['lengths']]
        meshes=[]
        for name,L in zip(st.LINKS,lengths):
            a,b=d['lanes'][name]
            meshes.append(dict(name=name,outline=[[a,6],[a,L-6],[b,L-6],[b,6]]))
        geometry=dict(meshes=meshes,design=d,linkLengths=dict(zip(st.LINKS,lengths)))
        points=run.run_batch(run.worker()[0],st.design_text(d),[],2,1)
        basis=loads.mechanics(d,geometry,points)
        a,b,c=loads.scenarios(basis,[(500,.5,.05,.05,800),(1000,.5,.05,.05,800),
                                     (500,.5,.1,.1,1600)])
        self.assertLess(a['maxBasisResidual'],1e-8)
        for k in st.LINKS:
            self.assertAlmostEqual(a['compressionOverEuler'][k],2*b['compressionOverEuler'][k])
            self.assertAlmostEqual(2*a['maxCompressionN'][k],c['maxCompressionN'][k])
        geometry['linkLengths']['RF']=12
        with self.assertRaises(ValueError):loads.mechanics(d,geometry,points)

if __name__=='__main__':
    unittest.main()
