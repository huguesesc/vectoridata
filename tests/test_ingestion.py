import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from vectoridata.store import connect,stats
from vectoridata.ingest import add,join_pages,ingest_path,import_jsonl,manifest,namespace_uri
from vectoridata.evidence import deterministic
from vectoridata.evaluation import evaluate
from vectoridata.search import lexical

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
V2_SCHEMA = """
CREATE TABLE contents(
 id TEXT PRIMARY KEY, raw BLOB NOT NULL, raw_sha TEXT NOT NULL,
 parser TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE sources(
 id INTEGER PRIMARY KEY, uri TEXT NOT NULL, kind TEXT NOT NULL,
 content_id TEXT NOT NULL REFERENCES contents(id),
 observed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(uri, kind, content_id));
CREATE TABLE passages(
 id TEXT PRIMARY KEY, content_id TEXT NOT NULL REFERENCES contents(id),
 start INTEGER NOT NULL, end INTEGER NOT NULL, text TEXT NOT NULL,
 CHECK(start>=0 AND end>start), UNIQUE(content_id,start,end));
CREATE VIRTUAL TABLE passage_fts USING fts5(passage_id UNINDEXED, text, tokenize='unicode61');
CREATE TABLE assertions(
 id INTEGER PRIMARY KEY, passage_id TEXT NOT NULL REFERENCES passages(id),
 subject TEXT NOT NULL, predicate TEXT NOT NULL, value TEXT NOT NULL,
 modality TEXT NOT NULL, quote TEXT NOT NULL,
 start INTEGER NOT NULL, end INTEGER NOT NULL,
 extractor TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'candidate',
 CHECK(start>=0 AND end>start), CHECK(status IN ('candidate','accepted','rejected')),
 UNIQUE(passage_id,subject,predicate,value,modality,start,end,extractor));
CREATE TABLE embeddings(
 passage_id TEXT NOT NULL REFERENCES passages(id), model TEXT NOT NULL,
 revision TEXT NOT NULL, dim INTEGER NOT NULL CHECK(dim>0), vector BLOB NOT NULL,
 PRIMARY KEY(passage_id,model,revision));
CREATE TABLE jobs(
 passage_id TEXT NOT NULL REFERENCES passages(id), extractor TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('done','failed')), detail TEXT,
 PRIMARY KEY(passage_id,extractor));
CREATE TABLE reviews(
 id INTEGER PRIMARY KEY, assertion_id INTEGER NOT NULL REFERENCES assertions(id),
 reviewer TEXT NOT NULL, decision TEXT NOT NULL CHECK(decision IN ('accepted','rejected','candidate')),
 reason TEXT NOT NULL, reviewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
PRAGMA user_version=2;
"""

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
    def test_namespace_does_not_alias_paths(self):
        self.assertEqual(namespace_uri("", "report.txt"), "report.txt")
        self.assertEqual(namespace_uri("set", "report.txt"), "set/report.txt")
        self.assertEqual(namespace_uri("set/", "report.txt"), "set/report.txt")
        self.assertEqual(namespace_uri("dataset:", "report.txt"), "dataset:report.txt")
        self.assertEqual(namespace_uri("africa\\west", "a.txt"), "africa/west/a.txt")
        with self.assertRaises(ValueError):
            namespace_uri("..", "a.txt")
        with self.assertRaises(ValueError):
            namespace_uri("ok", "../a.txt")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"report.txt").write_text("Title: Alpha\n", encoding="utf-8")
            (root/"setreport.txt").write_text("Title: Beta\n", encoding="utf-8")
            self.assertEqual(ingest_path(self.db, root/"report.txt", "set")["ingested"], 1)
            self.assertEqual(ingest_path(self.db, root/"setreport.txt")["ingested"], 1)
            uris=sorted(row[0] for row in self.db.execute("SELECT uri FROM sources"))
            self.assertEqual(uris, ["set/report.txt", "setreport.txt"])
            nested=root/"nested"
            nested.mkdir()
            (nested/"note.txt").write_text("Title: Nested\n", encoding="utf-8")
            self.assertEqual(ingest_path(self.db, nested, "..")["errors"][0]["error"].startswith("source identity"), True)
            self.assertEqual(stats(self.db)["contents"], 2)
    def test_restart_after_reopen_skips_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"docs"
            root.mkdir()
            (root/"a.txt").write_text("first", encoding="utf-8")
            path=Path(d)/"corpus.sqlite"
            db=connect(path)
            self.assertEqual(ingest_path(db, root, "wave")["ingested"], 1)
            db.close()
            db=connect(path)
            try:
                self.assertEqual(ingest_path(db, root, "wave")["skipped"], 1)
                self.assertEqual(db.execute("SELECT uri FROM sources").fetchone()[0], "wave/a.txt")
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 4)
            finally:
                db.close()
    def test_v2_database_migrates_without_data_loss(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"legacy.sqlite"
            text="Title: Legacy corpus\n"
            raw=text.encode()
            legacy=sqlite3.connect(path)
            legacy.executescript(V2_SCHEMA)
            legacy.execute("INSERT INTO contents VALUES(?,?,?,?,?)", ("c1", raw, "sha", "utf8-v1", text))
            legacy.execute("INSERT INTO sources(uri,kind,content_id) VALUES(?,?,?)", ("old.txt", "document", "c1"))
            legacy.execute("INSERT INTO passages VALUES(?,?,?,?,?)", ("p1", "c1", 0, len(text), text))
            legacy.execute("INSERT INTO passage_fts VALUES(?,?)", ("p1", text))
            legacy.commit()
            legacy.close()
            db=connect(path)
            try:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 4)
                self.assertEqual(stats(db)["contents"], 1)
                self.assertEqual(stats(db)["passages"], 1)
                self.assertEqual(stats(db)["segments"], 0)
                self.assertEqual(stats(db)["job_attempts"], 0)
                self.assertEqual(lexical(db, "Legacy")[0]["sources"][0]["uri"], "old.txt")
                self.assertEqual(deterministic(db), 1)
                self.assertEqual(db.execute("SELECT value FROM assertions").fetchone()[0], "Legacy corpus")
            finally:
                db.close()
            rejected=sqlite3.connect(path)
            rejected.execute("PRAGMA user_version=5")
            rejected.commit()
            rejected.close()
            with self.assertRaises(RuntimeError):
                connect(path)
    def test_examples_fixture_contract(self):
        self.assertTrue((EXAMPLES/"report.txt").is_file())
        ingest_path(self.db, EXAMPLES)
        self.assertEqual(import_jsonl(self.db, EXAMPLES/"webpages.jsonl")["ingested"], 2)
        self.assertEqual(deterministic(self.db), 3)
        report={row["sources"][0]["uri"] for row in lexical(self.db, "agricultural")}
        self.assertEqual(report, {"report.txt"})
        self.assertEqual(lexical(self.db, "agriculture"), [])
        senegal={row["sources"][0]["uri"] for row in lexical(self.db, "Senegal")}
        self.assertIn("report.txt", senegal)
        self.assertIn("https://example.invalid/fr", senegal)
        folded={row["sources"][0]["uri"] for row in lexical(self.db, "Sénégal")}
        self.assertIn("https://example.invalid/fr", folded)
        report=evaluate(self.db, EXAMPLES/"gold.jsonl", "rules-v2")
        self.assertEqual(report["micro"]["f1"], 1)
        self.assertEqual(report["invalid_anchors"], 0)
        self.assertEqual(ingest_path(self.db, EXAMPLES)["skipped"], 1)
