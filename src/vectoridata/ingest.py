"""Content-addressed, deterministic ingestion with exact character anchors."""
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

SUFFIXES = {".txt", ".md", ".html", ".htm", ".pdf"}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

class TextHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0
    def handle_starttag(self, tag, attrs):
        if tag in {"script","style","template","noscript"}:
            self.hidden += 1
        if not self.hidden and tag in {"p","div","section","article","br","li","h1","h2","h3","tr"}:
            self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag in {"script","style","template","noscript"}:
            self.hidden = max(0, self.hidden-1)
        elif not self.hidden and tag in {"p","div","section","article","li","h1","h2","h3","tr"}:
            self.parts.append("\n")
    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

def parse(raw, suffix):
    if suffix == ".pdf":
        import io
        try:
            from pypdf import PdfReader
            import pypdf
        except ImportError as exc:
            raise RuntimeError("Install vectoridata[pdf] for PDF support") from exc
        reader = PdfReader(io.BytesIO(raw))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages), "pypdf:"+pypdf.__version__
    text = raw.decode("utf-8-sig", errors="strict")
    if suffix in {".html",".htm"}:
        parser = TextHTML()
        parser.feed(text)
        parser.close()
        return "".join(parser.parts), "html-basic-v1"
    return text, "utf8-v1"

def spans(text, size=1600, overlap=200):
    if not 0 <= overlap < size:
        raise ValueError("Require 0 <= overlap < size")
    start = 0
    while start < len(text):
        end = min(start+size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start+size//2, end)
            if boundary > start+overlap:
                end = boundary
        if text[start:end].strip():
            yield start,end
        if end == len(text):
            break
        start = max(start+1,end-overlap)

def add(db, raw, text, parser, uri, kind):
    if not isinstance(uri,str) or not uri.strip() or not isinstance(kind,str) or not kind.strip():
        raise ValueError("source and kind must be nonempty strings")
    raw_sha = digest(raw)
    cid = digest((raw_sha+"\0"+parser+"\0"+digest(text.encode())).encode())
    with db:
        inserted = db.execute("INSERT OR IGNORE INTO contents VALUES(?,?,?,?,?)",
                              (cid,raw,raw_sha,parser,text)).rowcount
        db.execute("INSERT OR IGNORE INTO sources(uri,kind,content_id) VALUES(?,?,?)",(uri,kind,cid))
        if inserted:
            for start,end in spans(text):
                pid = digest(f"{cid}:{start}:{end}".encode())
                part = text[start:end]
                db.execute("INSERT INTO passages VALUES(?,?,?,?,?)",(pid,cid,start,end,part))
                db.execute("INSERT INTO passage_fts VALUES(?,?)",(pid,part))
    return cid

def ingest_path(db, root, prefix=""):
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError(root)
    files = [root] if root.is_file() else sorted(root.rglob("*"))
    result = {"ingested":0,"errors":[]}
    for path in files:
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in SUFFIXES:
            continue
        try:
            raw = path.read_bytes()
            text, parser = parse(raw,path.suffix.lower())
            relative = path.name if root.is_file() else path.relative_to(root).as_posix()
            kind = "webpage" if path.suffix.lower() in {".html",".htm"} else "document"
            add(db,raw,text,parser,prefix+relative,kind)
            result["ingested"] += 1
        except Exception as exc:
            result["errors"].append({"source":str(path),"error":str(exc)})
    return result

def import_jsonl(db, path):
    result = {"ingested":0,"errors":[]}
    with open(path,encoding="utf-8-sig") as file:
        for i,line in enumerate(file,1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                text = row["text"]
                if not isinstance(text,str):
                    raise ValueError("text must be a string")
                add(db,text.encode(),text,"collected-text-v1",row["source"],row.get("kind","webpage"))
                result["ingested"] += 1
            except Exception as exc:
                result["errors"].append({"line":i,"error":str(exc)})
    return result
