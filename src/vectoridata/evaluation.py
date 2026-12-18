"""Exact-match extraction evaluation on explicitly labelled source versions."""
import json
from collections import Counter

FIELDS=("subject","predicate","value","modality")

def normalized(value):
    if not isinstance(value,str) or not value.strip():
        raise ValueError("Gold claim values must be nonempty strings")
    return " ".join(value.casefold().split())

def key(row):
    return tuple(normalized(row[k]) for k in FIELDS)

def metrics(tp,fp,fn):
    precision=tp/(tp+fp) if tp+fp else None
    recall=tp/(tp+fn) if tp+fn else None
    f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
    return {"tp":tp,"fp":fp,"fn":fn,"precision":precision,"recall":recall,"f1":f1}

def evaluate(db,path,extractor=None,status="candidate"):
    total=Counter()
    by_field={}
    cases=[]
    seen=set()
    with open(path,encoding="utf-8-sig") as file:
        for i,line in enumerate(file,1):
            if not line.strip():
                continue
            row=json.loads(line)
            source=row["source"]
            ids={r[0] for r in db.execute("SELECT content_id FROM sources WHERE uri=?",(source,))}
            cid=row.get("content_id")
            if cid is None:
                if len(ids)!=1:
                    raise ValueError(f"Line {i}: source missing or ambiguous; specify content_id")
                cid=next(iter(ids))
            if cid not in ids or cid in seen:
                raise ValueError(f"Line {i}: invalid or repeated content version")
            seen.add(cid)
            gold=row["claims"]
            if not isinstance(gold,list):
                raise ValueError(f"Line {i}: claims must be list")
            keys=[key(claim) for claim in gold]
            if len(keys)!=len(set(keys)):
                raise ValueError(f"Line {i}: duplicate normalised gold claims")
            expected=set(keys)
            # A gold row is exhaustive only for its declared predicates.
            predicates=row.get("predicates")
            if not isinstance(predicates,list) or not predicates or not all(isinstance(p,str) and p.strip() for p in predicates):
                raise ValueError(f"Line {i}: declare exhaustively annotated predicates")
            allowed={normalized(p) for p in predicates}
            if any(k[1] not in allowed for k in expected):
                raise ValueError(f"Line {i}: gold predicate outside declared scope")
            predicted=set()
            bad_anchors=0
            for a in db.execute("""SELECT a.*,p.start AS ps,p.end AS pe,c.text AS source_text
                FROM assertions a JOIN passages p ON p.id=a.passage_id JOIN contents c ON c.id=p.content_id
                WHERE p.content_id=? AND (? IS NULL OR a.extractor=?) AND (?='all' OR a.status=?)""",(cid,extractor,extractor,status,status)):
                k=key(a)
                if k[1] not in allowed:
                    continue
                if not a["ps"]<=a["start"]<a["end"]<=a["pe"] or a["source_text"][a["start"]:a["end"]]!=a["quote"]:
                    bad_anchors+=1
                    continue
                predicted.add(k)
            tp,fp,fn=expected&predicted,predicted-expected,expected-predicted
            total.update({"tp":len(tp),"fp":len(fp),"fn":len(fn),"invalid_anchors":bad_anchors})
            for field in allowed:
                count=by_field.setdefault(field,Counter())
                count.update({"tp":sum(k[1]==field for k in tp),"fp":sum(k[1]==field for k in fp),"fn":sum(k[1]==field for k in fn)})
            cases.append({"source":source,"content_id":cid,"invalid_anchors":bad_anchors,
                          **metrics(len(tp),len(fp),len(fn))})
    return {"documents":len(cases),"micro":metrics(total["tp"],total["fp"],total["fn"]),
            "invalid_anchors":total["invalid_anchors"],"by_predicate":{k:metrics(v["tp"],v["fp"],v["fn"]) for k,v in sorted(by_field.items())},
            "cases":cases,"scope":"normalized exact match on exhaustively labelled predicates; not semantic equivalence or entailment"}
