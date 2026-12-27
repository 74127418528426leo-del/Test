from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import json
import run


class ResidentVerification(TestCase):
    def test_worker_confirmation(self):
        for root in (None,'0'*64,run.TILE_ROOT):
            out=dict(samples=[dict(ids=[42,43])])
            if root is not None:out['verified_root']=root
            with patch.object(Path,'is_file',return_value=True),patch.object(
                    run.subprocess,'check_output',return_value=json.dumps(out)) as worker:
                def launch():return run.aligned_tokens('file',[9],2,'strict-parallel',4,verify_resident=True)
                if root==run.TILE_ROOT:
                    self.assertEqual(launch(),[42,43])
                else:
                    with self.assertRaises(ValueError):launch()
                self.assertEqual(worker.call_args[0][0][-1],'--verify-resident')

    def test_wrong_header(self):
        with patch.object(Path,'open'),patch.object(run.weights,'directory',
                return_value=([],{'header':b'wrong','tokenizer.json':b'valid'})):
            with self.assertRaises(ValueError):run.verified_metadata(Path('a'))

    def test_reject_unknown_mode(self):
        with patch.object(Path,'is_file',return_value=True),patch.object(
                run.subprocess,'check_output') as worker:
            with self.assertRaises(ValueError):
                run.aligned_tokens('file',[7],2,'strict-bf16',1,verify_resident=True)
            worker.assert_not_called()
