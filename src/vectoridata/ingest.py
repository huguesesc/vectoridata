"""Content-addressed, deterministic ingestion with exact character anchors."""
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

SUFFIXES = {".txt", ".md", ".html", ".htm", ".pdf"}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def namespace_uri(prefix, relative):
    """Join a dataset namespace and a relative path without aliasing names.

    Empty prefix keeps the relative path. A prefix that already ends in '/' or ':'
    stays as written. Any other prefix gains a '/' separator, so the namespace
    ``set`` plus ``report.txt`` is ``set/report.txt`` and cannot collide with a
    file whose path is ``setreport.txt``. Backslashes are normalised. Control
    characters, absolute paths and ``.`` / ``..`` segments are rejected.
    """
    if not isinstance(prefix, str) or not isinstance(relative, str):
        raise ValueError("source prefix and path must be strings")
    prefix = prefix.strip().replace("\\", "/")
    relative = relative.strip().replace("\\", "/")
    if any(ord(char) < 32 or ord(char) == 127 for char in prefix + relative):
        raise ValueError("source identity must not contain control characters")
    if not relative or relative.startswith("/"):
        raise ValueError("relative source path must be nonempty and not absolute")
    parts = [part for part in (*prefix.split("/"), *relative.split("/")) if part]
    if any(part in {".", ".."} for part in parts):
        raise ValueError("source identity must not contain dot segments")
    if prefix and prefix[-1] not in "/:":
        prefix += "/"
    return prefix + relative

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

def parser_version(suffix):
    if suffix == ".pdf":
        import pypdf
        return "pypdf-pages-v2:"+pypdf.__version__
    if suffix in {".html",".htm"}:
        return "html-basic-v1"
    return "utf8-v1"

def join_pages(pages):
    parts,segments=[],[]
    offset=0
    for ordinal,page in enumerate(pages,1):
        if ordinal>1:
            parts.append("\n\n")
            offset+=2
        segments.append(("page",ordinal,offset,offset+len(page)))
        parts.append(page)
        offset+=len(page)
    return "".join(parts),segments

def parse_structured(raw, suffix):
    if suffix == ".pdf":
        import io
        try:
            from pypdf import PdfReader
            import pypdf
        except ImportError as exc:
            raise RuntimeError("Install vectoridata[pdf] for PDF support") from exc
        reader = PdfReader(io.BytesIO(raw))
        text,segments=join_pages(page.extract_text() or "" for page in reader.pages)
        return text, "pypdf-pages-v2:"+pypdf.__version__, segments
    text = raw.decode("utf-8-sig", errors="strict")
    if suffix in {".html",".htm"}:
        parser = TextHTML()
        parser.feed(text)
        parser.close()
        return "".join(parser.parts), "html-basic-v1", []
    return text, "utf8-v1", []

def parse(raw,suffix):
    text,version,_=parse_structured(raw,suffix)
    return text,version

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

def add(db, raw, text, parser, uri, kind, segments=None):
    if not isinstance(uri,str) or not uri.strip() or not isinstance(kind,str) or not kind.strip():
        raise ValueError("source and kind must be nonempty strings")
    raw_sha = digest(raw)
    cid = digest((raw_sha+"\0"+parser+"\0"+digest(text.encode())).encode())
    with db:
        inserted = db.execute("INSERT OR IGNORE INTO contents VALUES(?,?,?,?,?)",
                              (cid,raw,raw_sha,parser,text)).rowcount
        db.execute("INSERT OR IGNORE INTO sources(uri,kind,content_id) VALUES(?,?,?)",(uri,kind,cid))
        if inserted:
            regions=segments or []
            previous=0
            for segment_kind,ordinal,start,end in regions:
                if not previous<=start<=end<=len(text):
                    raise ValueError("Invalid segment boundaries")
                db.execute("INSERT INTO segments(content_id,kind,ordinal,start,end) VALUES(?,?,?,?,?)",
                           (cid,segment_kind,ordinal,start,end))
                previous=end
            boundaries=[(s[2],s[3]) for s in regions] if regions else [(0,len(text))]
            for begin,finish in boundaries:
                for a,b in spans(text[begin:finish]):
                    start,end=begin+a,begin+b
                    pid = digest(f"{cid}:{start}:{end}".encode())
                    part = text[start:end]
                    db.execute("INSERT INTO passages VALUES(?,?,?,?,?)",(pid,cid,start,end,part))
                    db.execute("INSERT INTO passage_fts VALUES(?,?)",(pid,part))
        db.execute("""INSERT INTO ingest_manifest(uri,kind,raw_sha,parser,content_id,status,detail)
          VALUES(?,?,?,?,?,'done',NULL) ON CONFLICT(uri,kind,raw_sha,parser) DO UPDATE SET
          content_id=excluded.content_id,status='done',detail=NULL,updated_at=CURRENT_TIMESTAMP""",
          (uri,kind,raw_sha,parser,cid))
    return cid

def manifest_failure(db,uri,kind,raw_sha,parser,error):
    with db:
        db.execute("""INSERT INTO ingest_manifest(uri,kind,raw_sha,parser,status,detail)
          VALUES(?,?,?,?,'failed',?) ON CONFLICT(uri,kind,raw_sha,parser) DO UPDATE SET
          status='failed',detail=excluded.detail,updated_at=CURRENT_TIMESTAMP""",
          (uri,kind,raw_sha,parser,str(error)[:1000]))

def manifest(db,limit=100,failed_only=False):
    return [dict(r) for r in db.execute(
        "SELECT * FROM ingest_manifest WHERE (?=0 OR status='failed') ORDER BY updated_at DESC,uri,raw_sha LIMIT ?",
        (int(failed_only),limit))]

def ingest_path(db, root, prefix=""):
    root = Path(root)
    if not root.exists():
        raise FileNotFoundError(root)
    files = [root] if root.is_file() else sorted(root.rglob("*"))
    result = {"ingested":0,"skipped":0,"errors":[]}
    for path in files:
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in SUFFIXES:
            continue
        relative = path.name if root.is_file() else path.relative_to(root).as_posix()
        try:
            uri = namespace_uri(prefix, relative)
        except ValueError as exc:
            result["errors"].append({"source": str(path), "error": str(exc)})
            continue
        suffix=path.suffix.lower()
        kind="webpage" if suffix in {".html",".htm"} else "document"
        raw_sha,version="unreadable","unavailable:"+suffix
        try:
            raw=path.read_bytes()
            raw_sha=digest(raw)
            version=parser_version(suffix)
            if db.execute("SELECT 1 FROM ingest_manifest WHERE uri=? AND kind=? AND raw_sha=? AND parser=? AND status='done'",
                          (uri,kind,raw_sha,version)).fetchone():
                result["skipped"]+=1
                continue
            text,parser,segments=parse_structured(raw,suffix)
            add(db,raw,text,parser,uri,kind,segments)
            result["ingested"]+=1
        except Exception as exc:
            manifest_failure(db,uri,kind,raw_sha,version,exc)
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
