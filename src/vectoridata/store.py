"""Canonical SQLite storage. One writer; foreign keys and transactions enforced."""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS contents(
 id TEXT PRIMARY KEY, raw BLOB NOT NULL, raw_sha TEXT NOT NULL,
 parser TEXT NOT NULL, text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sources(
 id INTEGER PRIMARY KEY, uri TEXT NOT NULL, kind TEXT NOT NULL,
 content_id TEXT NOT NULL REFERENCES contents(id),
 observed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 UNIQUE(uri, kind, content_id)
);
CREATE TABLE IF NOT EXISTS passages(
 id TEXT PRIMARY KEY, content_id TEXT NOT NULL REFERENCES contents(id),
 start INTEGER NOT NULL, end INTEGER NOT NULL, text TEXT NOT NULL,
 CHECK(start>=0 AND end>start), UNIQUE(content_id,start,end)
);
CREATE VIRTUAL TABLE IF NOT EXISTS passage_fts USING fts5(passage_id UNINDEXED, text, tokenize='unicode61');
CREATE TABLE IF NOT EXISTS assertions(
 id INTEGER PRIMARY KEY, passage_id TEXT NOT NULL REFERENCES passages(id),
 subject TEXT NOT NULL, predicate TEXT NOT NULL, value TEXT NOT NULL,
 modality TEXT NOT NULL, quote TEXT NOT NULL,
 start INTEGER NOT NULL, end INTEGER NOT NULL,
 extractor TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'candidate',
 CHECK(start>=0 AND end>start), CHECK(status IN ('candidate','accepted','rejected')),
 UNIQUE(passage_id,subject,predicate,value,modality,start,end,extractor)
);
CREATE TABLE IF NOT EXISTS embeddings(
 passage_id TEXT NOT NULL REFERENCES passages(id), model TEXT NOT NULL,
 revision TEXT NOT NULL, dim INTEGER NOT NULL CHECK(dim>0), vector BLOB NOT NULL,
 PRIMARY KEY(passage_id,model,revision)
);
CREATE TABLE IF NOT EXISTS jobs(
 passage_id TEXT NOT NULL REFERENCES passages(id), extractor TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('done','failed')), detail TEXT,
 PRIMARY KEY(passage_id,extractor)
);
CREATE TABLE IF NOT EXISTS reviews(
 id INTEGER PRIMARY KEY, assertion_id INTEGER NOT NULL REFERENCES assertions(id),
 reviewer TEXT NOT NULL, decision TEXT NOT NULL CHECK(decision IN ('accepted','rejected','candidate')),
 reason TEXT NOT NULL, reviewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS segments(
 id INTEGER PRIMARY KEY, content_id TEXT NOT NULL REFERENCES contents(id),
 kind TEXT NOT NULL, ordinal INTEGER NOT NULL CHECK(ordinal>0),
 start INTEGER NOT NULL CHECK(start>=0), end INTEGER NOT NULL CHECK(end>=start),
 UNIQUE(content_id,kind,ordinal)
);
CREATE TABLE IF NOT EXISTS ingest_manifest(
 uri TEXT NOT NULL, kind TEXT NOT NULL, raw_sha TEXT NOT NULL, parser TEXT NOT NULL,
 content_id TEXT REFERENCES contents(id), status TEXT NOT NULL CHECK(status IN ('done','failed')),
 detail TEXT, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(uri,kind,raw_sha,parser)
);
CREATE INDEX IF NOT EXISTS idx_passages_content ON passages(content_id,start,end);
CREATE INDEX IF NOT EXISTS idx_sources_content ON sources(content_id);
CREATE INDEX IF NOT EXISTS idx_assertions_passage ON assertions(passage_id);
CREATE INDEX IF NOT EXISTS idx_manifest_status ON ingest_manifest(status);
CREATE TABLE IF NOT EXISTS job_attempts(
 passage_id TEXT NOT NULL REFERENCES passages(id), extractor TEXT NOT NULL,
 attempts INTEGER NOT NULL CHECK(attempts>=0),
 updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(passage_id,extractor)
);
PRAGMA user_version=4;
"""

def connect(path):
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=10000")
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version not in (0, 1, 2, 3, 4):
        db.close()
        raise RuntimeError(f"Unsupported schema version {version}")
    db.executescript(SCHEMA)
    return db

def stats(db):
    result = {t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("contents","sources","passages","assertions","embeddings","jobs","reviews","segments","ingest_manifest","job_attempts")}
    result["job_status"] = dict(db.execute("SELECT status,count(*) FROM jobs GROUP BY status"))
    result["ingest_status"] = dict(db.execute("SELECT status,count(*) FROM ingest_manifest GROUP BY status"))
    return result
