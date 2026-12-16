"""Command-line entrypoint."""
import argparse
import json
from .store import connect,stats
from .ingest import ingest_path,import_jsonl,manifest
from .evidence import deterministic,validate
from .search import lexical,export_jsonl,hybrid,attach_sources
from .review import review,inspect

def positive(value):
    n=int(value)
    if n<=0:
        raise argparse.ArgumentTypeError("must be positive")
    return n

def main(argv=None):
    p=argparse.ArgumentParser(prog="vectoridata")
    p.add_argument("--db",default="workspace/corpus.sqlite")
    sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("init","stats","rules","validate"):
        sub.add_parser(name)
    x=sub.add_parser("ingest");x.add_argument("path");x.add_argument("--source-prefix",default="")
    x=sub.add_parser("import-jsonl");x.add_argument("path")
    x=sub.add_parser("manifest");x.add_argument("--limit",type=positive,default=100);x.add_argument("--failed-only",action="store_true")
    x=sub.add_parser("search");x.add_argument("query");x.add_argument("--limit",type=positive,default=10)
    x=sub.add_parser("export");x.add_argument("path")
    x=sub.add_parser("inspect");x.add_argument("content_id")
    x=sub.add_parser("review");x.add_argument("assertion_id",type=positive);x.add_argument("decision",choices=["accepted","rejected","candidate"]);x.add_argument("--reviewer",required=True);x.add_argument("--reason",required=True)
    for name in ("embed","semantic-search","hybrid-search"):
        x=sub.add_parser(name);x.add_argument("--model",required=True);x.add_argument("--revision",required=True)
        x.add_argument("--device",default="cpu",choices=["cpu","cuda"])
        if name=="embed":x.add_argument("--batch-size",type=positive,default=16)
        else:
            x.add_argument("query");x.add_argument("--limit",type=positive,default=10)
    x=sub.add_parser("extract");x.add_argument("--endpoint",default="http://127.0.0.1:8080/v1/chat/completions");x.add_argument("--model",required=True);x.add_argument("--limit",type=positive,default=10)
    x.add_argument("--profile",default="general");x.add_argument("--revision",default="unversioned");x.add_argument("--max-attempts",type=positive,default=3)
    sub.add_parser("profiles")
    x=sub.add_parser("evaluate");x.add_argument("gold");x.add_argument("--extractor");x.add_argument("--status",choices=["candidate","accepted","rejected","all"],default="candidate")
    a=p.parse_args(argv)
    db=connect(a.db)
    try:
        if a.cmd in ("init","stats"): out=stats(db)
        elif a.cmd=="ingest":out=ingest_path(db,a.path,a.source_prefix)
        elif a.cmd=="import-jsonl":out=import_jsonl(db,a.path)
        elif a.cmd=="manifest":out=manifest(db,a.limit,a.failed_only)
        elif a.cmd=="rules":out={"matched_candidates":deterministic(db)}
        elif a.cmd=="validate":out=validate(db)
        elif a.cmd=="search":out=lexical(db,a.query,a.limit)
        elif a.cmd=="export":
            from pathlib import Path
            if Path(a.path).resolve()==Path(a.db).resolve():
                raise ValueError("Export path must not be the database")
            export_jsonl(db,a.path);out={"export":a.path}
        elif a.cmd=="inspect":out=inspect(db,a.content_id)
        elif a.cmd=="review":out=review(db,a.assertion_id,a.decision,a.reviewer,a.reason)
        elif a.cmd=="hybrid-search":out=hybrid(db,a.query,a.model,a.revision,a.device,a.limit)
        elif a.cmd=="embed":
            from .vectors import embed
            out={"embedded":embed(db,a.model,a.revision,a.device,a.batch_size)}
        elif a.cmd=="semantic-search":
            from .vectors import semantic
            out=attach_sources(db,semantic(db,a.query,a.model,a.revision,a.device,a.limit))
        elif a.cmd=="extract":
            from .local import extract
            out=extract(db,a.endpoint,a.model,a.limit,a.profile,a.revision,a.max_attempts)
        elif a.cmd=="profiles":
            from .profiles import BUILTINS,load_profile
            out={name:load_profile(name) for name in BUILTINS}
        elif a.cmd=="evaluate":
            from .evaluation import evaluate
            out=evaluate(db,a.gold,a.extractor,a.status)
        print(json.dumps(out,ensure_ascii=True,indent=2))
        return int(isinstance(out,dict) and bool(out.get("errors") or out.get("invalid_anchors") or out.get("failed") or out.get("exhausted")))
    finally:
        db.close()
