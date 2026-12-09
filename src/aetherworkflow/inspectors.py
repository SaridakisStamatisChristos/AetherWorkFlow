"""Bounded typed previews: values are exact JSON text, never JS numbers."""
from .canonical import canonical

def preview(store,digest,offset=0,limit=50):
    if not 0<=offset<=100_000_000 or not 1<=limit<=100:raise ValueError("preview bounds")
    ref=store.ref(digest);v=store.read(ref);s=ref.schema_
    def exact(x):
        b=canonical(x)
        if len(b)>65536:return "[value exceeds preview limit; export original artifact]"
        return b.decode()
    result={"semantic_digest":ref.semantic_digest,"raw_digest":ref.digest,"schema_json":canonical(s.document()).decode(),"kind":s.kind,"size":ref.size,"offset":offset,"limit":limit,"columns":[],"rows":[],"total":0}
    if s.kind=="table":
        result.update(columns=v.column_names,total=v.num_rows,rows=[[exact(row[c]) for c in v.column_names] for row in v.slice(offset,limit).to_pylist()])
    elif s.kind=="array":
        flat=v.ravel();result.update(columns=["Flat index","Value"],total=int(flat.size),rows=[[str(i),exact(flat[i].item())] for i in range(offset,min(offset+limit,flat.size))])
    elif s.kind=="scalar":
        result.update(columns=["Value"],total=1,rows=[[exact(v)]] if offset==0 else [])
    elif s.kind in ("text","diagnostic"):
        result["text"]=exact(v)
    return result
