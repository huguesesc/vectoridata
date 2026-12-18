import tempfile
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from vectoridata.store import connect,stats
from vectoridata.ingest import add
from vectoridata.evidence import deterministic
from vectoridata.local import extract
from vectoridata.profiles import load_profile,fingerprint
from vectoridata.evaluation import evaluate

class ProfilesTests(unittest.TestCase):
    def setUp(self):
        self.db=connect(":memory:")
        t="Title: Test\nX studies finance."
        self.cid=add(self.db,t.encode(),t,"test","a","document")
        self.claim={"subject":"X","predicate":"studies","value":"finance","modality":"reported_activity","quote":"X studies finance."}
    def tearDown(self):
        self.db.close()
    def test_profile_fingerprints(self):
        self.assertNotEqual(fingerprint(load_profile("general")),fingerprint(load_profile("institution")))
    def test_atomic_retry_and_exhaustion(self):
        bad={**self.claim,"quote":"fabricated"}
        with patch("vectoridata.local.request",return_value=[self.claim,bad]) as mock:
            self.assertEqual(extract(self.db,"http://localhost:8080","test",max_attempts=1)["failed"],1)
            self.assertEqual(stats(self.db)["assertions"],0)
            self.assertEqual(extract(self.db,"http://localhost:8080","test",max_attempts=1)["exhausted"],1)
            self.assertEqual(mock.call_count,1)
    def test_profile_change_is_new_job(self):
        with patch("vectoridata.local.request",return_value=[self.claim]):
            self.assertEqual(extract(self.db,"http://localhost:8080","test")["done"],1)
            self.assertEqual(extract(self.db,"http://localhost:8080","test",profile_name="publication")["failed"],1)
    def test_eval_scope(self):
        deterministic(self.db)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"gold.jsonl"
            gold={"source":"a","predicates":["title","author"],"claims":[
                  {"subject":"source_document","predicate":"title","value":"test","modality":"explicit_metadata"},
                  {"subject":"source_document","predicate":"author","value":"Nobody","modality":"explicit_metadata"}]}
            p.write_text(json.dumps(gold),encoding="utf-8")
            report=evaluate(self.db,p,"rules-v2")
            self.assertEqual(report["micro"]["tp"],1)
            self.assertEqual(report["micro"]["fn"],1)
            self.assertAlmostEqual(report["micro"]["f1"],2/3)
            duplicate={"source":"a","predicates":["title"],"claims":[gold["claims"][0], dict(gold["claims"][0])]}
            p.write_text(json.dumps(duplicate), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate normalised"):
                evaluate(self.db, p)
            p.write_text(json.dumps(gold), encoding="utf-8")
            add(self.db,b"new","new","test","a","document")
            with self.assertRaises(ValueError):evaluate(self.db,p)
