import numpy as np
from aetherworkflow import Workspace,Workflow,Node,Edge,OutputRef,Layout,Schema
from aetherworkflow.planner import Settings
from aetherworkflow.cache import key_for

def lit(n,v):return Node(id=n,operation_id="scalar.literal",parameters={"value":v})
def add(n):return Node(id=n,operation_id="scalar.add")
def e(a,b,p,source="value"):return Edge(from_node=a,from_port=source,to_node=b,to_port=p)
def t(n,p="value"):return OutputRef(node=n,port=p)
def diamond(k=3):
    return Workflow(nodes=[lit("s",2),lit("k",k),add("a"),add("double"),add("b"),add("m")],edges=[e("s","a","left"),e("k","a","right"),e("s","double","left"),e("s","double","right"),e("double","b","left"),e("double","b","right"),e("a","m","left"),e("b","m","right")],targets=[t("m")])

def test_incremental_and_layout(tmp_path):
    ws=Workspace.open(tmp_path)
    w=diamond()
    rev=ws.save(w)
    cold=ws.run(ws.compile(rev.id))
    assert cold.status=="succeeded" and len(cold.attempts)==6
    warm=ws.run(ws.compile(rev.id))
    assert len(warm.attempts)==0 and all(n["state"]=="cached" for n in warm.nodes.values())
    assert warm.nodes["m"]["cache_origin"]["run_id"]==cold.id
    layout=ws.save(w,Layout(node_positions={"s":[3.,4.]}),rev.id)
    moved=ws.run(ws.compile(layout.id))
    assert not moved.attempts
    changed=ws.save(diamond(4),expected_revision=layout.id)
    r=ws.run(ws.compile(changed.id))
    assert r.status=="succeeded" and ws.read(r.output("m","value"))==14
    assert {n for n,v in r.nodes.items() if v["state"]=="cached"}=={"s","double","b"}
    assert {a["node_id"] for a in r.attempts}=={"k","a","m"}
    fresh=ws.run(ws.compile(changed.id,settings=Settings(cache="off")))
    assert len(fresh.attempts)==6 and fresh.output("m","value")==r.output("m","value")

def test_same_output_reuses_downstream(tmp_path):
    ws=Workspace.open(tmp_path)
    def w(stop):
        return Workflow(nodes=[Node(id="s",operation_id="array.linspace",parameters={"start":0.0,"stop":stop,"count":1}),Node(id="m",operation_id="array.scale",parameters={"factor":2})],edges=[e("s","m","values","values")],targets=[t("m","values")])
    a=ws.save(w(1.0));r=ws.run(ws.compile(a.id))
    b=ws.save(w(2.0),expected_revision=a.id);q=ws.run(ws.compile(b.id))
    assert q.nodes["s"]["state"]=="succeeded" and q.nodes["m"]["state"]=="cached"
    assert q.output("m","values")==r.output("m","values")
    assert q.nodes["m"]["inputs"]["values"]==q.nodes["s"]["outputs"]["values"]

def test_cache_corruption_policy(tmp_path):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[lit("a",2)],targets=[t("a")])
    rev=ws.save(w);r=ws.run(ws.compile(rev.id))
    ref=r.output("a","value")
    (ws.store.blobs/ref.digest).write_bytes(b"9")
    q=ws.run(ws.compile(rev.id))
    assert q.status=="failed" and not q.attempts
    assert any(e["kind"]=="cache_quarantined" for e in q.document()["events"])
    repair=ws.run(ws.compile(rev.id,settings=Settings(cache="repair")))
    assert repair.status=="succeeded" and len(repair.attempts)==1
    assert ws.read(repair.output("a","value"))==2
    assert list((ws.store.root/"quarantine").iterdir())
    assert ws.read(ref)==2

def test_seed_and_metadata_keys(tmp_path):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[lit("a",2),Node(id="r",operation_id="random.normal",parameters={"count":8})],targets=[t("a"),t("r","values")])
    rev=ws.save(w);p=ws.compile(rev.id,root_seed=42)
    r=ws.run(p);q=ws.run(ws.compile(rev.id,root_seed=43))
    assert q.nodes["a"]["state"]=="cached" and q.nodes["r"]["state"]=="succeeded"
    assert r.output("r","values")!=q.output("r","values")
    body=p.body;node=w.nodes[0];k=key_for(node,{},None,body)
    body["environment_fingerprint"]="0"*64
    assert key_for(node,{},None,body)!=k
    x=ws.store.put(np.array([1.,2.]),Schema(kind="array",dtype="float64",shape=[2],unit="m",quantity_kind="length"))
    y=ws.store.put(np.array([1.,2.]),Schema(kind="array",dtype="float64",shape=[2],unit="cm",quantity_kind="length"))
    assert x.digest==y.digest and x.semantic_digest!=y.semantic_digest

def test_failed_not_cached(tmp_path):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[lit("a",2**63-1),lit("b",1),add("c")],edges=[e("a","c","left"),e("b","c","right")],targets=[t("c")])
    r=ws.run(ws.compile(ws.save(w).id))
    assert r.status=="failed"
    with ws.store.connection() as c:
        assert not c.execute("SELECT 1 FROM cache_entries WHERE origin_node='c'").fetchone()
