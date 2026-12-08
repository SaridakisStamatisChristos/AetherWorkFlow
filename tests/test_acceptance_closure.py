"""Targeted negative contracts and cross-interface tests after initial native qualification."""
import copy,hashlib,io,json,random,subprocess,sys,zipfile
import numpy as np
import pytest
from aetherworkflow import Workflow,Node,Edge,OutputRef,Schema,Layout,Workspace
from aetherworkflow.artifacts import decode,encode
from aetherworkflow.canonical import canonical,digest,loads
from aetherworkflow.contracts import ArtifactRef,Viewport
from aetherworkflow.graph import GraphIndex
from aetherworkflow.registry import invoke,Value,resolve
from aetherworkflow.cache import key_for
from aetherworkflow.planner import Plan,verify_plan
from aetherworkflow.store import IntegrityError
from aetherworkflow.evidence import compare_refs
from aetherworkflow.bundles import verify_bundle

def literal(value=2):
    return Workflow(nodes=[Node(id="n",operation_id="scalar.literal",parameters={"value":value})],targets=[OutputRef(node="n",port="value")])

@pytest.mark.parametrize("kind",["schema_version","bool_version","float_version","operation_version","invalid_id","duplicate_id","extra_field"])
def test_closed_contract_versions_and_ids(kind):
    d=literal().document()
    if kind=="schema_version":d["schema_version"]=2
    elif kind=="bool_version":d["schema_version"]=True
    elif kind=="float_version":d["schema_version"]=1.0
    elif kind=="operation_version":d["nodes"][0]["version"]="2"
    elif kind=="invalid_id":d["nodes"][0]["id"]="../n"
    elif kind=="duplicate_id":d["nodes"].append(copy.deepcopy(d["nodes"][0]))
    else:d["nodes"][0]["unknown"]=1
    with pytest.raises(ValueError):Workflow.model_validate(d)

def test_canonical_golden_and_random_roundtrips():
    raw=b'{"a":1,"b":2.0,"c":-0.0}'
    value={"c":-0.0,"b":2.0,"a":1}
    assert canonical(value)==raw
    assert digest(value)==hashlib.sha256(raw).hexdigest()
    rng=random.Random(44)
    for _ in range(100):
        v={"int":rng.randint(-(2**63),2**63-1),"float":rng.uniform(-1e8,1e8),"unicode":"e\u0301","null":None,"flag":False}
        independent=json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
        assert canonical(loads(independent))==independent
        assert digest(v)==hashlib.sha256(independent).hexdigest()
    assert digest(1)!=digest(1.0)!=digest(True)
    assert digest("é")!=digest("e\u0301")

def test_layout_roundtrip_identity(tmp_path):
    ws=Workspace.open(tmp_path);wf=literal();a=ws.save(wf)
    l=Layout(node_positions={"n":[12.,35.]},viewport=Viewport(x=-8.,y=19.,w=900.,h=600.),collapsed_groups=["g1"])
    b=ws.save(wf,l,a.id);c=Workspace.open(tmp_path).revision(b.id)
    assert c.layout.document()==l.document()
    assert a.semantic_digest==b.semantic_digest and a.layout_digest!=b.layout_digest
    assert ws.compile(a.id).id==ws.compile(b.id).id
    assert Layout().document()=={"node_positions":{}}
    with pytest.raises(ValueError):Viewport(x=0.,y=0.,w=0.,h=1.)

def test_truncated_array_and_inconsistent_metadata():
    s=Schema(kind="array",dtype="int64",shape=[2]);ref,raw=encode(np.array([1,2],dtype=np.int64),s)
    for damaged in (raw[:5],raw[:-1],raw+b"x"):
        d=ref.document();d["digest"]=hashlib.sha256(damaged).hexdigest();d["size"]=len(damaged);d.pop("semantic_digest")
        d["semantic_digest"]=digest(d)
        with pytest.raises((ValueError,EOFError)):decode(ArtifactRef.model_validate(d),damaged)
    d=ref.document();d["schema"]["shape"]=[3]
    with pytest.raises(ValueError):ArtifactRef.model_validate(d)
    with pytest.raises((ValueError,OSError)):encode(b"not PNG",Schema(kind="image",dtype="png"))

def test_optional_port_and_inert_operation_string():
    t=Node(id="src",operation_id="text.literal",parameters={"value":"__import__('os').system('never')"})
    out=invoke(t,{})["value"];assert decode(*out)==t.parameters["value"]
    assert not GraphIndex(Workflow(nodes=[Node(id="a",operation_id="diagnostic.identity",parameters={"value":"x"})])).incomplete
    assert GraphIndex(Workflow(nodes=[Node(id="a",operation_id="diagnostic.identity",parameters={"value":None})])).incomplete
    with pytest.raises(ValueError):resolve(Node(id="n",operation_id="python.exec",parameters={"code":"pass"}))
    n=Node(id="n",operation_id="diagnostic.identity",parameters={"value":"x"})
    with pytest.raises(ValueError):invoke(n,{"value":Value(Schema(kind="text",dtype="utf8"),"y")})

def test_forged_plan_refused_before_launch(tmp_path,monkeypatch):
    ws=Workspace.open(tmp_path);rev=ws.save(literal());plan=ws.compile(rev.id)
    import aetherworkflow.scheduler as scheduler
    def never(*args,**kwargs):pytest.fail("invalid plan launched a worker")
    monkeypatch.setattr(scheduler,"_launch",never)
    for key,value in (("environment_fingerprint","0"*64),("operations",{})):
        d=plan.document();d["body"][key]=value;d["id"]=digest(d["body"])
        with pytest.raises(IntegrityError):ws.run(Plan.from_document(d))
    d=plan.document();d["body"]["schema_version"]=2;d["id"]=digest(d["body"])
    with pytest.raises(ValueError,match="plan schema version"):Plan.from_document(d)
    with ws.store.connection() as conn:assert conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0]==0

def test_cache_key_scientific_mutations(tmp_path):
    ws=Workspace.open(tmp_path)
    a=Node(id="a",operation_id="array.literal",parameters={"schema":{"kind":"array","dtype":"float64","shape":[2]},"values":[1.,2.]})
    n=Node(id="n",operation_id="array.scale",parameters={"factor":2})
    wf=Workflow(nodes=[a,n],edges=[Edge(from_node="a",from_port="values",to_node="n",to_port="values")],targets=[OutputRef(node="n",port="values")])
    body=ws.compile(ws.save(wf).id).body
    refs=[ws.store.put(np.array([1.,2.]),Schema(kind="array",dtype="float64",shape=[2])),
          ws.store.put(np.array([1.,2.]),Schema(kind="array",dtype="float64",shape=[2],unit="m",quantity_kind="length")),
          ws.store.put(np.array([1,2],dtype=np.int64),Schema(kind="array",dtype="int64",shape=[2])),
          ws.store.put(np.array([2.,1.]),Schema(kind="array",dtype="float64",shape=[2]))]
    keys={key_for(n,{"values":ref},None,body) for ref in refs}
    assert len(keys)==4
    first=key_for(n,{"values":refs[0]},None,body)
    for field in ("implementation","threads","environment"):
        modified=copy.deepcopy(body)
        if field=="implementation":modified["operations"]["array.scale"]["fingerprint"]="f"*64
        elif field=="threads":modified["settings"]["numerical_threads"]=2
        else:modified["environment_fingerprint"]="f"*64
        assert key_for(n,{"values":refs[0]},None,modified)!=first

@pytest.mark.parametrize("v",[float(2**63),-0.,1.5])
def test_lossy_integer_cast_refused(v):
    node=Node(id="n",operation_id="array.cast",parameters={"dtype":"int64"})
    with pytest.raises(ValueError):invoke(node,{"values":Value(Schema(kind="array",dtype="float64",shape=[1]),np.array([v]))})

def test_comparison_shape_dtype_and_unavailable(tmp_path):
    ws=Workspace.open(tmp_path)
    a=ws.store.put(np.array([1.,2.]),Schema(kind="array",dtype="float64",shape=[2]))
    b=ws.store.put(np.array([1,2],dtype=np.int64),Schema(kind="array",dtype="int64",shape=[2]))
    c=ws.store.put(np.array([[1.,2.]]),Schema(kind="array",dtype="float64",shape=[1,2]))
    for other in (b,c):assert compare_refs(ws.store,a,other)["status"]=="incomparable"

def test_bundle_replay_after_source_deleted_and_malformed_inventory(tmp_path):
    ws=Workspace.open(tmp_path/"original");path=tmp_path/"input.bin";raw=b"original\x00exact";path.write_bytes(raw)
    ref=ws.ingest(path)
    wf=Workflow(nodes=[Node(id="n",operation_id="artifact.source",parameters={"ref":ref.document()})],targets=[OutputRef(node="n",port="artifact")])
    run=ws.run_sequential(ws.compile(ws.save(wf).id,settings={"cache":"off","workers":1}))
    bundle=tmp_path/"bundle.zip";ws.export_bundle(run.id,bundle);path.unlink()
    new=Workspace.open(tmp_path/"new");rep=new.replay(bundle)
    assert rep["comparison"]["status"]=="equal" and rep["fresh_no_cache"]
    actual=new.status(rep["run"]["id"]);assert new.read(actual.output("n","artifact"))==raw
    for kind in ("missing","case"):
        bad=tmp_path/(kind+".zip")
        with zipfile.ZipFile(bundle) as src,zipfile.ZipFile(bad,"w") as dst:
            for name in src.namelist():
                if kind=="missing" and name=="report.html":continue
                dst.writestr(name,src.read(name))
            if kind=="case":dst.writestr("REPORT.HTML",b"fake")
        with pytest.raises(IntegrityError):verify_bundle(bad)
