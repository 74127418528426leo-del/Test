"""Inject delivery and queue failures using transient fixtures only."""
import contextlib
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
import shortlist
from atelier import save, read, digest
from recheck import archive_check


class Delivery(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.archive=self.root/"Kit.zip"
        self.note=self.root/"Kit.sha256"
        (self.root/"demo.txt").write_text("ABC")
        save(self.root/"manifest.json",{"files":{"demo.txt":digest(self.root/"demo.txt")}})

    def pack(self,content="ABC",extra=False):
        with zipfile.ZipFile(self.archive,"w") as z:
            z.write(self.root/"manifest.json","manifest.json")
            z.writestr("demo.txt",content)
            if extra:
                z.writestr("extra.txt","XYZ")
        self.note.write_text(digest(self.archive)+"  Kit.zip\n")

    def test_archive_exact(self):
        self.pack()
        self.assertEqual(archive_check(self.root),2)

    def test_changed_archive(self):
        self.pack()
        self.note.write_text("broken")
        with self.assertRaisesRegex(ValueError,"ZIP checksum"):
            archive_check(self.root)

    def test_hidden_member(self):
        self.pack(extra=True)
        with self.assertRaisesRegex(ValueError,"extra ZIP"):
            archive_check(self.root)

    def test_same_size_replacement_with_new_zip_receipt(self):
        self.pack("XYZ")
        with self.assertRaisesRegex(ValueError,"Changed archive member"):
            archive_check(self.root)


class Selection(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.inputs=[self.root/(str(i)+".json") for i in range(4)]
        for path,subject in zip(self.inputs,["fir","fir","rocket","garden"]):
            save(path,dict(subject=subject))
        self.args=SimpleNamespace(briefs=self.inputs,out=self.root/"study",mode="kit",
                                  browser=False,build=False)

    def run_study(self):
        with contextlib.redirect_stdout(io.StringIO()):
            exit_code=shortlist.run(self.args)
        return exit_code,read(self.args.out/"shortlist.json")["candidates"]

    def test_duplicate_failed_brief_is_skipped(self):
        with patch.object(shortlist,"geometry",side_effect=ValueError("STACK: gap")) as work:
            code,rows=self.run_study()
        self.assertEqual(code,1)
        self.assertEqual(work.call_count,3)
        self.assertEqual(rows[1]["same_as"],1)
        self.assertIn("measured stock",rows[0]["action"])

    def test_invalid_data_fails_before_engine(self):
        for path in self.inputs:
            save(path,{"subject":"no such preset"})
        with patch.object(shortlist,"geometry") as work:
            code,rows=self.run_study()
        self.assertEqual(code,1)
        self.assertTrue(all(row["status"]=="failed" for row in rows))
        work.assert_not_called()

    def test_preexisting_destination_preserved(self):
        self.args.out.mkdir()
        (self.args.out/"keep.txt").write_text("original")
        with self.assertRaises(FileExistsError):
            self.run_study()
        self.assertEqual((self.args.out/"keep.txt").read_text(),"original")


if __name__=="__main__":
    unittest.main()
