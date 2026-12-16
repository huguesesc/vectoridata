import unittest
from unittest.mock import patch
from vectoridata.store import connect
from vectoridata.ingest import add
from vectoridata.evidence import deterministic
from vectoridata.review import review,inspect
from vectoridata.search import lexical,hybrid

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.db=connect(":memory:")
        t="Title: Test\nResearch on agricultural productivity."
        self.cid=add(self.db,t.encode(),t,"test","a","document")
        deterministic(self.db)
    def tearDown(self):
        self.db.close()
    def test_review_history(self):
        aid=self.db.execute("SELECT id FROM assertions").fetchone()[0]
        review(self.db,aid,"accepted","human","checked source")
        review(self.db,aid,"rejected","human","correction")
        self.assertEqual(self.db.execute("SELECT count(*) FROM reviews").fetchone()[0],2)
        self.assertEqual(inspect(self.db,self.cid)["assertions"][0]["status"],"rejected")
    def test_sources_and_hybrid(self):
        results=lexical(self.db,"agriculture productivity")
        self.assertEqual(results[0]["sources"][0]["uri"],"a")
        with patch("vectoridata.vectors.semantic",return_value=results):
            found=hybrid(self.db,"productivity","local","test")
        self.assertEqual(found[0]["id"],results[0]["id"])
        self.assertAlmostEqual(found[0]["score"],2/61)
