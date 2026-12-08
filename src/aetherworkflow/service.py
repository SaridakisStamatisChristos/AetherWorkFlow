"""Shared application boundary. Full compiled execution arrives in Campaign C."""
from dataclasses import dataclass
from .contracts import Workflow,Layout,Node,Schema
from .store import Store
from .capabilities import diagnostic
from .registry import inventory as operation_inventory,resolve,invoke,Value
from .canonical import load,canonical

@dataclass(frozen=True)
class Revision:
    id: str
    parent: str | None
    semantic_digest: str
    layout_digest: str
    workflow: Workflow
    layout: Layout

from .graph import validate,GraphIndex

class Workspace:
    def __init__(self,root,*,initialize=True):
        self.store=Store(root,initialize=initialize)
    @classmethod
    def open(cls,root):
        return cls(root)
    def save(self,wf,layout=None,expected_revision=None):
        return Revision(**self.store.save(wf,layout,expected_revision))
    def revision(self,id):
        return Revision(**self.store.revision(id))
    def restore(self,id,expected_revision):
        return Revision(**self.store.restore(id,expected_revision))
    def validate(self,wf):
        return validate(wf)
    def connection_candidates(self,wf,node,port):
        return GraphIndex(wf).candidates(node,port)
    def compile(self,revision,targets=None,*,settings=None,root_seed=None):
        from .planner import compile_revision
        return compile_revision(self.store,revision,targets,settings=settings,root_seed=root_seed)
    def graph_preview(self,wf):
        g=GraphIndex(wf)
        return {"diagnostics":[d.document() for d in g.structural+g.incomplete],
                "order":g.order,"edges":[e.document() for e in g.workflow.edges],
                "outputs":{n:{p:(s.document() if s is not None else None) for (a,p),s in g.output_schemas.items() if a==n} for n in g.nodes}}
    def run(self,plan,*,workers=None,cache=None):
        from .scheduler import run_parallel
        if workers is not None or cache is not None:
            settings=plan.body["settings"]
            if workers is not None:settings["workers"]=workers
            if cache is not None:settings["cache"]=cache
            plan=self.compile(plan.revision,plan.targets,settings=settings,root_seed=plan.body["root_seed"])
        return run_parallel(self.store,plan)
    def resume(self,run):
        from .planner import Plan
        from .scheduler import run_parallel
        plan=Plan.from_document(self.status(run).document()["plan"])
        return run_parallel(self.store,plan,_resume_run=run)
    def run_sequential(self,plan):
        from .execution import run_sequential
        return run_sequential(self.store,plan)
    def cancel(self,run):
        from .requests import request_cancel
        return request_cancel(self.store,run)
    def status(self,run):
        from .ledger import RunLedger
        return RunLedger(self.store).record(run)
    def compare(self,actual,reference,pairs=None,*,atol=0.0,rtol=0.0):
        from .evidence import compare_runs
        return compare_runs(self.store,self.status(actual),self.status(reference),pairs,atol=atol,rtol=rtol)
    def lineage(self,run,node,port):
        from .evidence import lineage
        return lineage(self.store,self.status(run),node,port)
    def report(self,run):
        from .evidence import report
        return report(self.store,self.status(run))
    def export_bundle(self,run,path,comparison=None):
        from .bundles import export_bundle
        return export_bundle(self.store,self.status(run),path,comparison)
    def import_bundle(self,path):
        from .bundles import rehydrate
        return rehydrate(self.store,path)
    def replay(self,path,*,atol=0.0,rtol=0.0):
        from .bundles import replay
        return replay(self,path,atol=atol,rtol=rtol)
    def operations(self):
        return operation_inventory()
    def read(self,ref):
        return self.store.read(ref)
    def read_array(self,ref):
        import numpy as np
        result=self.read(ref)
        if not isinstance(result,np.ndarray):
            raise ValueError("not an array artifact")
        return result
    def inspect(self,digest):
        ref=self.store.ref(digest)
        self.store.read(ref)
        return ref.document()
    def ingest(self,path):
        return self.store.ingest(path)
    def diagnostic_graph(self,value):
        wf=Workflow(nodes=[Node(id="identity",operation_id="diagnostic.identity",parameters={"value":value})])
        issues=validate(wf)
        if issues:
            raise ValueError(str(issues))
        schema=Schema(kind="text",dtype="utf8")
        source=self.store.put(value,schema,"diagnostic-fixture")
        node=Node(id="identity",operation_id="diagnostic.identity")
        ref,raw=invoke(node,{"value":Value(schema,self.store.read(source))})["value"]
        from .artifacts import decode
        result=self.store.put(decode(ref,raw),schema,"diagnostic-identity")
        return {"workflow":wf.document(),"input":source.document(),"output":result.document(),"value":self.store.read(result)}

def load_workflow(path):
    return Workflow.model_validate(load(path))

def schemas():
    from .contracts import ArtifactRef,PortSpec
    return {c.__name__:c.model_json_schema(by_alias=True) for c in (Workflow,Layout,ArtifactRef,PortSpec)}
