"""Offline controller tests. Fabricated scores stay in the temporary test directory."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree

from contextlib import redirect_stdout
from io import StringIO
from checkpoint import advance, initial
from search import baseline, decision
from chart import publish


class Controller(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.st = initial(0)
        advance(self.st, 0, self.root)

    def simulate(self, stage, improve):
        for ident, task in self.st['tasks'].items():
            r = dict(baseline()[task['scene']], **task)
            r.pop('trial')
            if improve and not ident.endswith('-control'):
                r['flags'] = []
                r['metrics'] = {k:min(100.,v+5.) for k,v in r['metrics'].items()}
                r['score'] = round(mean(r['metrics'].values()), 3)
            dest = self.root / f'take-{stage}-{ident}'
            dest.mkdir()
            (dest/'result.json').write_text(json.dumps(r))
        advance(self.st, stage*3600, self.root)

    def test_reject_shortcuts(self):
        old = baseline()['Boat']
        for flag in ('weak local action','blur','repeat or freeze','cut or severe discontinuity'):
            self.assertNotEqual(decision(old, dict(old,score=100,flags=[flag])), 'pass')
        new = copy.deepcopy(old)
        new['score'] = 99
        new['metrics']['Detail'] -= 12
        self.assertNotEqual(decision(old, new), 'pass')

    def test_feedback_and_check(self):
        before = self.st['tasks']['Boat']
        self.simulate(1, True)
        self.assertEqual(self.st['best']['Boat']['config'], before['config'])
        self.assertNotEqual(self.st['tasks']['Boat']['config'], before['config'])
        self.simulate(2, False)
        self.simulate(3, False)
        self.assertEqual(self.st['phase'], 'verify')
        pairs = self.st['tasks']
        self.assertEqual(len(pairs), 6)
        self.assertEqual(pairs['Boat-control']['seed'], pairs['Boat-challenger']['seed'])
        self.assertNotEqual(before['seed'], pairs['Boat-control']['seed'])
        self.simulate(4, True)
        self.assertEqual(self.st['verified']['Boat'], 'pass')
        self.assertFalse(self.st['tasks'])
        publish(self.st, self.root, 'fixture/test', '1', 'test')
        ElementTree.parse(self.root/'chart-4.svg')
        self.assertIn('Independent seed', (self.root/'README.md').read_text())

    def test_no_gain(self):
        for n in (1,2,3):
            self.simulate(n, False)
        self.assertEqual(self.st['best'], baseline())
        self.assertFalse(self.st['tasks'])

    def test_missing_data(self):
        for t in (5,10):
            with redirect_stdout(StringIO()):
                advance(self.st, t, self.root)
        self.assertEqual(self.st['phase'], 'done')
        self.assertEqual(self.st['failed_batches'], 2)
        self.assertFalse(self.st['tasks'])

    def test_reject_unconfirmed(self):
        for n in (1,2,3,4):
            self.simulate(n, n == 1)
        self.assertNotIn('pass', self.st['verified'].values())


if __name__ == '__main__':
    unittest.main()
