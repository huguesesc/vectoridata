"""Lexical retrieval and portable exports."""
import json
import re

def lexical(db,query,limit=10):
    words=re.findall(r"[^\W_]+",query,flags=re.UNICODE)
    if not words:
        return []
    expr=" OR ".join('"'+w+'"' for w in words)
    rows = [dict(r) for r in db.execute("""SELECT p.id,p.content_id,p.start,p.end,p.text,
        bm25(passage_fts) AS score FROM passage_fts JOIN passages p
        ON p.id=passage_fts.passage_id WHERE passage_fts MATCH ?
        ORDER BY score,p.id LIMIT ?""",(expr,limit))]
    return attach_sources(db,rows)

def attach_sources(db,rows):
    for row in rows:
        row["segments"]=[dict(r) for r in db.execute(
            "SELECT kind,ordinal,start,end FROM segments WHERE content_id=? AND start<=? AND end>=? ORDER BY ordinal",
            (row["content_id"],row["start"],row["end"]))]
        row["sources"]=[dict(r) for r in db.execute(
            "SELECT uri,kind,observed_at FROM sources WHERE content_id=? ORDER BY uri,kind",
            (row["content_id"],))]
    return rows

def hybrid(db,query,model,revision,device="cpu",limit=10):
    from .vectors import semantic
    # Reciprocal rank fusion avoids adding incomparable retrieval scores.
    pool=max(50,limit*3)
    ranks={}
    items={}
    for rows in (lexical(db,query,pool),semantic(db,query,model,revision,device,pool)):
        for i,row in enumerate(rows,1):
            pid=row["id"]
            items[pid]=row
            ranks[pid]=ranks.get(pid,0)+1/(60+i)
    ordered=sorted(ranks,key=lambda pid:(-ranks[pid],pid))[:limit]
    return attach_sources(db,[{**items[pid],"score":ranks[pid]} for pid in ordered])

def export_jsonl(db,path):
    from pathlib import Path
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    temp=p.with_name(p.name+".tmp")
    with temp.open("w",encoding="utf-8") as file:
        for table in ("sources","passages","assertions","reviews","segments"):
            for row in db.execute(f"SELECT * FROM {table} ORDER BY id"):
                file.write(json.dumps({"record_type":table,**dict(row)},ensure_ascii=False)+"\n")
        for row in db.execute("SELECT id,raw_sha,parser FROM contents ORDER BY id"):
            file.write(json.dumps({"record_type":"contents",**dict(row)},ensure_ascii=False)+"\n")
    temp.replace(p)
