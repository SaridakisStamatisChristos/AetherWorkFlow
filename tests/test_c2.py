import functools
import multiprocessing as mp
import os
import pytest
from aetherworkflow import Workspace,Workflow,Node,Edge,OutputRef
from aetherworkflow.planner import Settings
from aetherworkflow.scheduler import run_parallel
from aetherworkflow.worker import worker_entry

def barrier_worker(barrier,*args):
    barrier.wait(timeout=30)
    worker_entry(*args)
def crash_worker(*args):
    os._exit(17)
def lit(n,v):return Node(id=n,operation_id="scalar.literal",parameters={"value":v})
def t(n,p="value"):return OutputRef(node=n,port=p)

def test_real_overlap(tmp_path):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[lit("a",2),lit("b",3)],targets=[t("a"),t("b")])
    p=ws.compile(ws.save(w).id,settings=Settings(workers=2,cache="off"))
    barrier=mp.get_context("spawn").Barrier(2)
    result=run_parallel(ws.store,p,_worker_target=functools.partial(barrier_worker,barrier))
    assert result.status=="succeeded"
    assert len({a["worker_meta"]["pid"] for a in result.attempts})==2
    events=result.document()["events"]
    starts=[e["seq"] for e in events if e["kind"]=="attempt_started"]
    ends=[e["seq"] for e in events if e["kind"]=="attempt_succeeded"]
    assert max(starts)<min(ends)

def test_parallel_reference_and_seed(tmp_path):
    ws=Workspace.open(tmp_path)
    nodes=[lit("a",2),lit("b",3),Node(id="c",operation_id="scalar.add"),Node(id="r",operation_id="random.normal",parameters={"count":32})]
    w=Workflow(nodes=nodes,edges=[Edge(from_node="a",from_port="value",to_node="c",to_port="left"),Edge(from_node="b",from_port="value",to_node="c",to_port="right")],targets=[t("c"),t("r","values")])
    rev=ws.save(w)
    reference=ws.run_sequential(ws.compile(rev.id,root_seed=42,settings=Settings(workers=1,cache="off")))
    for workers in (1,2,4):
        result=ws.run(ws.compile(rev.id,root_seed=42,settings=Settings(workers=workers,cache="off")))
        assert result.status=="succeeded"
        assert result.output("c","value")==reference.output("c","value")
        assert result.output("r","values")==reference.output("r","values")
        assert result.nodes["r"]["seed"]==reference.nodes["r"]["seed"]
        events=result.document()["events"]
        state={}
        running=0
        for e in events:
            if e["kind"]=="attempt_started":
                running+=1
                if e["node"]=="c":assert state.get("a")==state.get("b")=="succeeded"
            if e["kind"]=="attempt_succeeded":
                running-=1;state[e["node"]]="succeeded"
            assert 0<=running<=workers
        assert running==0

def test_child_death(tmp_path):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[lit("a",2)],targets=[t("a")])
    p=ws.compile(ws.save(w).id,settings=Settings(workers=1,cache="off"))
    r=run_parallel(ws.store,p,_worker_target=crash_worker)
    assert r.status=="failed" and r.nodes["a"]["state"]=="failed"
    assert r.attempts[0]["worker_meta"]["exit_code"]==17
    assert not list(ws.store.staging.iterdir())
