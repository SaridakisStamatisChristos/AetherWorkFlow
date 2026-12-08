import pytest
from aetherworkflow import Workspace,Workflow,Node,Edge,OutputRef,Schema,Layout
from aetherworkflow.planner import compile_workflow,Settings,Plan,critical_path,verify_plan
from aetherworkflow.store import IntegrityError

def workflow(value=2):
    return Workflow(nodes=[Node(id="a",operation_id="scalar.literal",parameters={"value":value})],targets=[OutputRef(node="a",port="value")])

def test_frozen_plan_identity(tmp_path):
    ws=Workspace.open(tmp_path)
    w=workflow()
    a=ws.save(w)
    p=ws.compile(a.id)
    b=ws.save(w,Layout(node_positions={"a":[3.,4.]}),a.id)
    q=ws.compile(b.id)
    assert p.id==q.id and p.revision!=q.revision
    c=ws.save(workflow(3),expected_revision=b.id)
    assert ws.compile(c.id).id!=p.id
    assert ws.compile(a.id,root_seed=42).id!=p.id
    assert ws.compile(a.id,settings=Settings(cache="off")).id!=p.id
    assert verify_plan(ws.store,p).id==p.id
    doc=p.document();doc["body"]["root_seed"]=7
    with pytest.raises(IntegrityError):Plan.from_document(doc)
    assert p.body["root_seed"] is None

def test_artifact_source(tmp_path):
    ws=Workspace.open(tmp_path)
    ref=ws.store.put(9007199254740993,Schema(kind="scalar",dtype="int64"))
    w=Workflow(nodes=[Node(id="source",operation_id="artifact.source",parameters={"ref":ref.document()})],targets=[OutputRef(node="source",port="artifact")])
    r=ws.save(w)
    p=ws.compile(r.id)
    assert p.body["external_inputs"]["source"]["artifact"]==ref.document()
    (ws.store.blobs/ref.digest).write_bytes(b"0")
    with pytest.raises(IntegrityError):ws.compile(r.id)

def test_diamond_estimate():
    pred={"s":set(),"a":{"s"},"b":{"s"},"m":{"a","b"}}
    p=critical_path(["s","a","b","m"],pred,{"s":2,"a":3,"b":5,"m":1},2)
    assert p["critical_path_seconds"]==8 and p["work_seconds"]==11 and p["lower_bound_seconds"]==8
    with pytest.raises(ValueError):critical_path(["s"],{"s":set()},{"s":float("inf")},1)

def test_attempt_limit(tmp_path):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[Node(id="a",operation_id="array.linspace",parameters={"start":0.0,"stop":1.0,"count":3}),Node(id="b",operation_id="array.scale",parameters={"factor":2})],edges=[Edge(from_node="a",from_port="values",to_node="b",to_port="values")],targets=[OutputRef(node="b",port="values")])
    with pytest.raises(ValueError):ws.compile(ws.save(w).id,settings=Settings(attempt_cap=1))
