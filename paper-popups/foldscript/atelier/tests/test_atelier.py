"""Unittest exercises small faults without a network, browser or renderer."""
import copy
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from atelier import verify
from engine.design import validate, from_prompt, PROMPTS
from engine.graph import graph
from engine.volumes import slice_body


class Brief(unittest.TestCase):
    def test_examples_round_trip(self):
        for path in (BASE/"examples").glob("*.json"):
            with self.subTest(path=path):
                q=validate(json.loads(path.read_text()))
                self.assertEqual(validate(q),q)

    def test_prompt(self):
        d=from_prompt('Grand winter scene "Home for Christmas" with pines in aurora')
        self.assertEqual((d['subject'],d['foreground'],d['title']),('fir','pines','Home for Christmas'))
        self.assertEqual(from_prompt('The River of Life in Bloom'),validate({'subject':'garden'}))
        for name in PROMPTS:
            self.assertEqual(validate({'subject':name})['subject'],name)

    def test_never_substitute_an_unknown_or_ambiguous_subject(self):
        for q in ['just a dragon', 'rocket with a lighthouse', 'winter aurora carmine']:
            with self.assertRaises(ValueError):
                from_prompt(q)

    def test_bad_inputs(self):
        for bad in [
            {"subject":"missing"}, {"mode":"certified"}, {"version":True}, {"foo":5},
            {"title":"</script>"},{"greeting":["one"]},{"palette":"arbitrary"},
            {"gap_mm":0},{"stock_mm":float('nan')},{"min_parts":True},
            {"skyline":[[16,1,2,24]]},{"skyline":[[8,0,1,32],[8,1,1,33]]},
            {"skyline":[[8,0,1,40],[8,0,1,60]]},{"colors":["123456"]*8},
            {"subject":"custom","profile":[[0,1],[6,5],[72,10],[72,9]]},
            {"subject":"sculpture","volumes":[{"tone":1,"rings":[[0,0,0,32,4],[98,0,0,5,5]]}]},
            {"subject":"sculpture","volumes":[{"tone":1,"rings":[[0,5,5,2,2],[58,5,5,2,2]]}]},
            {"script":"node example.js"},{"physical_builds":1}
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate({"subject":"garden",**bad})

    def test_geometry_changes_in_two_directions(self):
        volume={"tone":3,"rings":[[0,0,0,24,12],[50,0,0,24,12]]}
        self.assertAlmostEqual(slice_body(volume,0,False).area,2400)
        self.assertAlmostEqual(slice_body(volume,0,True).area,1200)
        self.assertTrue(slice_body(volume,15,False).is_empty)

    def test_malformed_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            (p/"manifest.json").write_text('{"files":{},"status":"VERIFIED","physical_builds":9}')
            with self.assertRaises(ValueError):
                verify(p)


class HingeFaults(unittest.TestCase):
    def setUp(self):
        def root(name):
            return dict(id=name,kind='U',joins=[],tabs=[0]*4,scores=[0]*4,
                        body=[[[0,0],[30,0],[30,5],[0,5]]])
        a=root("L00")
        b=root("R00")
        c=dict(id='R01',kind='U',i=0,row=1,joins=[['L00',1,.5,5,3]],
               tabs=[0],scores=[[[[0,.5],[0,5]],'V']],body=b["body"])
        d=dict(id="B00-01",kind="B",i=0,row=1,tabs=[0,0],
               joins=[['R00',1,.5,5,3],['R01',1,.5,5,3]],
               scores=[[[[0,.5],[0,5]],'V'], [[[8*math.sqrt(2),.5],[8*math.sqrt(2),5]],'M']])
        self.model={"parts":[a,b,c,d],"banks":{"parts":[]},"roofs":[]}
        self.link=d
        self.assertEqual(len(graph(self.model)["neighbors"]),4)

    def test_missing_tab(self):
        self.link["tabs"].pop()
        with self.assertRaisesRegex(ValueError,'unpaired'):graph(self.model)

    def test_reversal(self):
        self.link["scores"][0][1]='M'
        with self.assertRaisesRegex(ValueError,'direction'):graph(self.model)

    def test_two_tabs_on_wrong_rib(self):
        self.link["joins"][1][0]='R00'
        with self.assertRaisesRegex(ValueError,'receiver'):graph(self.model)

    def test_wrong_station(self):
        self.link["joins"][1][1]=3
        with self.assertRaisesRegex(ValueError,'wrong tick'):graph(self.model)

    def test_detach_second_anchor(self):
        self.model['parts'].pop(0)
        with self.assertRaisesRegex(ValueError,'bad joint'):graph(self.model)

    def test_repeated_id(self):
        self.model["parts"].append(copy.deepcopy(self.link))
        with self.assertRaisesRegex(ValueError,'Duplicate part'):graph(self.model)


if __name__=="__main__":
    unittest.main()
