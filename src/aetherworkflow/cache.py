"""Semantic cache: exact inputs, current code/environment, verified actual origin."""
import uuid
from .canonical import canonical,loads,digest
from .contracts import Node,ArtifactRef,schema_equal
from .registry import resolve,infer_outputs
from .store import IntegrityError

SCHEMA_SQL="""
CREATE TABLE IF NOT EXISTS cache_entries(key TEXT PRIMARY KEY, outputs BLOB NOT NULL, origin_run TEXT NOT NULL REFERENCES runs(id), origin_node TEXT NOT NULL, origin_attempt TEXT NOT NULL REFERENCES attempts(id), created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cache_quarantine(id TEXT PRIMARY KEY, key TEXT NOT NULL, entry BLOB NOT NULL, reason TEXT NOT NULL, utc TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS cache_quarantine_key ON cache_quarantine(key);
"""

def key_for(node,inputs,seed,body):
    spec,p=resolve(node)
    if not spec.pure or (spec.seed_policy=="required" and seed is None):
        return None
    return digest({"domain":"aetherworkflow.cache.v1","operation":node.operation_id,"version":node.version,
                   "implementation":body["operations"][node.operation_id]["fingerprint"],
                   "parameters":p.document(),"inputs":[{"port":port.name,"semantic_digest":inputs[port.name].semantic_digest if port.name in inputs else None} for port in spec.inputs],
                   "output_schema_version":1,"output_ports":[port.document() for port in spec.outputs],
                   "numerical_threads":body["settings"]["numerical_threads"],"seed":seed,
                   "environment":body["environment_fingerprint"]})

def _refs(doc):return {k:ArtifactRef.model_validate(v) for k,v in doc.items()}
def _docs(refs):return {k:r.document() for k,r in sorted(refs.items())}

def verify_outputs(store,node,inputs,refs):
    spec,p=resolve(node)
    expected=infer_outputs(spec,p,{k:v.schema_ for k,v in inputs.items()},complete=True)
    if set(refs)!=set(expected):
        raise IntegrityError("cached output port set mismatch")
    for port in spec.outputs:
        r=refs[port.name];port.accept(r.schema_)
        if expected[port.name] is not None and not schema_equal(expected[port.name],r.schema_):
            raise IntegrityError("cached output schema mismatch")
        if store.ref(r.semantic_digest)!=r:
            raise IntegrityError("cached semantic reference mismatch")
        store.read(r)

def quarantine(c,key,row,reason,ts):
    entry={k:row[k] for k in ("key","origin_run","origin_node","origin_attempt","created")}
    entry["outputs"]=loads(row["outputs"])
    c.execute("INSERT INTO cache_quarantine VALUES(?,?,?,?,?)",(uuid.uuid4().hex,key,canonical(entry),str(reason)[:4096],ts))
    c.execute("DELETE FROM cache_entries WHERE key=?",(key,))

def lookup(store,ledger,run,n,node,inputs,seed,key):
    from .ledger import now
    with store.connection() as c:
        row=c.execute("SELECT * FROM cache_entries WHERE key=?",(key,)).fetchone()
        if row is None:
            bad=c.execute("SELECT reason FROM cache_quarantine WHERE key=? ORDER BY rowid DESC LIMIT 1",(key,)).fetchone()
            return ("quarantined",None,bad[0]) if bad else ("miss",None,None)
        try:
            output_docs=loads(row["outputs"]);refs=_refs(output_docs)
            origin=c.execute("SELECT n.state,n.inputs,n.outputs,n.seed,r.plan,a.status AS attempt_status FROM logical_nodes n JOIN runs r ON r.id=n.run_id JOIN attempts a ON a.run_id=n.run_id AND a.node_id=n.node_id WHERE n.run_id=? AND n.node_id=? AND a.id=?",(row["origin_run"],row["origin_node"],row["origin_attempt"])).fetchone()
            if origin is None or origin["state"]!="succeeded" or origin["attempt_status"]!="succeeded" or origin["outputs"]!=canonical(output_docs):
                raise IntegrityError("cache entry lacks actual successful origin")
            body=loads(origin["plan"])["body"]
            old=next(x for x in body["graph"]["nodes"] if x["id"]==row["origin_node"])
            old_node=Node.model_validate({**old,"parameters":body["resolved_parameters"][row["origin_node"]]})
            old_seed=None if origin["seed"] is None else loads(origin["seed"])
            if key_for(old_node,_refs(loads(origin["inputs"])),old_seed,body)!=key:
                raise IntegrityError("cache origin key mismatch")
            verify_outputs(store,node,inputs,refs)
        except Exception as exc:
            reason=(type(exc).__name__+": "+str(exc))[:4096]
        else:
            return ("hit",(refs,{"key":key,"run_id":row["origin_run"],"node_id":row["origin_node"],"attempt_id":row["origin_attempt"]}),None)
    with store.transaction() as c:
        current=c.execute("SELECT * FROM cache_entries WHERE key=?",(key,)).fetchone()
        if current is not None:quarantine(c,key,current,reason,now())
        ledger._event(c,run,"cache_quarantined",n,payload={"key":key,"diagnostic":reason})
    return ("quarantined",None,reason)

def publish_entry(c,key,refs,a,ts):
    docs=canonical(_docs(refs))
    row=c.execute("SELECT * FROM cache_entries WHERE key=?",(key,)).fetchone()
    if row is not None:
        if row["outputs"]==docs:
            return "existing_identical"
        quarantine(c,key,row,"conflicting output for equal semantic key",ts)
        return "conflicting_output_quarantined"
    c.execute("INSERT INTO cache_entries VALUES(?,?,?,?,?,?)",(key,docs,a.run_id,a.node,a.id,ts))
    return "stored"
