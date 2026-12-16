"""Candidate assertions with exact source alignment. Not entailment validation."""
import re

def record(db, passage, subject, predicate, value, modality, quote, extractor):
    fields = (subject,predicate,value,modality,quote,extractor)
    if not all(isinstance(x,str) and x.strip() for x in fields):
        raise ValueError("All assertion fields must be nonempty strings")
    if modality not in {"explicit_metadata","reported_activity","stated_mission","future_plan","third_party","negated","other"}:
        raise ValueError("Unknown modality")
    offset = passage["text"].find(quote)
    if offset < 0:
        raise ValueError("Evidence quote not found verbatim")
    if passage["text"].find(quote,offset+1) >= 0:
        raise ValueError("Ambiguous repeated evidence quote; supply longer quote")
    start = passage["start"]+offset
    end = start+len(quote)
    db.execute("""INSERT OR IGNORE INTO assertions
       (passage_id,subject,predicate,value,modality,quote,start,end,extractor)
       VALUES(?,?,?,?,?,?,?,?,?)""",
       (passage["id"],subject,predicate,value,modality,quote,start,end,extractor))

RULES = {
    "title": r"(?im)^Title[ \t]*:[ \t]*([^\r\n]+)",
    "author": r"(?im)^Authors?[ \t]*:[ \t]*([^\r\n]+)",
    "publication_date": r"(?im)^Publication date[ \t]*:[ \t]*([^\r\n]+)",
    "doi_mention": r"(?i)\b10\.\d{4,9}/[-._;()/:A-Z0-9]+",
}

def deterministic(db):
    count=0
    with db:
        for p in db.execute("SELECT * FROM passages ORDER BY id"):
            for field,pattern in RULES.items():
                for m in re.finditer(pattern,p["text"]):
                    value = m.group(1).strip() if m.lastindex else m.group(0).rstrip(".,;")
                    try:
                        record(db,p,"source_document",field,value,"explicit_metadata",m.group(0),"rules-v2")
                        count+=1
                    except ValueError:
                        continue
    return count

def validate(db):
    errors=[]
    for a in db.execute("""SELECT a.id,a.start,a.end,a.quote,p.start AS ps,p.end AS pe,c.text
        FROM assertions a JOIN passages p ON p.id=a.passage_id
        JOIN contents c ON c.id=p.content_id"""):
        if not (a["ps"]<=a["start"]<a["end"]<=a["pe"]) or a["text"][a["start"]:a["end"]] != a["quote"]:
            errors.append(a["id"])
    return {"invalid_anchors":errors,"valid":not errors,"scope":"offset and quote integrity only"}
