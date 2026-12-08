"""Shared application boundary. Full compiled execution arrives in Campaign C."""
from dataclasses import dataclass
from .contracts import Workflow,Layout,Node,Schema
from .store import Store
from .capabilities import diagnostic,operation_inventory
from .canonical import load,canonical

@dataclass(frozen=True)
class Revision:
    id: str
    parent: str | None
    semantic_digest: str
    layout_digest: str
    workflow: Workflow
    layout: Layout

def validate(wf):
    wf=Workflow.model_validate(wf.document())
    known={x["id"] for x in operation_inventory()}
    issues=[]
    ids={n.id for n in wf.nodes}
    for n in wf.nodes:
        if n.operation_id not in known:
            issues.append({"code":"unsupported_operation","path":f"nodes.{n.id}.operation_id","message":n.operation_id})
        elif set(n.parameters)!={"value"} or type(n.parameters.get("value")) is not str:
            issues.append({"code":"invalid_parameter","path":f"nodes.{n.id}.parameters","message":"diagnostic identity requires bounded text value"})
        else:
            try:diagnostic(n.parameters["value"])
            except ValueError as exc:issues.append({"code":"invalid_parameter","path":f"nodes.{n.id}.parameters.value","message":str(exc)})
    for i,e in enumerate(wf.edges):
        if e.from_node not in ids or e.to_node not in ids:
            issues.append({"code":"missing_endpoint","path":f"edges.{i}","message":"unknown node"})
        else:
            issues.append({"code":"unsupported_edge","path":f"edges.{i}","message":"diagnostic foundation has no graph wiring yet"})
    return issues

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
        result=self.store.put(diagnostic(self.store.read(source)),schema,"diagnostic-identity")
        return {"workflow":wf.document(),"input":source.document(),"output":result.document(),"value":self.store.read(result)}

def load_workflow(path):
    return Workflow.model_validate(load(path))

def schemas():
    from .contracts import ArtifactRef,PortSpec
    return {c.__name__:c.model_json_schema(by_alias=True) for c in (Workflow,Layout,ArtifactRef,PortSpec)}
