"""Optional local dense embedding baseline; exact cosine, not ANN."""
import math
import struct
from pathlib import Path

def encoder(model,device):
    if not Path(model).is_dir():
        raise ValueError("Provide a local model directory; downloads are disabled")
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(model,device=device,local_files_only=True,trust_remote_code=False)

def pack(values):
    values=[float(x) for x in values]
    norm=math.sqrt(sum(x*x for x in values))
    if not values or not math.isfinite(norm) or norm<=0:
        raise ValueError("Invalid embedding")
    return struct.pack("<"+"f"*len(values),*(x/norm for x in values)),len(values)

def embed(db,model,revision,device="cpu",batch_size=16):
    enc=encoder(model,device)
    count=0
    while True:
        rows=db.execute("""SELECT p.id,p.text FROM passages p WHERE NOT EXISTS
          (SELECT 1 FROM embeddings e WHERE e.passage_id=p.id AND e.model=? AND e.revision=?)
          ORDER BY p.id LIMIT ?""",(model,revision,batch_size)).fetchall()
        if not rows:
            return count
        vectors=enc.encode([r["text"] for r in rows],batch_size=batch_size,normalize_embeddings=True)
        with db:
            for row,vec in zip(rows,vectors):
                blob,dim=pack(vec)
                db.execute("INSERT INTO embeddings VALUES(?,?,?,?,?)",(row["id"],model,revision,dim,blob))
                count+=1

def semantic(db,query,model,revision,device="cpu",limit=10):
    import heapq
    enc=encoder(model,device)
    blob,dim=pack(enc.encode([query],normalize_embeddings=True)[0])
    q=struct.unpack("<"+"f"*dim,blob)
    def scores():
        for r in db.execute("SELECT passage_id,dim,vector FROM embeddings WHERE model=? AND revision=?",(model,revision)):
            if r["dim"]!=dim:
                raise ValueError("Embedding dimension mismatch")
            v=struct.unpack("<"+"f"*dim,r["vector"])
            yield sum(a*b for a,b in zip(q,v)),r["passage_id"]
    result=[]
    for score,pid in heapq.nlargest(limit,scores()):
        r=dict(db.execute("SELECT * FROM passages WHERE id=?",(pid,)).fetchone())
        result.append({**r,"score":score})
    return result
