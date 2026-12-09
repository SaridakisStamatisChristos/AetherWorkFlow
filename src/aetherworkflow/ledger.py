"""Controller-owned transactional logical node, attempt and event ledger."""
import copy
import uuid
from dataclasses import dataclass
from datetime import datetime,timezone
from .canonical import canonical,loads
from .contracts import ArtifactRef,Node,schema_equal
from .registry import resolve,infer_outputs
from .artifacts import decode
from .store import IntegrityError
from .errors import ResourceRefused

SUCCESS={"succeeded","cached"}
TERMINAL=SUCCESS|{"failed","blocked","cancelled","interrupted","timed_out","resource_refused"}

SCHEMA_SQL="""
CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, plan_id TEXT NOT NULL, revision TEXT NOT NULL REFERENCES revisions(id), plan BLOB NOT NULL, mode TEXT NOT NULL, status TEXT NOT NULL, epoch INTEGER NOT NULL, cancel_requested INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS logical_nodes(run_id TEXT NOT NULL REFERENCES runs(id), node_id TEXT NOT NULL, state TEXT NOT NULL, inputs BLOB NOT NULL, outputs BLOB NOT NULL, seed BLOB, cache_origin BLOB, diagnostic TEXT, PRIMARY KEY(run_id,node_id));
CREATE TABLE IF NOT EXISTS attempts(id TEXT PRIMARY KEY, run_id TEXT NOT NULL, node_id TEXT NOT NULL, epoch INTEGER NOT NULL, lease TEXT NOT NULL UNIQUE, status TEXT NOT NULL, seed BLOB, started TEXT NOT NULL, finished TEXT, elapsed REAL, diagnostic TEXT, worker_meta BLOB, FOREIGN KEY(run_id,node_id) REFERENCES logical_nodes(run_id,node_id));
CREATE TABLE IF NOT EXISTS events(run_id TEXT NOT NULL REFERENCES runs(id), seq INTEGER NOT NULL, kind TEXT NOT NULL, node_id TEXT, attempt_id TEXT, utc TEXT NOT NULL, payload BLOB NOT NULL, PRIMARY KEY(run_id,seq));
CREATE INDEX IF NOT EXISTS attempts_by_run ON attempts(run_id,node_id);
"""

def now():
    return datetime.now(timezone.utc).isoformat()

def bounded_error(exc):
    return (type(exc).__name__+": "+str(exc))[:4096]

def _doc(refs):
    return {k:v.document() for k,v in sorted(refs.items())}

def _refs(doc):
    return {k:ArtifactRef.model_validate(v) for k,v in doc.items()}

@dataclass(frozen=True)
class Attempt:
    id: str
    run_id: str
    node: str
    epoch: int
    lease: str

@dataclass(frozen=True)
class RunRecord:
    _snapshot: dict
    @property
    def id(self):return self._snapshot["id"]
    @property
    def status(self):return self._snapshot["status"]
    @property
    def nodes(self):return copy.deepcopy(self._snapshot["nodes"])
    @property
    def attempts(self):return copy.deepcopy(self._snapshot["attempts"])
    def document(self):return copy.deepcopy(self._snapshot)
    def output(self,node,port):
        data=self._snapshot["nodes"].get(node)
        if not data or data["state"] not in SUCCESS or port not in data["outputs"]:
            raise ValueError("no committed successful output at selected port")
        return ArtifactRef.model_validate(data["outputs"][port])

class RunLedger:
    def __init__(self,store):
        self.store=store

    def _event(self,c,run,kind,node=None,attempt=None,payload=None):
        seq=c.execute("SELECT COALESCE(MAX(seq),0)+1 FROM events WHERE run_id=?",(run,)).fetchone()[0]
        ts=now()
        c.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?)",(run,seq,kind,node,attempt,ts,canonical(payload or {})))
        c.execute("UPDATE runs SET updated=? WHERE id=?",(ts,run))

    def create(self,plan,mode):
        run=uuid.uuid4().hex;ts=now()
        with self.store.transaction() as c:
            c.execute("INSERT INTO runs(id,plan_id,revision,plan,mode,status,epoch,created,updated) VALUES(?,?,?,?,?,?,?,?,?)",(run,plan.id,plan.revision,canonical(plan.document()),mode,"queued",1,ts,ts))
            c.executemany("INSERT INTO logical_nodes(run_id,node_id,state,inputs,outputs) VALUES(?,?,?,?,?)",[(run,n,"pending",b"{}",b"{}") for n in plan.order])
            self._event(c,run,"run_created",payload={"state":"queued","plan_id":plan.id,"nodes":list(plan.order)})
            c.execute("UPDATE runs SET status='running' WHERE id=?",(run,))
            self._event(c,run,"run_started",payload={"state":"running","mode":mode})
        return run

    def states(self,run):
        with self.store.connection() as c:
            return {r[0]:r[1] for r in c.execute("SELECT node_id,state FROM logical_nodes WHERE run_id=?",(run,))}

    def node(self,run,node):
        with self.store.connection() as c:
            r=c.execute("SELECT * FROM logical_nodes WHERE run_id=? AND node_id=?",(run,node)).fetchone()
        if r is None:raise IntegrityError("unknown logical node")
        return self._node_doc(r)

    @staticmethod
    def _node_doc(r):
        return {"state":r["state"],"inputs":loads(r["inputs"]),"outputs":loads(r["outputs"]),
                "seed":None if r["seed"] is None else loads(r["seed"]),
                "cache_origin":None if r["cache_origin"] is None else loads(r["cache_origin"]),"diagnostic":r["diagnostic"]}

    def ready(self,run,node,predecessors):
        with self.store.transaction() as c:
            r=c.execute("SELECT status,cancel_requested FROM runs WHERE id=?",(run,)).fetchone()
            if r is None or r["status"]!="running" or r["cancel_requested"]:
                raise IntegrityError("run not accepting dispatch")
            for p in predecessors:
                s=c.execute("SELECT state FROM logical_nodes WHERE run_id=? AND node_id=?",(run,p)).fetchone()
                if not s or s[0] not in SUCCESS:
                    raise IntegrityError("uncommitted predecessor")
            cur=c.execute("UPDATE logical_nodes SET state='ready' WHERE run_id=? AND node_id=? AND state='pending'",(run,node))
            if cur.rowcount!=1:raise IntegrityError("invalid ready transition")
            self._event(c,run,"node_ready",node,payload={"state":"ready"})

    def begin_attempt(self,run,node,inputs,seed,attempt_cap):
        aid=uuid.uuid4().hex;lease=uuid.uuid4().hex
        with self.store.transaction() as c:
            r=c.execute("SELECT * FROM runs WHERE id=?",(run,)).fetchone()
            if r["status"]!="running" or r["cancel_requested"]:
                raise IntegrityError("run not accepting attempts")
            if c.execute("SELECT COUNT(*) FROM attempts WHERE run_id=?",(run,)).fetchone()[0]>=attempt_cap:
                raise ResourceRefused("attempt cap exhausted")
            previous=c.execute("SELECT COUNT(*) FROM attempts WHERE run_id=? AND node_id=?",(run,node)).fetchone()[0]
            if previous:
                old=c.execute("SELECT inputs,seed FROM logical_nodes WHERE run_id=? AND node_id=?",(run,node)).fetchone()
                if old["inputs"]!=canonical(_doc(inputs)) or old["seed"]!=(None if seed is None else canonical(seed)):
                    raise IntegrityError("retry changed logical inputs or seed")
            cur=c.execute("UPDATE logical_nodes SET state='running',inputs=?,seed=?,diagnostic=NULL WHERE run_id=? AND node_id=? AND state='ready'",(canonical(_doc(inputs)),None if seed is None else canonical(seed),run,node))
            if cur.rowcount!=1:raise IntegrityError("invalid attempt transition")
            c.execute("INSERT INTO attempts(id,run_id,node_id,epoch,lease,status,seed,started) VALUES(?,?,?,?,?,?,?,?)",(aid,run,node,r["epoch"],lease,"running",None if seed is None else canonical(seed),now()))
            self._event(c,run,"attempt_started",node,aid,{"state":"running","epoch":r["epoch"],"seed":seed,"inputs":{k:v.semantic_digest for k,v in inputs.items()}})
            return Attempt(aid,run,node,r["epoch"],lease)

    def _active(self,c,a):
        r=c.execute("SELECT a.status AS attempt_status,a.epoch AS attempt_epoch,a.lease,r.status AS run_status,r.epoch AS run_epoch,r.cancel_requested,n.state AS node_state FROM attempts a JOIN runs r ON r.id=a.run_id JOIN logical_nodes n ON n.run_id=a.run_id AND n.node_id=a.node_id WHERE a.id=? AND a.run_id=? AND a.node_id=?",(a.id,a.run_id,a.node)).fetchone()
        if not r or r["attempt_status"]!="running" or r["node_state"]!="running" or r["run_status"]!="running" or r["cancel_requested"] or r["attempt_epoch"]!=a.epoch or r["run_epoch"]!=a.epoch or r["lease"]!=a.lease:
            raise IntegrityError("stale or inactive attempt")

    def complete(self,a,node,inputs,outputs,elapsed,worker_meta=None,*,cache_key=None,repair=False,fault_hook=None):
        spec,p=resolve(node)
        expected=infer_outputs(spec,p,{k:v.schema_ for k,v in inputs.items()},complete=True)
        if set(outputs)!=set(expected):
            raise IntegrityError("worker output port set mismatch")
        with self.store.connection() as c:self._active(c,a)
        checked={}
        for port in spec.outputs:
            ref,raw=outputs[port.name]
            ref=ArtifactRef.model_validate(ref.document() if isinstance(ref,ArtifactRef) else ref)
            port.accept(ref.schema_)
            if expected[port.name] is not None and not schema_equal(expected[port.name],ref.schema_):
                raise IntegrityError("worker output schema mismatch")
            decode(ref,raw)
            checked[port.name]=(ref,raw)
        # All outputs validated before any publish. Blob-only crash orphans are harmless.
        if fault_hook:fault_hook('prepublish',a)
        repairs=[]
        for ref,raw in checked.values():
            info=self.store.publish(ref,raw,repair=repair)
            if info is not None:repairs.append(info)
        if fault_hook:fault_hook('postpublish',a)
        refs={k:v[0] for k,v in checked.items()}
        with self.store.transaction() as c:
            self._active(c,a)
            existing=c.execute("SELECT inputs FROM logical_nodes WHERE run_id=? AND node_id=?",(a.run_id,a.node)).fetchone()[0]
            if existing!=canonical(_doc(inputs)):raise IntegrityError("attempt input identity drift")
            for port,ref in refs.items():self.store.register(c,ref,f"run:{a.run_id}:{a.node}:{a.id}:{port}")
            c.execute("UPDATE logical_nodes SET state='succeeded',outputs=?,diagnostic=NULL WHERE run_id=? AND node_id=?",(canonical(_doc(refs)),a.run_id,a.node))
            c.execute("UPDATE attempts SET status='succeeded',finished=?,elapsed=?,worker_meta=? WHERE id=?",(now(),elapsed,canonical(worker_meta or {}),a.id))
            if cache_key is not None:
                from .cache import publish_entry
                disposition=publish_entry(c,cache_key,refs,a,now())
                self._event(c,a.run_id,"cache_"+disposition,a.node,a.id,{"key":cache_key})
            for info in repairs:self._event(c,a.run_id,"artifact_repaired",a.node,a.id,info)
            self._event(c,a.run_id,"attempt_succeeded",a.node,a.id,{"state":"succeeded","outputs":{k:v.semantic_digest for k,v in refs.items()},"elapsed":elapsed})
            if fault_hook:fault_hook('precommit',a)
        if fault_hook:fault_hook('postcommit',a)
        return refs

    def fail(self,a,state,diagnostic,elapsed,worker_meta=None):
        if state not in {"failed","timed_out","resource_refused","interrupted"}:
            raise ValueError("invalid attempt failure state")
        diagnostic=str(diagnostic)[:4096]
        with self.store.transaction() as c:
            self._active(c,a)
            c.execute("UPDATE attempts SET status=?,finished=?,elapsed=?,diagnostic=?,worker_meta=? WHERE id=?",(state,now(),elapsed,diagnostic,canonical(worker_meta or {}),a.id))
            c.execute("UPDATE logical_nodes SET state=?,diagnostic=?,outputs=? WHERE run_id=? AND node_id=?",(state,diagnostic,b"{}",a.run_id,a.node))
            self._event(c,a.run_id,"attempt_"+state,a.node,a.id,{"state":state,"diagnostic":diagnostic,"elapsed":elapsed})

    def cache_decision(self,run,node,decision,key=None,diagnostic=None):
        with self.store.transaction() as c:
            self._event(c,run,"cache_"+decision,node,payload={"key":key,"diagnostic":diagnostic})

    def cache_hit(self,run,node,inputs,seed,refs,origin):
        from .cache import verify_outputs
        verify_outputs(self.store,node,inputs,refs)
        with self.store.transaction() as c:
            r=c.execute("SELECT status,cancel_requested FROM runs WHERE id=?",(run,)).fetchone()
            if not r or r["status"]!="running" or r["cancel_requested"]:raise IntegrityError("run not accepting cache publication")
            if c.execute("SELECT COUNT(*) FROM attempts WHERE run_id=? AND node_id=?",(run,node.id)).fetchone()[0]:
                raise IntegrityError("cache reuse after attempt not admitted")
            for port,ref in refs.items():self.store.register(c,ref,f"cache:{run}:{node.id}:{port}")
            cur=c.execute("UPDATE logical_nodes SET state='cached',inputs=?,outputs=?,seed=?,cache_origin=?,diagnostic=NULL WHERE run_id=? AND node_id=? AND state='ready'",(canonical(_doc(inputs)),canonical(_doc(refs)),None if seed is None else canonical(seed),canonical(origin),run,node.id))
            if cur.rowcount!=1:raise IntegrityError("invalid cached transition")
            self._event(c,run,"node_cached",node.id,payload={"state":"cached","origin":origin,"outputs":{k:r.semantic_digest for k,r in refs.items()}})

    def can_retry(self,run,node,retries,cap):
        with self.store.connection() as c:
            count=c.execute("SELECT COUNT(*) FROM attempts WHERE run_id=? AND node_id=?",(run,node)).fetchone()[0]
            total=c.execute("SELECT COUNT(*) FROM attempts WHERE run_id=?",(run,)).fetchone()[0]
        return count<=retries and total<cap

    def retry(self,a,diagnostic,elapsed,worker_meta=None):
        diagnostic=str(diagnostic)[:4096]
        with self.store.transaction() as c:
            self._active(c,a)
            c.execute("UPDATE attempts SET status='failed',finished=?,elapsed=?,diagnostic=?,worker_meta=? WHERE id=?",(now(),elapsed,diagnostic,canonical(worker_meta or {}),a.id))
            c.execute("UPDATE logical_nodes SET state='pending',diagnostic=? WHERE run_id=? AND node_id=?",(diagnostic,a.run_id,a.node))
            self._event(c,a.run_id,"attempt_retryable_failed",a.node,a.id,{"state":"pending","diagnostic":diagnostic,"elapsed":elapsed})

    def cancel(self,run,elapsed_by_attempt):
        with self.store.transaction() as c:
            r=c.execute("SELECT status,cancel_requested FROM runs WHERE id=?",(run,)).fetchone()
            if r is None:raise ValueError("unknown run")
            if r["status"] not in ("queued","running"):return False
            if r["cancel_requested"]:return True
            c.execute("UPDATE runs SET cancel_requested=1,epoch=epoch+1 WHERE id=?",(run,))
            self._event(c,run,"run_cancel_requested",payload={"fenced":True})
            for a in c.execute("SELECT id,node_id FROM attempts WHERE run_id=? AND status='running'",(run,)).fetchall():
                c.execute("UPDATE attempts SET status='cancelled',finished=?,elapsed=?,diagnostic=? WHERE id=?",(now(),elapsed_by_attempt.get(a["id"]),"cancelled before commit",a["id"]))
                self._event(c,run,"attempt_cancelled",a["node_id"],a["id"],{"state":"cancelled","diagnostic":"cancelled before commit"})
            for n in c.execute("SELECT node_id,state FROM logical_nodes WHERE run_id=? AND state IN ('pending','ready','running')",(run,)).fetchall():
                c.execute("UPDATE logical_nodes SET state='cancelled',diagnostic='user cancellation' WHERE run_id=? AND node_id=?",(run,n["node_id"]))
                if n["state"]!="running":self._event(c,run,"node_cancelled",n["node_id"],payload={"state":"cancelled","diagnostic":"user cancellation"})
        return True

    def terminal_without_attempt(self,run,node,state,diagnostic):
        if state not in {"blocked","failed","resource_refused","cancelled","interrupted"}:
            raise ValueError("invalid non-attempt terminal state")
        diagnostic=str(diagnostic)[:4096]
        with self.store.transaction() as c:
            cur=c.execute("UPDATE logical_nodes SET state=?,diagnostic=? WHERE run_id=? AND node_id=? AND state IN ('pending','ready')",(state,diagnostic,run,node))
            if cur.rowcount!=1:raise IntegrityError("invalid non-attempt transition")
            self._event(c,run,"node_"+state,node,payload={"state":state,"diagnostic":diagnostic})

    def finish(self,run,targets):
        with self.store.transaction() as c:
            rows={r[0]:r[1] for r in c.execute("SELECT node_id,state FROM logical_nodes WHERE run_id=?",(run,))}
            if not rows or any(s not in TERMINAL for s in rows.values()):
                raise IntegrityError("cannot finish unresolved logical nodes")
            r=c.execute("SELECT cancel_requested FROM runs WHERE id=?",(run,)).fetchone()
            selected=[rows[t["node"]] in SUCCESS for t in targets]
            state="cancelled" if r[0] else ("interrupted" if "interrupted" in rows.values() else ("succeeded" if all(selected) and all(s in SUCCESS for s in rows.values()) else ("partial_failed" if any(selected) else "failed")))
            c.execute("UPDATE runs SET status=? WHERE id=?",(state,run))
            self._event(c,run,"run_finished",payload={"state":state})
        return self.record(run)

    def record(self,run):
        with self.store.connection() as c:
            c.execute("BEGIN")
            row=c.execute("SELECT * FROM runs WHERE id=?",(run,)).fetchone()
            if row is None:raise ValueError("unknown run")
            result={k:row[k] for k in ("id","plan_id","revision","mode","status","epoch","created","updated")}
            result["cancel_requested"]=bool(row["cancel_requested"])
            result["plan"]=loads(row["plan"])
            result["nodes"]={r["node_id"]:self._node_doc(r) for r in c.execute("SELECT * FROM logical_nodes WHERE run_id=? ORDER BY node_id",(run,))}
            result["attempts"]=[]
            for a in c.execute("SELECT * FROM attempts WHERE run_id=? ORDER BY rowid",(run,)):
                d=dict(a);d["seed"]=None if a["seed"] is None else loads(a["seed"])
                d["worker_meta"]={} if a["worker_meta"] is None else loads(a["worker_meta"])
                result["attempts"].append(d)
            result["events"]=[{"seq":e["seq"],"kind":e["kind"],"node":e["node_id"],"attempt":e["attempt_id"],"utc":e["utc"],"payload":loads(e["payload"])} for e in c.execute("SELECT * FROM events WHERE run_id=? ORDER BY seq",(run,))]
            c.commit()
        return RunRecord(result)


    def recover(self):
        """Fence abandoned epochs under exclusive ownership; do not execute."""
        recovered=[]
        with self.store.transaction() as c:
            for r in c.execute("SELECT id,cancel_requested FROM runs WHERE status IN ('queued','running')").fetchall():
                run=r["id"]
                state="cancelled" if r["cancel_requested"] else "interrupted"
                c.execute("UPDATE runs SET status=?,epoch=epoch+1 WHERE id=?",(state,run))
                for a in c.execute("SELECT id,node_id FROM attempts WHERE run_id=? AND status='running'",(run,)).fetchall():
                    c.execute("UPDATE attempts SET status=?,finished=?,diagnostic=? WHERE id=?",(state,now(),"controller lost before commit",a["id"]))
                    self._event(c,run,"attempt_"+state,a["node_id"],a["id"],{"state":state,"diagnostic":"controller lost before commit"})
                for n in c.execute("SELECT node_id,state FROM logical_nodes WHERE run_id=? AND state IN ('pending','ready','running')",(run,)).fetchall():
                    c.execute("UPDATE logical_nodes SET state=?,diagnostic=? WHERE run_id=? AND node_id=?",(state,"controller lost",run,n["node_id"]))
                    if n["state"]!="running":self._event(c,run,"node_"+state,n["node_id"],payload={"state":state})
                self._event(c,run,"run_recovered",payload={"state":state,"fenced":True})
                recovered.append(run)
        return recovered

    def resume(self,run,plan,ctx):
        record=self.record(run).document()
        if record["status"]!="interrupted" or record["cancel_requested"] or record["mode"]!="spawn":
            raise ValueError("only interrupted parallel runs can resume")
        if record["plan"]!=plan.document():
            raise IntegrityError("resume requires the exact frozen plan")
        from .cache import verify_outputs
        for n in plan.order:
            node=record["nodes"][n]
            if node["state"] in SUCCESS:
                inputs=ctx.inputs(self.store,self,run,n)
                if _doc(inputs)!=node["inputs"] or ctx.seed(n)!=node["seed"]:
                    raise IntegrityError("committed input or seed identity mismatch")
                verify_outputs(self.store,ctx.nodes[n],inputs,_refs(node["outputs"]))
        with self.store.transaction() as c:
            cur=c.execute("UPDATE runs SET status='running',epoch=epoch+1 WHERE id=? AND status='interrupted' AND cancel_requested=0",(run,))
            if cur.rowcount!=1:raise IntegrityError("resume race")
            self._event(c,run,"run_resumed",payload={"state":"running"})
            for n in plan.order:
                state=record["nodes"][n]["state"]
                if state=="interrupted":
                    c.execute("UPDATE logical_nodes SET state='pending',diagnostic=NULL WHERE run_id=? AND node_id=?",(run,n))
                    self._event(c,run,"node_resume_pending",n,payload={"state":"pending"})
                elif state in SUCCESS:
                    self._event(c,run,"node_resume_reused",n,payload={"state":state,"outputs":{k:v["semantic_digest"] for k,v in record["nodes"][n]["outputs"].items()}})
        return run
