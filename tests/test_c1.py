import pytest
from dataclasses import replace
from aetherworkflow import Workspace,Workflow,Node,Edge,OutputRef,Schema
from aetherworkflow.planner import Settings
from aetherworkflow.registry import REGISTRY,PortRule,Value
import aetherworkflow.registry as registry

def lit(n,v):return Node(id=n,operation_id="scalar.literal",parameters={"value":v})
def add(n):return Node(id=n,operation_id="scalar.add")
def e(a,b,p):return Edge(from_node=a,from_port="value",to_node=b,to_port=p)
def t(n):return OutputRef(node=n,port="value")

def diamond():
    nodes=[lit("s",2),lit("three",3),add("a"),add("double"),add("b"),add("m")]
    edges=[e("s","a","left"),e("three","a","right"),e("s","double","left"),e("s","double","right"),e("double","b","left"),e("double","b","right"),e("a","m","left"),e("b","m","right")]
    return Workflow(nodes=nodes,edges=edges,targets=[t("m")])

def test_diamond_and_ledger(tmp_path):
    ws=Workspace.open(tmp_path)
    plan=ws.compile(ws.save(diamond()).id,settings=Settings(workers=1,cache="off"))
    result=ws.run_sequential(plan)
    assert result.status=="succeeded"
    assert ws.read(result.output("m","value"))==13
    assert len(result.attempts)==6
    assert sum(a["node_id"]=="s" for a in result.attempts)==1
    assert result.nodes["double"]["inputs"]["left"]==result.nodes["double"]["inputs"]["right"]
    record=Workspace.open(tmp_path).status(result.id).document()
    assert record==result.document()
    assert [e["seq"] for e in record["events"]]==list(range(1,len(record["events"])+1))

def test_failure_propagation(tmp_path):
    ws=Workspace.open(tmp_path)
    wf=Workflow(nodes=[lit("max",2**63-1),lit("one",1),add("bad"),add("blocked"),lit("good",7)],edges=[e("max","bad","left"),e("one","bad","right"),e("bad","blocked","left"),e("one","blocked","right")],targets=[t("blocked"),t("good")])
    result=ws.run_sequential(ws.compile(ws.save(wf).id,settings=Settings(workers=1,cache="off")))
    assert result.status=="partial_failed"
    assert result.nodes["bad"]["state"]=="failed"
    assert result.nodes["blocked"]["state"]=="blocked"
    assert ws.read(result.output("good","value"))==7
    assert all(a["node_id"]!="blocked" for a in result.attempts)
    with pytest.raises(ValueError):result.output("bad","value")

def test_multioutput_atomic_failure(tmp_path,monkeypatch):
    s=Schema(kind="scalar",dtype="int64")
    def infer(p,i):return {"a":s,"b":s}
    def compute(p,i,seed):return {"a":Value(s,1),"b":Value(s,False)}
    base=REGISTRY["scalar.literal"]
    spec=replace(base,id="test.invalid",outputs=(PortRule("a",("scalar",),("int64",)),PortRule("b",("scalar",),("int64",))),infer=infer,compute=compute)
    monkeypatch.setattr(registry,"REGISTRY",{**REGISTRY,spec.id:spec})
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[Node(id="n",operation_id=spec.id,parameters={"value":2})],targets=[OutputRef(node="n",port="a")])
    result=ws.run_sequential(ws.compile(ws.save(w).id,settings=Settings(workers=1,cache="off")))
    assert result.status=="failed" and result.nodes["n"]["outputs"]=={}
    assert not list(ws.store.blobs.iterdir())
