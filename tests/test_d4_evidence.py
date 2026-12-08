import numpy as np
from aetherworkflow.service import Workspace
from aetherworkflow.contracts import Schema,Workflow,Node,Edge,OutputRef
from aetherworkflow.evidence import compare_refs,summary

def test_typed_compare(tmp_path):
    ws=Workspace.open(tmp_path)
    s=Schema(kind="scalar",dtype="int64")
    a=ws.store.put(9007199254740993,s);b=ws.store.put(9007199254740992,s)
    assert compare_refs(ws.store,a,b,atol=100)["status"]=="different"
    f=Schema(kind="array",dtype="float64",shape=[2])
    x=ws.store.put(np.array([1.,2.]),f);y=ws.store.put(np.array([1.,2.01]),f)
    assert compare_refs(ws.store,x,y,atol=.02)["status"]=="equal"
    assert compare_refs(ws.store,x,y)["status"]=="different"
    z=ws.store.put(np.array([1.,2.]),Schema(kind="array",dtype="float64",shape=[2],unit="m",quantity_kind="length"))
    assert compare_refs(ws.store,x,z)["status"]=="incomparable"
def test_lineage_and_report(tmp_path):
    ws=Workspace.open(tmp_path)
    nodes=[Node(id="x",operation_id="scalar.literal",parameters={"value":2}),Node(id="a",operation_id="scalar.add"),Node(id="b",operation_id="scalar.add"),Node(id="m",operation_id="scalar.add")]
    edges=[Edge(from_node=u,from_port="value",to_node=v,to_port=p) for u,v,p in [("x","a","left"),("x","a","right"),("x","b","left"),("x","b","right"),("a","m","left"),("b","m","right")]]
    rev=ws.save(Workflow(nodes=nodes,edges=edges,targets=[OutputRef(node="m",port="value")]))
    cold=ws.run(ws.compile(rev.id,settings={"workers":1}))
    warm=ws.run(ws.compile(rev.id,settings={"workers":1}))
    assert ws.compare(warm.id,cold.id)["status"]=="equal"
    l=ws.lineage(warm.id,"m","value")
    assert len(l["nodes"])==4 and len(l["edges"])==6
    assert all(n["cache_origin"] for n in l["nodes"])
    assert summary(warm)["attempts"]==0 and summary(warm)["cache_hits"]==4
    h=ws.report(warm.id)
    assert "Content-Security-Policy" in h and "<script" not in h and "Semantic SHA-256" in h
