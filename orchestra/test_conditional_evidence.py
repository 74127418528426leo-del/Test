"""A result must belong to one complete reader, file and reference run."""
import unittest
from unittest.mock import patch
from pathlib import Path
import run
from conditional_audit import E, storage, validate, read, audit

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.s,_,_=storage()
        self.doc=read(E,'comparison.json')
        self.prev=read(E,'vector.json')

    def test_all_results(self):
        results=audit(verbose=False)
        self.assertFalse(results['passed'])
        self.assertTrue(all(r['positions']==results['positions'] for r in results['rows'].values()))

    def test_followup(self):
        results=audit(verbose=False,followup=True)
        self.assertFalse(results['passed'])
        self.assertTrue(all(r['positions']==results['positions'] for r in results['rows'].values()))
        doc=read(E,'parallel.json')
        if 'refit' in doc['readers']:
            doc['readers']['refit']['file']='conditional'
            with self.assertRaises(ValueError):validate(doc,self.s,self.prev,True)

    def test_archive_substitution(self):
        self.doc['readers']['paged']['file']='conditional'
        with self.assertRaises(ValueError):validate(self.doc,self.s,self.prev)

    def test_wrong_prediction(self):
        self.doc['readers']['whole']['samples'][0]['ids'][0]^=1
        with self.assertRaises(ValueError):validate(self.doc,self.s,self.prev)

    def test_bad_rate(self):
        self.doc['readers']['whole']['effective_speedup']=10.
        with self.assertRaises(ValueError):validate(self.doc,self.s,self.prev)

    def test_mutated_score_receipt(self):
        self.doc['readers']['whole']['samples'][0]['same_scores']-=1
        with self.assertRaises(ValueError):validate(self.doc,self.s,self.prev)

    def test_input_length(self):
        for mode in ['strict-stripe','strict-parallel','strict-paged']:
            with patch.object(Path,'is_file',return_value=True), self.assertRaises(ValueError):
                run.aligned_tokens('file',[1]*513,1,mode,4)

class RestoreTests(unittest.TestCase):
    def test_early_failure_preserves_dest(self):
        from storage.restore_parallel import restore
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            loc=Path(folder)
            with self.assertRaises(FileExistsError):restore(loc/'unused',loc,4)
            with self.assertRaises(ValueError):restore(loc/'unused',loc/'out',0)
            self.assertFalse((loc/'out').exists())

    def test_thread_counts_are_separate_from_generation(self):
        s,_,_=storage()
        t=read(E,'parallel-restore.json')
        self.assertEqual(t['archive'],s['archive_sha256'])
        self.assertEqual(sorted(r['jobs'] for r in t['trials']),[1]*3+[4]*3+[8]*3)
        for r in t['trials']:
            self.assertGreater(r['seconds'],0)
            self.assertGreater(r['peak_kib'],0)
            self.assertEqual(r['parameters'],s['parameters'])
            self.assertEqual(r['restored'],s['checkpoint_sha256'])
