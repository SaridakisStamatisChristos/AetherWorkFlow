import functools
import multiprocessing as mp
import os
import queue
import threading
import time
import pytest
from aetherworkflow import Workspace,Workflow,Node,Edge,OutputRef
from aetherworkflow.planner import Settings
from aetherworkflow.scheduler import run_parallel
from aetherworkflow.worker import worker_entry
from aetherworkflow.ledger import RunLedger
from aetherworkflow.execution import Context,execute_node
from aetherworkflow.store import IntegrityError

def gated_worker(node,entered,release,*args):
    if args[2]["id"]==node:
        entered.set()
        if not release.wait(30):os._exit(22)
    worker_entry(*args)
def slow_worker(*args):
    time.sleep(30)
def retry_worker(counter,*args):
    with counter.get_lock():
        counter.value+=1
        attempt=counter.value
    if attempt==1:os._exit(23)
    worker_entry(*args)
def lit(n,v):return Node(id=n,operation_id="scalar.literal",parameters={"value":v})
def t(n,p="value"):return OutputRef(node=n,port=p)
def e(a,b,p):return Edge(from_node=a,from_port="value",to_node=b,to_port=p)

@pytest.mark.parametrize("gated",["a","b"])
def test_cancel_linearization(tmp_path,gated):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[lit("a",2),Node(id="b",operation_id="scalar.add")],edges=[e("a","b","left"),e("a","b","right")],targets=[t("b")])
    plan=ws.compile(ws.save(w).id,settings=Settings(workers=1,cache="off",timeout=30.0,cancellation_grace=0.1))
    m=mp.get_context("spawn")
    entered=m.Event();release=m.Event()
    started=queue.Queue();out=queue.Queue()
    def control():
        try:out.put(run_parallel(ws.store,plan,_worker_target=functools.partial(gated_worker,gated,entered,release),_on_run=started.put))
        except BaseException as exc:out.put(exc)
    thread=threading.Thread(target=control,daemon=True);thread.start()
    try:
        run=started.get(timeout=30)
        assert entered.wait(30)
        assert Workspace(tmp_path,initialize=False).cancel(run)["request"]=="accepted"
        release.set()
        result=out.get(timeout=45)
        if isinstance(result,BaseException):raise result
        assert result.status=="cancelled"
        assert result.nodes["b"]["state"]=="cancelled"
        assert result.nodes["a"]["state"]==("succeeded" if gated=="b" else "cancelled")
        if gated=="a":assert all(a["node_id"]!="b" for a in result.attempts)
        else:assert ws.read(result.output("a","value"))==2
        assert all(a["status"]!="running" for a in result.attempts)
        assert not list(ws.store.staging.iterdir())
    finally:
        release.set();thread.join(timeout=45)
    assert not thread.is_alive()

def test_timeout(tmp_path):
    ws=Workspace.open(tmp_path)
    p=ws.compile(ws.save(Workflow(nodes=[lit("a",2)],targets=[t("a")])).id,settings=Settings(workers=1,cache="off",timeout=1.0))
    r=run_parallel(ws.store,p,_worker_target=slow_worker)
    assert r.nodes["a"]["state"]=="timed_out"
    assert r.attempts[0]["status"]=="timed_out"
    assert not list(ws.store.staging.iterdir())

def test_retry_seed_and_cap(tmp_path):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[Node(id="r",operation_id="random.normal",parameters={"count":8})],targets=[t("r","values")])
    rev=ws.save(w)
    p=ws.compile(rev.id,root_seed=42,settings=Settings(workers=1,cache="off",retries=1))
    counter=mp.get_context("spawn").Value("i",0)
    r=run_parallel(ws.store,p,_worker_target=functools.partial(retry_worker,counter))
    assert r.status=="succeeded"
    assert [a["status"] for a in r.attempts]==["failed","succeeded"]
    assert r.attempts[0]["id"]!=r.attempts[1]["id"]
    assert r.attempts[0]["seed"]==r.attempts[1]["seed"]
    ref=ws.run_sequential(ws.compile(rev.id,root_seed=42,settings=Settings(workers=1,cache="off")))
    assert r.output("r","values")==ref.output("r","values")
    q=ws.compile(rev.id,root_seed=42,settings=Settings(workers=1,cache="off",retries=1,attempt_cap=1))
    r2=run_parallel(ws.store,q,_worker_target=functools.partial(retry_worker,mp.get_context("spawn").Value("i",0)))
    assert r2.status=="failed" and len(r2.attempts)==1

def test_stale_completion(tmp_path):
    ws=Workspace.open(tmp_path)
    plan=ws.compile(ws.save(Workflow(nodes=[lit("a",2)],targets=[t("a")])).id,settings=Settings(cache="off"))
    with ws.store.owner():
        ledger=RunLedger(ws.store);ctx=Context(plan)
        run=ledger.create(plan,"fixture")
        ledger.ready(run,"a",set())
        a=ledger.begin_attempt(run,"a",{},None,1000)
        out=execute_node(ws.store,ctx.nodes["a"],{},None)
        ledger.complete(a,ctx.nodes["a"],{},out,0.0)
        with pytest.raises(IntegrityError):ledger.complete(a,ctx.nodes["a"],{},out,0.0)
        r=ledger.finish(run,plan.targets)
        assert sum(e["kind"]=="attempt_succeeded" for e in r.document()["events"])==1
        run=ledger.create(plan,"fixture")
        ledger.ready(run,"a",set());a=ledger.begin_attempt(run,"a",{},None,1000)
        ledger.cancel(run,{})
        with pytest.raises(IntegrityError):ledger.complete(a,ctx.nodes["a"],{},out,0.0)
        assert ledger.finish(run,plan.targets).status=="cancelled"

def test_no_scientific_retry_and_fail_fast(tmp_path):
    ws=Workspace.open(tmp_path)
    w=Workflow(nodes=[lit("a",2**63-1),lit("b",1),Node(id="c",operation_id="scalar.add"),lit("z",7)],edges=[e("a","c","left"),e("b","c","right")],targets=[t("c"),t("z")])
    r=ws.run(ws.compile(ws.save(w).id,settings=Settings(workers=1,cache="off",retries=2,fail_fast=True)))
    assert r.nodes["c"]["state"]=="failed"
    assert sum(a["node_id"]=="c" for a in r.attempts)==1
    assert r.nodes["z"]["state"]=="cancelled"
    assert ws.read(r.output("a","value"))==2**63-1
