"""Lexical retrieval and portable exports."""
import json
import re

def lexical(db,query,limit=10):
    words=re.findall(r"[^\W_]+",query,flags=re.UNICODE)
    if not words:
        return []
    expr=" OR ".join('"'+w+'"' for w in words)
    return [dict(r) for r in db.execute("""SELECT p.id,p.content_id,p.start,p.end,p.text,
        bm25(passage_fts) AS score FROM passage_fts JOIN passages p
        ON p.id=passage_fts.passage_id WHERE passage_fts MATCH ?
        ORDER BY score,p.id LIMIT ?""",(expr,limit))]

def export_jsonl(db,path):
    from pathlib import Path
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    temp=p.with_name(p.name+".tmp")
    with temp.open("w",encoding="utf-8") as file:
        for table in ("sources","passages","assertions"):
            for row in db.execute(f"SELECT * FROM {table} ORDER BY id"):
                file.write(json.dumps({"record_type":table,**dict(row)},ensure_ascii=False)+"\n")
        for row in db.execute("SELECT id,raw_sha,parser FROM contents ORDER BY id"):
            file.write(json.dumps({"record_type":"contents",**dict(row)},ensure_ascii=False)+"\n")
    temp.replace(p)
