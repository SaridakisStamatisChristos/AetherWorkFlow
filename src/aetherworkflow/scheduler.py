"""Bounded spawn scheduler with controller-only state and artifact publication."""
from dataclasses import dataclass
import heapq
import multiprocessing as mp
from multiprocessing.connection import wait
import os
from pathlib import Path
import shutil
import threading
import time
from .canonical import loads,MAX_JSON
from .contracts import ArtifactRef
from .execution import Context
from .ledger import RunLedger,SUCCESS,TERMINAL,bounded_error
from .planner import verify_plan
from .store import _safe,IntegrityError
from .worker import worker_entry,THREAD_VARIABLES
from .requests import marker
from .errors import ResourceRefused
from .cache import key_for,lookup

_ENV_LOCK=threading.Lock()

@dataclass
class Active:
    process: object
    recv: object
    attempt: object
    stage: Path
    refs: dict
    start: float
    message: dict|None=None
    pipe_done: bool=False
    cache_key: str|None=None
    repair: bool=False

def _launch(store,ctx,n,refs,seed,a,target):
    stage=_safe(store.staging/a.id)
    stage.mkdir(exist_ok=False)
    m=mp.get_context("spawn")
    recv,send=m.Pipe(duplex=False)
    p=m.Process(target=target,args=(str(store.root),str(stage),ctx.nodes[n].document(),{k:v.document() for k,v in refs.items()},seed,a.lease,a.id,ctx.settings.numerical_threads,send),daemon=False)
    start=time.perf_counter()
    try:
        # Child inherits thread settings before importing numerical libraries.
        with _ENV_LOCK:
            old={k:os.environ.get(k) for k in THREAD_VARIABLES}
            try:
                for k in THREAD_VARIABLES:os.environ[k]=str(ctx.settings.numerical_threads)
                p.start()
            finally:
                for k,v in old.items():
                    if v is None:os.environ.pop(k,None)
                    else:os.environ[k]=v
    except BaseException:
        recv.close();send.close();shutil.rmtree(stage,ignore_errors=True)
        raise
    send.close()
    return Active(p,recv,a,stage,refs,start)

def _dispose(active,grace=0.2):
    p=active.process
    try:
        if p.is_alive():
            p.terminate();p.join(grace)
        if p.is_alive():
            p.kill();p.join()
        else:p.join()
    finally:
        active.recv.close()
        p.close()
        shutil.rmtree(active.stage,ignore_errors=True)

def _message(active):
    if active.pipe_done:return
    # Windows PeekNamedPipe can report ERROR_BROKEN_PIPE from poll()
    # before the child exit code is observable. Treat it as an ended
    # channel, not a controller exception. The process is still joined
    # and its real exit code drives the retry/terminal attempt decision.
    try:
        if not active.recv.poll():
            return
        active.message=loads(active.recv.recv_bytes(maxlength=MAX_JSON))
    except (OSError,EOFError,ValueError):
        active.message=None
    active.pipe_done=True

def _stage_outputs(active,message):
    if message.get("lease")!=active.attempt.lease or message.get("attempt_id")!=active.attempt.id:
        raise IntegrityError("worker fencing token mismatch")
    out={}
    for port,doc in message["outputs"].items():
        if not isinstance(port,str) or not port.isascii() or not port.replace("_","a").replace("-","a").isalnum() or len(port)>64:
            raise IntegrityError("invalid staged port name")
        ref=ArtifactRef.model_validate(doc)
        p=_safe(active.stage/(port+".bin"))
        if not p.is_file() or p.stat().st_size!=ref.size:
            raise IntegrityError("staged artifact size mismatch")
        with p.open("rb") as f:raw=f.read(ref.size+1)
        if len(raw)!=ref.size:raise IntegrityError("staged artifact changed")
        out[port]=(ref,raw)
    return out

def run_parallel(store,plan,*,_worker_target=worker_entry,_on_run=None,_resume_run=None,_fault_hook=None):
    with store.owner():
        plan=verify_plan(store,plan)
        ctx=Context(plan);ledger=RunLedger(store)
        ledger.recover()
        run=ledger.create(plan,"spawn") if _resume_run is None else ledger.resume(_resume_run,plan,ctx)
        if _on_run is not None:_on_run(run)
        states=ledger.states(run)
        successors={n:set() for n in plan.order}
        remaining={n:sum(states[p] not in TERMINAL for p in ctx.predecessors[n]) for n in plan.order}
        for n in plan.order:
            for p in ctx.predecessors[n]:successors[p].add(n)
        ready=[]
        heapq.heapify(ready)
        active={}
        fail_fast=ctx.settings.fail_fast and any(s in TERMINAL-SUCCESS for s in states.values())
        def terminal(n,state):
            nonlocal fail_fast
            states[n]=state
            if state not in SUCCESS and ctx.settings.fail_fast:fail_fast=True
            queue=[n]
            while queue:
                current=queue.pop()
                for s in successors[current]:
                    if states[s] in TERMINAL:continue
                    remaining[s]-=1
                    if remaining[s]==0 and states[s]=="pending":
                        bad=sorted(p for p in ctx.predecessors[s] if states[p] not in SUCCESS)
                        if bad:
                            ledger.terminal_without_attempt(run,s,"blocked","required predecessor failed: "+",".join(bad))
                            states[s]="blocked";queue.append(s)
                        else:heapq.heappush(ready,s)
        for n in plan.order:
            if states[n]=="pending" and remaining[n]==0:
                bad=sorted(p for p in ctx.predecessors[n] if states[p] not in SUCCESS)
                if bad:
                    ledger.terminal_without_attempt(run,n,"blocked","required predecessor failed: "+",".join(bad))
                    terminal(n,"blocked")
                else:heapq.heappush(ready,n)
        def retry_or_fail(n,a,diagnostic,elapsed,meta,eligible):
            if eligible and ledger.can_retry(run,n,ctx.settings.retries,ctx.settings.attempt_cap):
                ledger.retry(a,diagnostic,elapsed,meta)
                states[n]="pending";heapq.heappush(ready,n)
                return True
            ledger.fail(a,"failed",diagnostic,elapsed,meta)
            return False

        def check_cancel():
            request=marker(store,run)
            if not request.exists():return False
            if not ledger.cancel(run,{a.attempt.id:time.perf_counter()-a.start for a in active.values()}):
                return False
            request.unlink(missing_ok=True)
            deadline=time.perf_counter()+ctx.settings.cancellation_grace
            while active and any(a.process.is_alive() for a in active.values()) and time.perf_counter()<deadline:
                for a in active.values():_message(a)
                time.sleep(0.01)
            for a in active.values():_dispose(a)
            active.clear()
            return True

        try:
            while ready or active:
                if check_cancel():return ledger.finish(run,plan.targets)
                while ready and len(active)<ctx.settings.workers and not fail_fast:
                    if check_cancel():return ledger.finish(run,plan.targets)
                    n=heapq.heappop(ready)
                    if states[n]!="pending":continue
                    ledger.ready(run,n,ctx.predecessors[n]);states[n]="ready"
                    try:
                        refs=ctx.inputs(store,ledger,run,n)
                        seed=ctx.seed(n)
                        key=key_for(ctx.nodes[n],refs,seed,plan.body) if ctx.settings.cache!="off" else None
                        repair=False
                        if key is not None:
                            with store.connection() as c:
                                already=c.execute("SELECT COUNT(*) FROM attempts WHERE run_id=? AND node_id=?",(run,n)).fetchone()[0]
                            if not already:
                                decision,hit,reason=lookup(store,ledger,run,n,ctx.nodes[n],refs,seed,key)
                                if decision=="hit":
                                    cached,origin=hit
                                    ledger.cache_hit(run,ctx.nodes[n],refs,seed,cached,origin)
                                    terminal(n,"cached");continue
                                ledger.cache_decision(run,n,decision,key,reason)
                                if decision=="quarantined":
                                    if ctx.settings.cache!="repair":raise IntegrityError("cache entry quarantined: "+str(reason))
                                    repair=True
                            else:
                                ledger.cache_decision(run,n,"retry_bypass",key)
                        else:
                            ledger.cache_decision(run,n,"off" if ctx.settings.cache=="off" else "ineligible")
                        a=ledger.begin_attempt(run,n,refs,seed,ctx.settings.attempt_cap)
                    except Exception as exc:
                        state="resource_refused" if isinstance(exc,ResourceRefused) else "failed"
                        ledger.terminal_without_attempt(run,n,state,bounded_error(exc));terminal(n,state);continue
                    states[n]="running"
                    try:
                        active[n]=_launch(store,ctx,n,refs,seed,a,_worker_target)
                        active[n].cache_key=key;active[n].repair=repair
                    except Exception as exc:
                        if not retry_or_fail(n,a,bounded_error(exc),0.0,{},isinstance(exc,OSError)):terminal(n,"failed")
                if not active:break
                pipes=[a.recv for a in active.values() if not a.pipe_done]
                if pipes:
                    try:wait(pipes,timeout=0.02)
                    except (BrokenPipeError,EOFError):pass  # _message handles each ended channel
                else:time.sleep(0.01)
                for n,a in list(active.items()):
                    if check_cancel():return ledger.finish(run,plan.targets)
                    _message(a)
                    elapsed=time.perf_counter()-a.start
                    if a.process.is_alive() and elapsed<ctx.settings.timeout:continue
                    state="failed"
                    try:
                        if elapsed>=ctx.settings.timeout:
                            ledger.fail(a.attempt,"timed_out","node wall-time exceeded",elapsed,{"pid":a.process.pid,"exit_code":a.process.exitcode})
                            state="timed_out"
                        else:
                            a.process.join()
                            _message(a)
                            msg=a.message
                            meta={"pid":a.process.pid,"exit_code":a.process.exitcode}
                            if a.process.exitcode!=0 or not isinstance(msg,dict):
                                if retry_or_fail(n,a.attempt,"transient worker exit without valid result",elapsed,meta,True):state=None
                            else:
                                meta.update(msg.get("meta",{}))
                                if msg.get("lease")!=a.attempt.lease or msg.get("attempt_id")!=a.attempt.id:
                                    raise IntegrityError("worker result identity mismatch")
                                if msg.get("ok") is True:
                                    outputs=_stage_outputs(a,msg)
                                    ledger.complete(a.attempt,ctx.nodes[n],a.refs,outputs,elapsed,meta,cache_key=a.cache_key,repair=a.repair,fault_hook=_fault_hook)
                                    state="succeeded"
                                else:
                                    state="resource_refused" if msg.get("category")=="resource" else "failed"
                                    ledger.fail(a.attempt,state,msg.get("diagnostic","worker failed"),elapsed,meta)
                    except Exception as exc:
                        state="resource_refused" if isinstance(exc,ResourceRefused) else "failed"
                        ledger.fail(a.attempt,state,bounded_error(exc),elapsed)
                    finally:
                        _dispose(a);del active[n]
                    if state is not None:terminal(n,state)
            if check_cancel():return ledger.finish(run,plan.targets)
            if fail_fast:
                for n in plan.order:
                    if states[n] in ("pending","ready"):
                        ledger.terminal_without_attempt(run,n,"cancelled","fail-fast policy")
                        states[n]="cancelled"
            return ledger.finish(run,plan.targets)
        finally:
            for a in active.values():_dispose(a)
