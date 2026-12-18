"""Offline checks for the V4 sample, decoder deltas, and optional route."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import unittest
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
V4 = ROOT / 'research_lab/video4'
WORKFLOWS = ROOT / '.github/workflows'


def workflow(name):
    return yaml.safe_load((WORKFLOWS / (name+'.yml')).read_text())


class RouteTests(unittest.TestCase):
    def test_graph(self):
        plan = ROOT/'research_lab/video3/fixtures/video-plan.json'
        data = subprocess.check_output([sys.executable, V4/'graph.py', plan])
        self.assertEqual(data,(V4/'sample/sample.dgl').read_bytes())
        self.assertIn(b'backend = "cpu"',data)

    def test_files(self):
        for row in (V4/'SHA256SUMS').read_text().splitlines():
            sha, filename = row.split()
            self.assertEqual(hashlib.sha256((ROOT/filename).read_bytes()).hexdigest(),sha)
        a = np.load(V4/'sample/scene.npy', allow_pickle=False)
        self.assertEqual(a.shape, (1,48,9,50,28))
        self.assertTrue(np.isfinite(a).all())
        for name in ('projection','super'):
            with np.load(V4/'weights'/f'{name}.npz', allow_pickle=False) as weights:
                self.assertEqual(weights['delta_weight'].shape,(12,64,3,3))
                self.assertEqual(weights['delta_bias'].shape,(12,))
                self.assertTrue(all(np.isfinite(t).all() for t in weights.values()))

    def test_forwarding(self):
        front = workflow('puppy50-hermes-qwen')
        self.assertIn('cpu-video-v4',front[True]['workflow_dispatch']['inputs']['task']['options'])
        parents = [front,workflow('fastwan-v4-latent')]
        for p,job in zip(parents,['quality-video','compare-decoders']):
            call=p['jobs'][job]
            self.assertIn(call['needs'],p['jobs'])
            child=yaml.safe_load((ROOT/call['uses']).read_text())
            self.assertEqual(call.get('permissions',p['permissions']),child['permissions'])
            self.assertTrue(set(call['with']) <= set(child[True]['workflow_call']['inputs']))
        producer = front['jobs']['review']['steps']
        name=front['jobs']['quality-video']['with']['plan_artifact']
        self.assertTrue(any(step.get('with',{}).get('name')==name and
                           step['with']['path']=='hermes-qwen-proof/video-plan.json'
                           for step in producer))

    def test_prompt(self):
        step=next(s for s in workflow('fastwan-v4-latent')['jobs']['capture']['steps']
                  if s.get('name','').startswith('Resolve the Qwen plan'))
        # Reuse the exact JSON transformation from the job.
        expression=step['run'].split("jq -e '")[1].split("' input/")[0]
        fixture=json.loads((ROOT/'research_lab/video_example/fastwan-check.json').read_text())
        fixture['status']='planned'
        out=subprocess.check_output(['jq','-e',expression],input=json.dumps(fixture).encode())
        self.assertEqual(json.loads(out),(json.loads((ROOT/'research_lab/video3/fixtures/video-plan.json').read_text())))

    def test_syntax(self):
        for p in [*WORKFLOWS.glob('fastwan-v4*.yml'),WORKFLOWS/'puppy50-hermes-qwen.yml']:
            for job in yaml.safe_load(p.read_text())['jobs'].values():
                for step in job.get('steps',[]):
                    if 'run' in step:
                        subprocess.run(['bash','-n'],input=step['run'].encode(),check=True)
        for sh in V4.glob('*.sh'):
            subprocess.run(['bash','-n',sh],check=True)


if __name__=='__main__':
    unittest.main()
