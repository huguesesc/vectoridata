import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from vectoridata.store import connect,stats
from vectoridata.ingest import add,spans,parse,import_jsonl
from vectoridata.evidence import deterministic,record,validate
from vectoridata.search import lexical,export_jsonl
from vectoridata.local import extract,request
from vectoridata.vectors import pack

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.db=connect(":memory:")
    def tearDown(self):
        self.db.close()
    def add(self,text,uri="a"):
        return add(self.db,text.encode(),text,"test",uri,"document")
    def test_duplicates_and_versions(self):
        self.add("text","a");self.add("text","a");self.add("text","b");self.add("changed","a")
        s=stats(self.db)
        self.assertEqual((s["contents"],s["sources"],s["passages"]),(2,3,2))
    def test_spans(self):
        text="a b c d "*900
        spans_=list(spans(text))
        self.assertEqual(spans_[0][0],0)
        self.assertEqual(spans_[-1][1],len(text))
        self.assertTrue(all(b[0]<=a[1] for a,b in zip(spans_,spans_[1:])))
    def test_html(self):
        text,_=parse(b"<p>Bonjour</p><script>hidden</script><p>world</p>",".html")
        self.assertIn("Bonjour",text);self.assertNotIn("hidden",text)
    def test_rules_and_search(self):
        self.add("Title: Example\nAuthors: X\nPublication date: 2024\nResearch on agriculture.")
        deterministic(self.db);deterministic(self.db)
        self.assertEqual(stats(self.db)["assertions"],3)
        self.assertTrue(validate(self.db)["valid"])
        self.assertEqual(len(lexical(self.db,"agriculture")),1)
    def test_bad_evidence(self):
        self.add("Research research")
        p=self.db.execute("SELECT * FROM passages").fetchone()
        with self.assertRaises(ValueError):
            record(self.db,p,"X","research","Y","reported_activity","made up","test")
    def test_jsonl_partial_failure_and_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"input.jsonl"
            p.write_text(json.dumps({"source":"url","text":"data"})+"\nnot json\n",encoding="utf-8")
            self.assertEqual(import_jsonl(self.db,p)["ingested"],1)
            target=Path(d)/"out.jsonl";export_jsonl(self.db,target)
            self.assertEqual(len(target.read_text().splitlines()),3)
    def test_local_candidate_and_resume(self):
        self.add("X studies finance.")
        claim={"subject":"X","predicate":"studies","value":"finance","modality":"reported_activity","quote":"X studies finance."}
        with patch("vectoridata.local.request",return_value=[claim]):
            self.assertEqual(extract(self.db,"http://localhost:8080","test")["done"],1)
            self.assertEqual(extract(self.db,"http://localhost:8080","test")["done"],0)
        self.assertTrue(validate(self.db)["valid"])
        self.assertEqual(self.db.execute("SELECT status FROM assertions").fetchone()[0],"candidate")
    def test_remote_denied(self):
        with self.assertRaises(ValueError):request("https://example.com","model","text")
    def test_pack(self):
        blob,dim=pack([3,4]);self.assertEqual((len(blob),dim),(8,2))
        with self.assertRaises(ValueError):pack([0,0])

if __name__=="__main__":
    unittest.main()
