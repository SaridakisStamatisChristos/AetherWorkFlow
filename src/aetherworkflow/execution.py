"""Sequential reference path; controller is sole ledger writer."""
from time import perf_counter
from .contracts import Node,ArtifactRef
from .registry import resolve,invoke,Value
from .artifacts import decode
from .planner import verify_plan,Settings
from .ledger import RunLedger,SUCCESS,bounded_error
from .store import IntegrityError
from .seeds import resolved_seed

class Context:
    def __init__(self,plan):
        self.plan=plan
        body=plan.body
        self.settings=Settings.model_validate(body["settings"])
        graph=body["graph"]
        self.nodes={n["id"]:Node.model_validate({**n,"parameters":body["resolved_parameters"][n["id"]]}) for n in graph["nodes"] if n["id"] in body["resolved_parameters"]}
        self.bindings={n:[] for n in plan.order}
        self.predecessors={n:set() for n in plan.order}
        for e in body["selection"]["bindings"]:
            self.bindings[e["to_node"]].append(e)
            self.predecessors[e["to_node"]].add(e["from_node"])
        self.external=body["external_inputs"]
        self.root_seed=body["root_seed"]

    def seed(self,node):
        spec,_=resolve(self.nodes[node])
        return resolved_seed(self.root_seed,node,spec.id) if spec.seed_policy=="required" else None

    def inputs(self,store,ledger,run,node):
        refs={p:ArtifactRef.model_validate(r) for p,r in self.external.get(node,{}).items()}
        for e in self.bindings[node]:
            upstream=ledger.node(run,e["from_node"])
            if upstream["state"] not in SUCCESS or e["from_port"] not in upstream["outputs"]:
                raise IntegrityError("uncommitted or missing required predecessor output")
            refs[e["to_port"]]=ArtifactRef.model_validate(upstream["outputs"][e["from_port"]])
        for r in refs.values():
            if store.ref(r.semantic_digest)!=r:
                raise IntegrityError("input reference identity mismatch")
            store.read(r)
        return refs

def execute_node(store,node,refs,seed):
    inputs={}
    for port,ref in refs.items():
        raw=store.read_blob(ref.digest,ref.size)
        inputs[port]=Value(ref.schema_,decode(ref,raw),ref,raw)
    return invoke(node,inputs,seed)

def run_sequential(store,plan):
    with store.owner():
        plan=verify_plan(store,plan)
        ctx=Context(plan);ledger=RunLedger(store)
        ledger.recover()
        run=ledger.create(plan,"sequential_reference")
        states={n:"pending" for n in plan.order}
        for n in plan.order:
            bad=[p for p in ctx.predecessors[n] if states[p] not in SUCCESS]
            if bad:
                ledger.terminal_without_attempt(run,n,"blocked","required predecessor failed: "+",".join(sorted(bad)))
                states[n]="blocked";continue
            if ctx.settings.fail_fast and any(s not in SUCCESS|{"pending"} for s in states.values()):
                ledger.terminal_without_attempt(run,n,"cancelled","fail-fast policy")
                states[n]="cancelled";continue
            ledger.ready(run,n,ctx.predecessors[n])
            try:
                refs=ctx.inputs(store,ledger,run,n)
                seed=ctx.seed(n)
                attempt=ledger.begin_attempt(run,n,refs,seed,ctx.settings.attempt_cap)
            except Exception as exc:
                ledger.terminal_without_attempt(run,n,"failed",bounded_error(exc))
                states[n]="failed";continue
            start=perf_counter()
            try:
                outputs=execute_node(store,ctx.nodes[n],refs,seed)
                ledger.complete(attempt,ctx.nodes[n],refs,outputs,perf_counter()-start)
                states[n]="succeeded"
            except Exception as exc:
                ledger.fail(attempt,"failed",bounded_error(exc),perf_counter()-start)
                states[n]="failed"
        return ledger.finish(run,plan.targets)
