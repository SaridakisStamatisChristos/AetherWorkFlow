"""Remaining exact mandatory acceptance clauses; no simulated success."""
import copy,functools,json,multiprocessing as mp,queue,subprocess,sys,threading,zipfile
from pathlib import Path
import pytest
from aetherworkflow import Workspace,Workflow,Node,Edge,OutputRef,Schema
from aetherworkflow.store import IntegrityError
from aetherworkflow.canonical import canonical,digest
from aetherworkflow.graph import GraphIndex
from aetherworkflow.planner import Plan,Settings
from aetherworkflow.gallery import build
from aetherworkflow.ledger import RunRecord,SUCCESS
from aetherworkflow.scheduler import run_parallel
from aetherworkflow.evidence import report
from aetherworkflow.bundles import verify_bundle
from test_c3 import gated_worker

def lit(n,v,**p):return Node(id=n,operation_id="scalar.literal",parameters={"value":v,**p})
def target(n,p="value"):return OutputRef(node=n,port=p)
def edge(a,b,p,source="value"):return Edge(from_node=a,from_port=source,to_node=b,to_port=p)
def simple(value=2):return Workflow(nodes=[lit("n",value)],targets=[target("n")])
def cli(*args):
    return subprocess.run([sys.executable,"-m","aetherworkflow.cli",*map(str,args)],capture_output=True,text=True,timeout=60)

@pytest.mark.parametrize("phase",["before_insert","after_insert","before_commit","after_commit"])
def test_revision_process_crash_atomic(tmp_path,phase):
    ws=Workspace.open(tmp_path);old=ws.save(simple())
    p=subprocess.run([sys.executable,str(Path(__file__).with_name("revision_crash_harness.py")),str(tmp_path),old.id,phase],timeout=45)
    assert p.returncode==73
    fresh=Workspace.open(tmp_path)
    with fresh.store.connection() as c:
        assert c.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        assert not c.execute("PRAGMA foreign_key_check").fetchall()
        current=c.execute("SELECT revision FROM heads WHERE graph_id='workflow'").fetchone()[0]
        assert c.execute("SELECT count(*) FROM revisions").fetchone()[0]==(2 if phase=="after_commit" else 1)
    assert fresh.revision(old.id).workflow.nodes[0].parameters["value"]==2
    new=fresh.revision(current)
    if phase=="after_commit":
        assert new.parent==old.id and new.workflow.nodes[0].parameters["value"]==17
        assert new.layout.node_positions=={"n":[12.,34.]}
    else:assert current==old.id
    assert not fresh.store.orphan_inventory()

def test_case_collision_preserves_exact_files_and_projects(tmp_path):
    from aetherworkflow.exports import write_export
    root=tmp_path/"Project";ws=Workspace.open(root);rev=ws.save(simple())
    with pytest.raises(IntegrityError,match="case-colliding"):Workspace.open(tmp_path/"project")
    p=tmp_path/"Result.bin";write_export(p,b"original")
    with pytest.raises((IntegrityError,FileExistsError)):write_export(tmp_path/"result.bin",b"replacement")
    assert p.read_bytes()==b"original"
    assert [x.name for x in tmp_path.iterdir() if x.name.casefold()=="result.bin"]==["Result.bin"]
    with pytest.raises(IntegrityError,match="case-colliding"):ws.ingest(tmp_path/"result.bin")
    assert Workspace.open(root).revision(rev.id).workflow==simple()

def test_cli_permission_boundary_and_unsupported_schema(tmp_path,monkeypatch,capsys):
    from aetherworkflow.cli import main
    path=tmp_path/"invalid.json";d=simple().document();d["schema_version"]=2;path.write_bytes(canonical(d))
    invalid=cli("validate",path)
    assert invalid.returncode==2 and "schema_version" in invalid.stderr and "Traceback" not in invalid.stderr
    # Deterministic OS permission-error injection at actual mkdir boundary,
    # independent of runner privileges/ACL defaults; not an ACL configuration claim.
    old=Path.mkdir
    denied=tmp_path/"denied"
    def mkdir(self,*a,**kw):
        if self==denied:raise PermissionError(13,"permission denied",str(self))
        return old(self,*a,**kw)
    monkeypatch.setattr(Path,"mkdir",mkdir)
    assert main(["--root",str(denied),"diagnostic","hello","--persist"])==5
    output=capsys.readouterr();assert "permission denied" in output.err.lower() and not output.out
    assert not denied.exists()

def connection_graph(kind):
    if kind=="temperature":
        a=lit("a",0.,dtype="float64",unit="degC",quantity_kind="absolute_temperature")
        b=lit("b",10.,dtype="float64",unit="delta_degC",quantity_kind="delta_temperature")
    elif kind=="narrowing":
        a=lit("a",9007199254740993);b=lit("b",1.,dtype="float64")
    else:a=lit("a",2);b=lit("b",3)
    return Workflow(graph_id="connections",nodes=[a,b,Node(id="add",operation_id="scalar.add")],edges=[edge("a","add","left"),edge("b","add","right")],targets=[target("add")])

@pytest.mark.parametrize("kind",["valid","temperature","narrowing"])
def test_cross_interface_connection_diagnostics(tmp_path,kind):
    from aetherworkflow.webapp import Workstation
    w=connection_graph(kind);p=tmp_path/"flow.json";p.write_bytes(canonical(w.document()))
    server=Workstation(tmp_path/"project")
    try:
        sdk=server.workspace.validate(w);result=cli("validate",p)
        browser=server.post_api("/api/validate",{"workflow_json":canonical(w.document()).decode()})
        assert sdk==json.loads(result.stdout)["diagnostics"]==browser["diagnostics"]
        assert result.returncode==(0 if kind=="valid" else 2)
        assert not sdk if kind=="valid" else any(d["code"]=="scientific_contract" and d["path"]=="nodes.add.inputs" for d in sdk)
        d=w.document();d["edges"]=d["edges"][:1];draft=Workflow.model_validate(d)
        candidates=GraphIndex(draft).candidates("b","value")
        assert ({"node":"add","port":"right"} in candidates)==(kind=="valid")
    finally:server.server_close()

def interrupted(root):
    ws=Workspace.open(root);wf,layout=build("EX03",ws.store)
    rev=ws.save(wf,layout)
    p=subprocess.run([sys.executable,str(Path(__file__).with_name("crash_harness.py")),str(root),rev.id,"postcommit"],timeout=60)
    assert p.returncode==73
    ws=Workspace.open(root)
    with ws.store.connection() as c:run=c.execute("SELECT id FROM runs").fetchone()[0]
    assert ws.status(run).status=="interrupted"
    return ws,run

@pytest.mark.parametrize("attack",["committed_blob","environment","different_plan"])
def test_resume_refuses_tampered_premise(tmp_path,attack,monkeypatch):
    ws,run=interrupted(tmp_path);before=ws.status(run).document()
    if attack=="committed_blob":
        n=next(n for n,v in before["nodes"].items() if v["state"]=="succeeded")
        ref=ws.status(run).output(n,"value");(ws.store.blobs/ref.digest).write_bytes(b"bad")
        execute=lambda:ws.resume(run)
    elif attack=="environment":
        import aetherworkflow.planner as planner
        old=planner.environment
        def environment():
            value=copy.deepcopy(old());value["qualification_changed_environment"]=True;return value
        monkeypatch.setattr(planner,"environment",environment)
        execute=lambda:ws.resume(run)
    else:
        original=Plan.from_document(before["plan"])
        settings=original.body["settings"];settings["workers"]=2
        different=ws.compile(original.revision,original.targets,settings=settings,root_seed=original.body["root_seed"])
        execute=lambda:run_parallel(ws.store,different,_resume_run=run)
    with pytest.raises(IntegrityError):execute()
    after=ws.status(run).document()
    assert before==after and after["status"]=="interrupted"

def project_events(doc):
    """Independent reducer: enforce legal transitions and prerequisite publication."""
    state={};attempts={};run=None;outputs={}
    allowed={"pending":{"ready","blocked","cancelled","interrupted","resource_refused"},
             "ready":{"running","cached","failed","cancelled","interrupted","resource_refused"},
             "running":{"succeeded","failed","pending","timed_out","cancelled","interrupted","resource_refused"},
             "interrupted":{"pending"}}
    bindings=doc["plan"]["body"]["selection"]["bindings"]
    for seq,e in enumerate(doc["events"],1):
        assert e["seq"]==seq
        k,n,a,p=e["kind"],e["node"],e["attempt"],e["payload"]
        if k=="run_created":state={n:"pending" for n in p["nodes"]};run="queued";continue
        if n is None:
            if "state" in p:run=p["state"]
            continue
        if k=="attempt_started":
            assert a not in attempts;attempts[a]="running"
        elif k.startswith("attempt_"):
            assert attempts[a]=="running"
            attempts[a]="failed" if k=="attempt_retryable_failed" else p["state"]
        if "state" not in p:continue
        new=p["state"]
        if k=="node_resume_reused":assert new==state[n];continue
        assert new in allowed.get(state[n],set()),(k,n,state[n],new)
        if new in SUCCESS or new=="running":
            assert all(state[b["from_node"]] in SUCCESS for b in bindings if b["to_node"]==n)
        if new in SUCCESS:outputs[n]=p["outputs"]
        state[n]=new
    assert run==doc["status"]
    assert state=={n:v["state"] for n,v in doc["nodes"].items()}
    assert attempts=={a["id"]:a["status"] for a in doc["attempts"]}
    assert outputs=={n:{p:r["semantic_digest"] for p,r in v["outputs"].items()} for n,v in doc["nodes"].items() if v["state"] in SUCCESS}

def test_recovery_event_projection(tmp_path):
    ws,run=interrupted(tmp_path)
    project_events(ws.status(run).document())
    done=ws.resume(run);assert ws.read(done.output("D","value"))==13
    project_events(done.document())
    assert Workspace.open(tmp_path).status(run).document()==done.document()

def test_failed_comparison_preserves_unavailable_outputs(tmp_path):
    ws=Workspace.open(tmp_path);wf,layout=build("EX16",ws.store);rev=ws.save(wf,layout)
    failed=ws.run_sequential(ws.compile(rev.id,settings={"cache":"off","workers":1}))
    assert failed.status=="partial_failed"
    good=ws.run_sequential(ws.compile(rev.id,[target("D")],settings={"cache":"off","workers":1}))
    c=ws.compare(failed.id,good.id)
    by_port={o["actual_port"]["node"]:o for o in c["outputs"]}
    assert c["status"]=="incomparable" and c["actual_status"]=="partial_failed"
    assert by_port["D"]["status"]=="equal" and by_port["blocked"]["status"]=="unavailable"
    assert "actual" not in by_port["blocked"] and "reference" not in by_port["blocked"]
    project_events(failed.document())

def test_cancelled_bundle_and_independent_report_regeneration(tmp_path):
    ws=Workspace.open(tmp_path/"original")
    w=Workflow(nodes=[lit("a",2),Node(id="b",operation_id="scalar.add")],edges=[edge("a","b","left"),edge("a","b","right")],targets=[target("b")])
    plan=ws.compile(ws.save(w).id,settings=Settings(workers=1,cache="off",timeout=30.,cancellation_grace=.1))
    m=mp.get_context("spawn");entered=m.Event();release=m.Event();started=queue.Queue();out=queue.Queue()
    def control():
        try:out.put(run_parallel(ws.store,plan,_worker_target=functools.partial(gated_worker,"b",entered,release),_on_run=started.put))
        except BaseException as e:out.put(e)
    t=threading.Thread(target=control,daemon=True);t.start()
    try:
        run=started.get(timeout=30);assert entered.wait(30)
        assert Workspace(ws.store.root,initialize=False).cancel(run)["request"]=="accepted"
        release.set();record=out.get(timeout=45)
        if isinstance(record,BaseException):raise record
    finally:release.set();t.join(timeout=45)
    assert not t.is_alive() and record.status=="cancelled"
    assert ws.read(record.output("a","value"))==2
    assert record.nodes["b"]["outputs"]=={}
    project_events(record.document())
    path=tmp_path/"cancelled.zip";ws.export_bundle(run,path)
    assert verify_bundle(path)["status"]=="cancelled"
    fresh=Workspace.open(tmp_path/"fresh");imported=fresh.import_bundle(path)
    assert not imported["execution_performed"] and imported["run"]==record.document()
    with fresh.store.connection() as c:assert c.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==0
    # Rebuild from imported typed artifact bytes and run state, not imported HTML.
    restored=RunRecord(imported["run"])
    regenerated=report(fresh.store,restored)
    with zipfile.ZipFile(path) as z:assert regenerated.encode()==z.read("report.html")
    assert "cancelled" in regenerated and "a:value" in regenerated and "b:value" not in regenerated
    assert fresh.read(restored.output("a","value"))==2
    result=fresh.replay(path)
    assert result["run"]["status"]=="succeeded" and result["comparison"]["status"]=="incomparable"
