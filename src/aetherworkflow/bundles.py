"""Neutral evidence archives. Verification and import never execute a workflow."""
import hashlib,io,json,os,re,stat,tempfile,zipfile
from pathlib import Path
from .canonical import canonical,loads,sha,check,_pairs,_bad_constant
from .contracts import Workflow,Layout,ArtifactRef
from .planner import Plan
from .ledger import RunRecord
from .store import IntegrityError,_safe,_syncdir,_case_unique
from .artifacts import decode,MAX_ARTIFACT
from .evidence import graph_svg,report,compare_runs

MAX_TOTAL=1024**3
MAX_META=32*1024**2
MAX_ENTRIES=20000
MAX_RATIO=100
REQUIRED={"workflow.json","layout.json","plan.json","run.json","artifacts.json","cache_origins.json","report.html","graph.svg"}
SCHEMA_SQL="CREATE TABLE IF NOT EXISTS imported_bundles(id TEXT PRIMARY KEY,manifest BLOB NOT NULL,workflow BLOB NOT NULL,layout BLOB NOT NULL,run BLOB NOT NULL,origins BLOB NOT NULL);"
def _json(v):
    check(v,budget=[4_000_000])
    b=json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    if len(b)>MAX_META:raise ValueError("evidence metadata size limit")
    return b
def _load(b):
    if len(b)>MAX_META:raise IntegrityError("evidence metadata size limit")
    try:v=json.loads(b.decode("utf-8"),object_pairs_hook=_pairs,parse_constant=_bad_constant)
    except (ValueError,RecursionError) as exc:raise IntegrityError("invalid evidence JSON") from exc
    return check(v,budget=[4_000_000])
def _allowed(name):
    return name in REQUIRED|{"manifest.json","comparison.json"} or re.fullmatch(r"blobs/[0-9a-f]{64}",name) is not None

def _preflight(z):
    infos=z.infolist()
    if not 1<=len(infos)<=MAX_ENTRIES:raise IntegrityError("archive entry count")
    seen=set();total=0
    for e in infos:
        n=e.filename
        if not _allowed(n) or n.casefold() in seen or e.is_dir() or e.orig_filename!=n:raise IntegrityError("unsafe or duplicate archive name")
        seen.add(n.casefold())
        if stat.S_IFMT(e.external_attr>>16) not in (0,stat.S_IFREG) or e.flag_bits&1:raise IntegrityError("nonregular or encrypted archive member")
        if e.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):raise IntegrityError("unsupported compression")
        if e.file_size<0 or e.file_size>MAX_ARTIFACT or e.file_size>MAX_RATIO*max(1,e.compress_size):raise IntegrityError("archive member size/expansion limit")
        total+=e.file_size
        if total>MAX_TOTAL:raise IntegrityError("archive aggregate size limit")
    if not REQUIRED|{"manifest.json"}<=seen:raise IntegrityError("required evidence entry missing")
    return {e.filename:e for e in infos}

def _read(z,name,limit):
    with z.open(name) as f:b=f.read(limit+1)
    if len(b)>limit:raise IntegrityError("archive read limit")
    return b
def _refs(run):
    refs={}
    def add(doc):
        r=ArtifactRef.model_validate(doc)
        if r.semantic_digest in refs and refs[r.semantic_digest]!=r:raise IntegrityError("conflicting artifact metadata")
        refs[r.semantic_digest]=r
    for values in run["plan"]["body"]["external_inputs"].values():
        for r in values.values():add(r)
    for n in run["nodes"].values():
        for values in (n["inputs"],n["outputs"]):
            for r in values.values():add(r)
    return refs

def _verify(z):
    infos=_preflight(z);raw_manifest=_read(z,"manifest.json",MAX_META);manifest=_load(raw_manifest)
    if set(manifest)!={"format","version","entries"} or manifest["format"]!="aetherworkflow-evidence" or type(manifest["version"]) is not int or manifest["version"]!=1 or not isinstance(manifest["entries"],dict):raise IntegrityError("unsupported evidence manifest")
    entries=manifest["entries"]
    if set(entries)!=set(infos)-{"manifest.json"}:raise IntegrityError("manifest entry inventory differs")
    for name,e in entries.items():
        if set(e)!={"size","sha256"} or type(e["size"]) is not int or e["size"]!=infos[name].file_size or not re.fullmatch(r"[a-f0-9]{64}",str(e["sha256"])):raise IntegrityError("manifest size/hash contract")
        h=hashlib.sha256();size=0
        with z.open(name) as f:
            while chunk:=f.read(1024*1024):
                size+=len(chunk)
                if size>e["size"]:raise IntegrityError("archive member expansion exceeds declaration")
                h.update(chunk)
        if size!=e["size"] or h.hexdigest()!=e["sha256"]:raise IntegrityError("archive member integrity failure: "+name)
    doc={name:_load(_read(z,name,MAX_META)) for name in ("workflow.json","layout.json","plan.json","run.json","artifacts.json","cache_origins.json")}
    wf=Workflow.model_validate(doc["workflow.json"]);Layout.model_validate(doc["layout.json"])
    plan=Plan.from_document(doc["plan.json"]);run=doc["run.json"]
    if wf.semantic_digest!=plan.body["graph_digest"] or run["plan"]!=plan.document() or run["plan_id"]!=plan.id or run["revision"]!=plan.revision:raise IntegrityError("workflow/plan/run identity mismatch")
    if set(run["nodes"])!=set(plan.order):raise IntegrityError("run node closure mismatch")
    if [e["seq"] for e in run["events"]]!=list(range(1,len(run["events"])+1)):raise IntegrityError("invalid event sequence")
    from .bundle_validation import verify_run
    verify_run(wf,plan,run,doc["cache_origins.json"])
    refs=_refs(run)
    inventory={r.semantic_digest:r for r in (ArtifactRef.model_validate(x) for x in doc["artifacts.json"])}
    if len(inventory)!=len(doc["artifacts.json"]) or inventory!=refs:raise IntegrityError("artifact reference inventory mismatch")
    expected={"blobs/"+r.digest for r in refs.values()}
    if expected!={x for x in entries if x.startswith("blobs/")}:raise IntegrityError("blob inventory mismatch")
    for r in refs.values():
        e=entries["blobs/"+r.digest]
        if e["sha256"]!=r.digest or e["size"]!=r.size:raise IntegrityError("artifact raw identity mismatch")
        # Hash agreement is insufficient for scientific metadata and codec validity.
        decode(r,_read(z,"blobs/"+r.digest,r.size))
    return {"id":sha(raw_manifest),"manifest":manifest,"documents":doc,"refs":refs}
def verify_bundle(path):
    try:
        with zipfile.ZipFile(path,"r") as z:result=_verify(z)
    except (zipfile.BadZipFile,RuntimeError,KeyError,TypeError) as exc:raise IntegrityError("invalid evidence archive") from exc
    return {"id":result["id"],"integrity":"verified","run_id":result["documents"]["run.json"]["id"],
            "status":result["documents"]["run.json"]["status"],"artifacts":len(result["refs"]),"entries":len(result["manifest"]["entries"]),"execution_performed":False,"authenticity":"unsigned evidence; integrity is not authenticity"}

def export_bundle(store,record,path,comparison=None):
    run=record.document();rev=store.revision(run["revision"]);refs=_refs(run)
    origins={}
    from .ledger import RunLedger
    for node in run["nodes"].values():
        origin=node["cache_origin"]
        if origin is not None and origin["attempt_id"] not in origins:
            prior=RunLedger(store).record(origin["run_id"]).document()
            attempts=[a for a in prior["attempts"] if a["id"]==origin["attempt_id"]]
            if len(attempts)!=1 or attempts[0]["status"]!="succeeded":raise IntegrityError("missing cache origin evidence")
            origins[origin["attempt_id"]]={"origin":origin,"attempt":attempts[0],"node":prior["nodes"][origin["node_id"]],"plan_id":prior["plan_id"],"environment":prior["plan"]["body"]["environment_fingerprint"]}
    metadata={"workflow.json":_json(rev["workflow"].document()),"layout.json":_json(rev["layout"].document()),
              "plan.json":_json(run["plan"]),"run.json":_json(run),"artifacts.json":_json([refs[k].document() for k in sorted(refs)]),
              "cache_origins.json":_json(origins),"report.html":report(store,record).encode(),"graph.svg":graph_svg(record).encode()}
    if comparison is not None:metadata["comparison.json"]=_json(comparison)
    path=_case_unique(_safe(Path(os.path.abspath(os.fspath(path)))))
    if path.exists():raise FileExistsError("export destination exists; choose a new path")
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".bundle-",dir=path.parent);os.close(fd)
    try:
        entries={};total=0
        with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
            def write(name,data):
                nonlocal total
                total+=len(data)
                if len(data)>MAX_ARTIFACT or total>MAX_TOTAL or len(entries)>=MAX_ENTRIES-1:raise ValueError("bundle size limit")
                z.writestr(name,data);entries[name]={"size":len(data),"sha256":sha(data)}
            for name,b in metadata.items():write(name,b)
            for ref in sorted(refs.values(),key=lambda x:x.digest):
                name="blobs/"+ref.digest
                if name in entries:continue
                raw=store.read_blob(ref.digest,ref.size);decode(ref,raw);write(name,raw)
            manifest=_json({"format":"aetherworkflow-evidence","version":1,"entries":entries})
            z.writestr("manifest.json",manifest)
        # Windows FlushFileBuffers requires a writable handle. Preserve the
        # durability barrier before verification and atomic no-clobber publication.
        with open(tmp,"r+b") as f:
            f.flush();os.fsync(f.fileno())
        verify_bundle(tmp);os.link(tmp,path);_syncdir(path.parent)
        return {"path":str(path),"id":sha(manifest),"size":path.stat().st_size,"entries":len(entries)}
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def rehydrate(store,path):
    with zipfile.ZipFile(path,"r") as z:
        result=_verify(z);refs=result["refs"];docs=result["documents"]
        with store.owner():
            # _verify decoded all artifacts before any publication.
            for ref in refs.values():
                raw=_read(z,"blobs/"+ref.digest,ref.size)
                store.publish(ref,raw)
            with store.transaction() as c:
                for ref in refs.values():store.register(c,ref,"import:"+result["id"])
                c.execute("INSERT OR IGNORE INTO imported_bundles VALUES(?,?,?,?,?,?)",(result["id"],_json(result["manifest"]),_json(docs["workflow.json"]),_json(docs["layout.json"]),_json(docs["run.json"]),_json(docs["cache_origins.json"])))
    return {"id":result["id"],"workflow":docs["workflow.json"],"layout":docs["layout.json"],"run":docs["run.json"],"execution_performed":False}

def prepare_replay(workspace,path):
    imported=rehydrate(workspace.store,path);prior=RunRecord(imported["run"])
    old=Plan.from_document(imported["run"]["plan"])
    wf=Workflow.model_validate(imported["workflow"]);layout=Layout.model_validate(imported["layout"])
    from .planner import compile_workflow
    settings=old.body["settings"];settings["cache"]="off"
    candidate=compile_workflow(wf,old.targets,store=workspace.store,settings=settings,root_seed=old.body["root_seed"])
    if candidate.body["environment_fingerprint"]!=old.body["environment_fingerprint"] or candidate.body["operations"]!=old.body["operations"]:
        raise IntegrityError("replay environment or registered capability differs")
    with workspace.store.connection() as c:
        row=c.execute("SELECT revision FROM heads WHERE graph_id=?",(wf.graph_id,)).fetchone()
    rev=workspace.save(wf,layout,expected_revision=row[0] if row else None)
    plan=workspace.compile(rev.id,old.targets,settings=settings,root_seed=old.body["root_seed"])
    return imported["id"],prior,plan

def replay(workspace,path,*,atol=0.0,rtol=0.0):
    from .evidence import _tolerances
    _tolerances(atol,rtol)
    imported,prior,plan=prepare_replay(workspace,path)
    actual=workspace.run(plan)
    return {"import_id":imported,"reference_run":prior.id,"run":actual.document(),"comparison":compare_runs(workspace.store,actual,prior,atol=atol,rtol=rtol),"fresh_no_cache":True}
