"""Explicit human review decisions and source inspection."""
def review(db,assertion_id,decision,reviewer,reason):
    if decision not in {"accepted","rejected","candidate"}:
        raise ValueError("Invalid decision")
    if not reviewer.strip() or not reason.strip():
        raise ValueError("Reviewer and reason required")
    with db:
        assertion=db.execute("SELECT a.*,c.text AS source_text FROM assertions a JOIN passages p ON p.id=a.passage_id JOIN contents c ON c.id=p.content_id WHERE a.id=?",(assertion_id,)).fetchone()
        if assertion is None:
            raise ValueError("Unknown assertion")
        if decision=="accepted" and assertion["source_text"][assertion["start"]:assertion["end"]]!=assertion["quote"]:
            raise ValueError("Cannot accept invalid evidence anchor")
        db.execute("INSERT INTO reviews(assertion_id,reviewer,decision,reason) VALUES(?,?,?,?)",(assertion_id,reviewer,decision,reason))
        db.execute("UPDATE assertions SET status=? WHERE id=?",(decision,assertion_id))
    return {"assertion_id":assertion_id,"decision":decision}

def inspect(db,content_id):
    c=db.execute("SELECT id,raw_sha,parser,text FROM contents WHERE id=?",(content_id,)).fetchone()
    if c is None:
        raise ValueError("Unknown content ID")
    return {"content":dict(c),"segments":[dict(x) for x in db.execute("SELECT * FROM segments WHERE content_id=? ORDER BY ordinal",(content_id,))],"sources":[dict(x) for x in db.execute("SELECT * FROM sources WHERE content_id=? ORDER BY id",(content_id,))],
      "assertions":[dict(x) for x in db.execute("SELECT a.* FROM assertions a JOIN passages p ON p.id=a.passage_id WHERE p.content_id=? ORDER BY a.start,a.id",(content_id,))]}
