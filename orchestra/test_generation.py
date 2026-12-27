"""Regression checks for full-prompt measurements and target claims."""
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
import run
from generate_audit import E,read,validate

class FullPromptTests(TestCase):
    def setUp(self):
        self.doc=read(E,'generate.json')
        self.profile=read(E,'refit-profile.json')

    def test_do_not_substitute_outputs(self):
        row=self.doc['readers']['whole']['samples'][0]
        expected=self.doc['reference']['samples'][0]['ids'][0]
        row['ids'][0]=expected^1 if row['ids'][0]==expected else expected
        with self.assertRaises(ValueError):validate(self.doc,self.profile)

    def test_reject_an_unearned_speedup(self):
        self.doc['readers']['whole']['effective_speedup']=10.0
        with self.assertRaises(ValueError):validate(self.doc,self.profile)

    def test_same_archive(self):
        self.doc['archive']=read(E,'bpe-profile.json')['archive_sha256']
        with self.assertRaises(ValueError):validate(self.doc,self.profile)

    def test_count_original_tokens(self):
        self.doc['reference']['samples'][0]['ids']=[]
        with self.assertRaises(ValueError):validate(self.doc,self.profile)

    def test_worker_selection_and_prompt_bound(self):
        with patch.object(Path,'is_file',return_value=True),patch.object(
            run.subprocess,'check_output',return_value='{"samples":[{"ids":[5,6]}]}') as invoke:
            self.assertEqual(run.aligned_tokens('file',[2]*512,2,'strict-whole',4),[5,6])
            self.assertEqual(invoke.call_args[0][0][1],'whole')
            with self.assertRaises(ValueError):
                run.aligned_tokens('file',[2]*513,2,'strict-whole',4)
            invoke.assert_called_once()

    def test_checked_mode_validates_draft_against_original(self):
        with patch.object(run,'aligned_tokens',return_value=[3,0]) as worker,patch.object(
            run,'reference_tokens',return_value=[7,0]),patch('sys.stderr'):
            self.assertEqual(run.checked_tokens('file',[2],2,4),[7])
            worker.assert_called_once_with('file',[2],2,'strict-whole',4)

    def test_vector_and_scalar_records(self):
        doc=read(E,'vector.json')
        self.assertFalse(validate(doc,self.profile,vector=True))
        del doc['readers']['scalar']
        with self.assertRaises(ValueError):validate(doc,self.profile,vector=True)
