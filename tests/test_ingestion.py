import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from vectoridata.store import connect,stats
from vectoridata.ingest import add,join_pages,ingest_path,manifest
from vectoridata.search import lexical

class IngestionTests(unittest.TestCase):
    def setUp(self):
        self.db=connect(":memory:")
    def tearDown(self):
        self.db.close()
    def test_page_boundaries_and_empty_pages(self):
        text,segments=join_pages(["Page one agriculture","","Page three finance"])
        add(self.db,b"pdf fixture",text,"fixture","a.pdf","document",segments)
        self.assertEqual(len(segments),3)
        self.assertEqual(stats(self.db)["segments"],3)
        results=lexical(self.db,"finance")
        self.assertEqual(results[0]["segments"][0]["ordinal"],3)
        for p in self.db.execute("SELECT * FROM passages"):
            self.assertEqual(text[p["start"]:p["end"]],p["text"])
            self.assertNotIn("Page one",p["text"] if "finance" in p["text"] else "")
    def test_resumption_changes_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/"a.txt";p.write_text("first",encoding="utf-8")
            self.assertEqual(ingest_path(self.db,root)["ingested"],1)
            with patch("vectoridata.ingest.parse_structured",side_effect=AssertionError("must skip")):
                self.assertEqual(ingest_path(self.db,root)["skipped"],1)
            p.write_text("changed",encoding="utf-8")
            self.assertEqual(ingest_path(self.db,root)["ingested"],1)
            p.write_bytes(b"\xff")
            self.assertEqual(len(ingest_path(self.db,root)["errors"]),1)
            self.assertEqual(len(manifest(self.db,failed_only=True)),1)
            self.assertEqual(stats(self.db)["contents"],2)
    def test_real_pdf_blank_pages(self):
        try:
            from pypdf import PdfWriter
        except ImportError:
            self.skipTest("optional pypdf unavailable")
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"blank.pdf"
            writer=PdfWriter()
            writer.add_blank_page(width=100,height=100)
            writer.add_blank_page(width=100,height=100)
            writer.write(path)
            self.assertEqual(ingest_path(self.db,path)["ingested"],1)
            self.assertEqual(stats(self.db)["segments"],2)
            self.assertEqual(stats(self.db)["passages"],0)
