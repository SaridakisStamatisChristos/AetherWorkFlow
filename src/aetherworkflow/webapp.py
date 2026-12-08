"""Loopback-only local workstation. No arbitrary file or operation endpoints."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from importlib.resources import files
import secrets,socket,threading,uuid,copy,re,tempfile
from pathlib import Path
from .service import Workspace
from .contracts import Workflow,Layout
from .canonical import canonical,loads
from .bundles import _json,_load
from .registry import REGISTRY
from .store import Conflict,IntegrityError,BusyError

MAX_REQUEST=4*1024*1024
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
STATIC={"/":("index.html","text/html; charset=utf-8"),"/app.js":("app.js","application/javascript; charset=utf-8"),"/style.css":("style.css","text/css; charset=utf-8")}

def project(wf,layout=None,revision=None):
    labels=wf.metadata.get("node_labels",{})
    labels=labels if isinstance(labels,dict) else {}
    return {"node_labels":{n.id:labels[n.id][:256] for n in wf.nodes if isinstance(labels.get(n.id),str)},"graph_id":wf.graph_id,"nodes":[{"id":n.id,"operation_id":n.operation_id,"version":n.version,"parameters_json":canonical(n.parameters).decode()} for n in wf.nodes],
            "edges":[e.document() for e in wf.edges],"targets":[t.document() for t in wf.targets],
            "metadata_json":canonical(wf.metadata).decode(),"layout":(layout or Layout()).document(),"revision":revision}

def _workflow(data):
    return Workflow.model_validate(loads(data["workflow_json"]))
def _revision(r):return project(r.workflow,r.layout,r.id)

class Workstation(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False
    def __init__(self,root,port=0):
        self.workspace=Workspace.open(root)
        self.token=secrets.token_urlsafe(32)
        self.job_lock=threading.RLock();self.job=None;self.job_thread=None
        from .drafts import DraftStore
        self.drafts=DraftStore(self.workspace.store.root)
        self.uploads=Path(tempfile.mkdtemp(prefix='aether-review-'))
        super().__init__(("127.0.0.1",port),Handler)
        self.origin="http://127.0.0.1:"+str(self.server_port)
        self.expected_host="127.0.0.1:"+str(self.server_port)
    def get_api(self,path,q):
        ws=self.workspace
        if path=="/api/artifact":
            from .inspectors import preview
            return preview(ws.store,q["id"][0],int(q.get("offset",["0"])[0]),int(q.get("limit",["50"])[0]))
        if path=="/api/lineage":
            v=ws.lineage(q["run"][0],q["node"][0],q["port"][0])
            return {"nodes":[{"id":n["id"],"state":n["state"],"operation":n["operation"],"cache_origin":n["cache_origin"]} for n in v["nodes"]],"edges":v["edges"],"exact_json":_json(v).decode()}
        if path=="/api/compare":
            v=ws.compare(q["actual"][0],q["reference"][0],atol=float(q.get("atol",["0"])[0]),rtol=float(q.get("rtol",["0"])[0]))
            return {"status":v["status"],"environment_equal":v["environment_equal"],"exact_json":_json(v).decode(),"rows":[{"port":o["actual_port"]["node"]+":"+o["actual_port"]["port"],"status":o["status"],"mismatches":str(o.get("mismatch_count","—")),"max_error":str(o.get("max_abs_error","—"))} for o in v["outputs"]]}
        if path=="/api/gallery":
            from .gallery import listing
            return listing()
        if path=="/api/drafts":return self.drafts.list()
        if path=="/api/draft":return self.drafts.read(q["id"][0])
        if path=="/api/session":return {"token":self.token}
        if path=="/api/operations":return ws.operations()
        if path=="/api/revision":return _revision(ws.revision(q["id"][0]))
        if path=="/api/job":
            with self.job_lock:return copy.deepcopy(self.job)
        if path=="/api/runs":
            with ws.store.connection() as c:return [dict(r) for r in c.execute("SELECT id,revision,plan_id,status,created,updated FROM runs ORDER BY rowid DESC LIMIT 200")]
        if path=="/api/run":
            return self.run_snapshot(q["id"][0],int(q.get("after",["0"])[0]))
        if path=="/api/revisions":
            with ws.store.connection() as c:
                return [dict(r) for r in c.execute("SELECT id,graph_id,parent,semantic_digest,layout_digest FROM revisions ORDER BY rowid DESC LIMIT 200")]
        raise LookupError("unknown endpoint")
    def post_api(self,path,data):
        ws=self.workspace
        if path=="/api/gallery/open":
            from .gallery import build
            wf,layout=build(data["id"],ws.store)
            return project(wf,layout)
        if path=="/api/draft":return self.drafts.save(data["id"],data["project"])
        if path=="/api/restore":return _revision(ws.restore(data["revision"],data["expected_revision"]))
        if path=="/api/bundle/import":
            p=self.upload_path(data["id"]);imported=ws.import_bundle(p)
            return {"project":project(Workflow.model_validate(imported["workflow"]),Layout.model_validate(imported["layout"])),"id":imported["id"],"execution_performed":False}
        if path=="/api/bundle/replay":
            if data.get("fresh_no_cache") is not True:raise ValueError("explicit fresh replay approval required")
            from .bundles import prepare_replay
            from .evidence import _tolerances
            atol=data.get("atol",0.0);rtol=data.get("rtol",0.0);_tolerances(atol,rtol)
            with self.job_lock:
                if self.job_thread and self.job_thread.is_alive():raise BusyError("one active local run at a time")
                imported,prior,plan=prepare_replay(ws,self.upload_path(data["id"]))
                return self.start_run(plan,replay=(imported,prior,atol,rtol))
        if path=="/api/plan":return self.plan_preview(self.compile_request(data))
        if path=="/api/run":
            plan=self.compile_request(data)
            if data.get("plan_id")!=plan.id:raise IntegrityError("preview identity changed; compile again")
            return self.start_run(plan)
        if path=="/api/resume":
            from .planner import Plan
            run=data["run_id"];record=ws.status(run)
            if record.status!="interrupted":raise ValueError("run not interrupted")
            return self.start_run(Plan.from_document(record.document()["plan"]),run)
        if path=="/api/cancel":return ws.cancel(data["run_id"])
        if path=="/api/open":return project(_workflow(data),Layout.model_validate(data.get("layout",{})))
        if path=="/api/node-label":
            w=_workflow(data);node=data["node_id"];label=data["label"]
            if node not in {n.id for n in w.nodes} or type(label) is not str or len(label)>256:raise ValueError("invalid display label")
            d=w.document();metadata=d["metadata"];labels=metadata.get("node_labels",{})
            if not isinstance(labels,dict):raise ValueError("node_labels annotation must be an object before editing")
            if label:labels[node]=label
            else:labels.pop(node,None)
            metadata["node_labels"]=labels
            result=project(Workflow.model_validate(d))
            return {"metadata_json":result["metadata_json"],"node_labels":result["node_labels"]}
        if path=="/api/validate":
            w=_workflow(data);v=ws.graph_preview(w)
            # Exact scientific JSON is displayed as text, not round-tripped through JS Number.
            return {"diagnostics":v["diagnostics"],"order":v["order"],"outputs_json":canonical(v["outputs"]).decode()}
        if path=="/api/save":
            r=ws.save(_workflow(data),Layout.model_validate(data.get("layout",{})),expected_revision=data.get("expected_revision"))
            return _revision(r)
        if path=="/api/fields":
            spec=REGISTRY.get(data["operation_id"])
            if spec is None:raise ValueError("unknown registered operation")
            params=loads(data["parameters_json"])
            if type(params) is not dict:raise ValueError("parameters must be an object")
            schema=spec.params.model_json_schema()
            fields=[]
            for name,prop in schema.get("properties",{}).items():
                raw=canonical(params[name]).decode() if name in params else (canonical(prop["default"]).decode() if "default" in prop else "")
                fields.append({"name":name,"description":prop.get("description",prop.get("title","")),"required":name in schema.get("required",[]),"schema_json":canonical(prop).decode(),"value_json":raw})
            return {"fields":fields,"unknown":[k for k in params if k not in schema.get("properties",{})]}
        raise LookupError("unknown endpoint")

    def upload_path(self,id):
        if not isinstance(id,str) or not re.fullmatch(r"[a-f0-9]{32}",id):raise ValueError("invalid review ID")
        p=self.uploads/(id+".zip")
        if not p.is_file():raise ValueError("review not found")
        return p
    def compile_request(self,data):
        seed=data.get("seed")
        if seed is not None:
            if type(seed) is not str or not re.fullmatch(r"[0-9]{1,39}",seed):raise ValueError("unsigned decimal root seed required")
            seed=int(seed)
        return self.workspace.compile(data["revision"],data.get("targets"),settings=data.get("settings"),root_seed=seed)
    @staticmethod
    def plan_preview(plan):
        b=plan.body
        return {"plan_id":plan.id,"revision":plan.revision,"selection":b["selection"],"estimates":b["estimates"],
                "settings":b["settings"],"root_seed":None if b["root_seed"] is None else str(b["root_seed"]),"environment":b["environment_fingerprint"],
                "operation_fingerprints":b["operations"],"output_schemas_json":canonical(b["output_schemas"]).decode()}
    def start_run(self,plan,resume=None,replay=None):
        from .scheduler import run_parallel
        with self.job_lock:
            if self.job_thread and self.job_thread.is_alive():raise BusyError("one active local run at a time")
            self.job={"id":uuid.uuid4().hex,"run_id":resume,"state":"starting","error":None,"revision":plan.revision,"plan_id":plan.id}
            def started(run):
                with self.job_lock:self.job.update(run_id=run,state="running")
            def execute():
                try:
                    record=run_parallel(self.workspace.store,plan,_on_run=started,_resume_run=resume)
                    result={}
                    if replay is not None:
                        from .evidence import compare_runs
                        imported,prior,atol,rtol=replay
                        result={"replay":{"import_id":imported,"reference_run":prior.id,"fresh_no_cache":True,"comparison":compare_runs(self.workspace.store,record,prior,atol=atol,rtol=rtol)}}
                    with self.job_lock:self.job.update(run_id=record.id,state="finished",status=record.status,**result)
                except Exception as exc:
                    with self.job_lock:self.job.update(state="error",error=(type(exc).__name__+": "+str(exc))[:4096])
            self.job_thread=threading.Thread(target=execute,name="aether-local-controller",daemon=False)
            self.job_thread.start()
            return copy.deepcopy(self.job)
    def run_snapshot(self,run,after):
        from .ledger import TERMINAL
        from .evidence import summary
        if after<0:raise ValueError("invalid event cursor")
        record=self.workspace.status(run);r=record.document()
        events=r["events"];new=[e for e in events if e["seq"]>after][:250]
        nodes=[]
        for n,state in r["nodes"].items():
            nodes.append({"id":n,"state":state["state"],"diagnostic":state["diagnostic"],"cache_origin":state["cache_origin"],
                          "seed_json":canonical(state["seed"]).decode(),
                          "outputs":[{"port":p,"digest":v["semantic_digest"],"kind":v["schema"]["kind"],"dtype":v["schema"]["dtype"],"unit":v["schema"]["unit"]} for p,v in state["outputs"].items()]})
        return {"id":record.id,"status":record.status,"revision":r["revision"],"plan_id":r["plan_id"],"summary":summary(record),
                "nodes":nodes,"terminal":sum(n["state"] in TERMINAL for n in nodes),"total":len(nodes),
                "attempts":[{"id":a["id"],"node":a["node_id"],"status":a["status"],"epoch":a["epoch"],"elapsed":a["elapsed"],"diagnostic":a["diagnostic"],"seed_json":canonical(a["seed"]).decode()} for a in r["attempts"]],
                "events":[{"seq":e["seq"],"kind":e["kind"],"node":e["node"],"attempt":e["attempt"],"utc":e["utc"],"payload_json":canonical(e["payload"]).decode()} for e in new],
                "last_seq":events[-1]["seq"] if events else 0,"cursor":new[-1]["seq"] if new else after}
    def server_close(self):
        with self.job_lock:job=copy.deepcopy(self.job);thread=self.job_thread
        if thread and thread.is_alive():
            if job and job["run_id"]:
                try:self.workspace.cancel(job["run_id"])
                except (ValueError,OSError):pass
            thread.join(timeout=130)
        super().server_close()
        import shutil
        shutil.rmtree(self.uploads,ignore_errors=True)

class Handler(BaseHTTPRequestHandler):
    server_version="AetherWorkflow"
    sys_version=""
    def setup(self):
        super().setup();self.connection.settimeout(15)
    def log_message(self,*args):pass
    def _send(self,status,body,mime="application/json; charset=utf-8",extra=None):
        self.send_response(status)
        self.send_header("Content-Type",mime);self.send_header("Content-Length",str(len(body)))
        self.send_header("Content-Security-Policy",CSP);self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store");self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        for k,v in (extra or {}).items():self.send_header(k,v)
        self.end_headers();self.wfile.write(body)
    def _data(self,value,status=200):self._send(status,_json(value))
    def _error(self,status,message):self._data({"error":str(message)[:4096]},status)
    def _authorized(self,write=False):
        if self.headers.get_all("Host")!=[self.server.expected_host]:self._error(403,"invalid Host");return False
        origins=self.headers.get_all("Origin") or []
        if origins not in ([],[self.server.origin]):self._error(403,"invalid Origin");return False
        if write and (origins!=[self.server.origin] or self.headers.get_all("X-Aether-Token")!=[self.server.token]):
            self._error(403,"write token and same-origin required");return False
        return True
    def _body(self):
        lengths=self.headers.get_all("Content-Length") or []
        if len(lengths)!=1 or not lengths[0].isdigit() or self.headers.get("Transfer-Encoding") is not None:raise ValueError("exact content length required")
        n=int(lengths[0])
        if n>MAX_REQUEST:raise OverflowError("request size limit")
        if self.headers.get_content_type()!="application/json":raise ValueError("JSON request required")
        raw=self.rfile.read(n)
        if len(raw)!=n:raise ValueError("truncated request")
        data=_load(raw)
        if type(data) is not dict:raise ValueError("request object required")
        return data
    def _dispatch_error(self,exc):
        if isinstance(exc,LookupError):self._error(404,"unknown endpoint")
        elif isinstance(exc,(Conflict,BusyError)):self._error(409,exc)
        elif isinstance(exc,OverflowError):self._error(413,exc)
        elif isinstance(exc,(ValueError,TypeError,KeyError,IntegrityError)):self._error(400,exc)
        else:self._error(500,"local workstation operation failed: "+type(exc).__name__)
    def do_GET(self):
        if not self._authorized():return
        try:
            u=urlsplit(self.path)
            if u.scheme or u.netloc:raise ValueError("relative request target required")
            if u.path in STATIC:
                name,mime=STATIC[u.path]
                self._send(200,files("aetherworkflow").joinpath("static",name).read_bytes(),mime)
            elif u.path=="/api/image":
                ref=self.server.workspace.store.ref(parse_qs(u.query)["id"][0])
                if ref.schema_.kind!="image":raise ValueError("not an image artifact")
                self._send(200,self.server.workspace.read(ref),"image/png")
            elif u.path=="/api/download":
                q=parse_qs(u.query,max_num_fields=4);run=q["run"][0];fmt=q["format"][0]
                ws=self.server.workspace
                if fmt=="html":body=ws.report(run).encode();mime="text/html; charset=utf-8"
                elif fmt=="json":body=_json(ws.status(run).document());mime="application/json"
                elif fmt=="zip":
                    with tempfile.TemporaryDirectory() as d:
                        p=Path(d)/"evidence.zip";ws.export_bundle(run,p)
                        if p.stat().st_size>128*1024*1024:raise OverflowError("browser download bound; use CLI")
                        body=p.read_bytes()
                    mime="application/zip"
                else:raise ValueError("unsupported download format")
                self._send(200,body,mime,{"Content-Disposition":'attachment; filename="aether-evidence.'+fmt+'"'})
            else:self._data(self.server.get_api(u.path,parse_qs(u.query,max_num_fields=16)))
        except Exception as exc:self._dispatch_error(exc)
    def do_POST(self):
        if not self._authorized(write=True):return
        try:
            u=urlsplit(self.path)
            if u.scheme or u.netloc or u.query:raise ValueError("relative endpoint required")
            if u.path in ("/api/bundle/upload","/api/source/upload"):
                lengths=self.headers.get_all("Content-Length") or []
                if len(lengths)!=1 or not lengths[0].isdigit() or self.headers.get("Transfer-Encoding") is not None:raise ValueError("exact content length required")
                n=int(lengths[0]);bound=128*1024*1024 if u.path=="/api/bundle/upload" else 32*1024*1024
                if n>bound:raise OverflowError("upload exceeds browser bound")
                if self.headers.get_content_type()!="application/octet-stream":raise ValueError("binary upload required")
                raw=self.rfile.read(n)
                if len(raw)!=n:raise ValueError("truncated upload")
                if u.path=="/api/source/upload":
                    from .contracts import Schema
                    ref=self.server.workspace.store.put(raw,Schema(kind="raw",dtype="bytes"),origin="browser-upload")
                    self._data({"reference_json":canonical(ref.document()).decode()})
                else:
                    from .bundles import verify_bundle
                    if len(list(self.server.uploads.iterdir()))>=8:raise OverflowError("review queue full; restart service")
                    id=uuid.uuid4().hex;p=self.server.uploads/(id+".zip")
                    try:
                        p.write_bytes(raw);v=verify_bundle(p)
                    except Exception:
                        p.unlink(missing_ok=True);raise
                    self._data({"review_id":id,"verification":v})
            else:self._data(self.server.post_api(u.path,self._body()))
        except Exception as exc:self._dispatch_error(exc)
    def do_OPTIONS(self):self._error(403,"cross-origin access disabled")
    def do_HEAD(self):self._error(405,"method disabled")

def serve(root,port=8765):
    with Workstation(root,port) as server:
        print(server.origin,flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
