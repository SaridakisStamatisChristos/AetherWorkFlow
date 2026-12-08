"""Global structural validation and partial typed inference for editable drafts."""
from dataclasses import dataclass
import networkx as nx
import heapq
from .contracts import Workflow,OutputRef
from .registry import REGISTRY,resolve,infer_outputs,required_inputs

@dataclass(frozen=True)
class Diagnostic:
    code: str
    path: str
    message: str
    def document(self):
        return {"code":self.code,"path":self.path,"message":self.message}

class GraphError(ValueError):
    def __init__(self,diagnostics):
        self.diagnostics=tuple(diagnostics)
        super().__init__("; ".join(f"{d.path}: {d.message}" for d in self.diagnostics))

class CycleError(ValueError):
    pass

def stable_topological(nodes,successors):
    """Lexicographic Kahn; node-level edges counted exactly once."""
    degrees={n:0 for n in nodes}
    for n in nodes:
        for v in successors[n]:
            degrees[v]+=1
    ready=[n for n in nodes if degrees[n]==0]
    heapq.heapify(ready)
    order=[]
    while ready:
        n=heapq.heappop(ready)
        order.append(n)
        for v in successors[n]:
            degrees[v]-=1
            if degrees[v]==0:
                heapq.heappush(ready,v)
    if len(order)!=len(degrees):
        raise CycleError("graph has a directed cycle")
    return order

def reach(start,adjacency):
    seen=set(start)
    pending=list(start)
    while pending:
        for v in adjacency[pending.pop()]:
            if v not in seen:
                seen.add(v)
                pending.append(v)
    return seen

@dataclass(frozen=True)
class Selection:
    targets: tuple[tuple[str,str],...]
    order: tuple[str,...]
    bindings: tuple[tuple[str,str,str,str],...]
    def document(self):
        return {"targets":[{"node":n,"port":p} for n,p in self.targets],"order":list(self.order),
                "bindings":[{"from_node":a,"from_port":p,"to_node":b,"to_port":q} for a,p,b,q in self.bindings]}

class GraphIndex:
    def __init__(self,wf):
        self.workflow=Workflow.model_validate(wf.document())
        self.nodes={n.id:n for n in self.workflow.nodes}
        self.specs={}
        self.params={}
        self.incoming={n:{} for n in self.nodes}
        self.predecessors={n:set() for n in self.nodes}
        self.successors={n:set() for n in self.nodes}
        self.output_schemas={}
        self.structural=[]
        self.incomplete=[]
        self.graph=nx.DiGraph()
        self.graph.add_nodes_from(self.nodes)
        for n in self.workflow.nodes:
            try:
                self.specs[n.id],self.params[n.id]=resolve(n)
            except ValueError as exc:
                unknown=n.operation_id not in REGISTRY
                self.structural.append(Diagnostic("unsupported_operation" if unknown else "invalid_parameter",f"nodes.{n.id}."+("operation_id" if unknown else "parameters"),str(exc)))
        seen=set()
        for i,e in enumerate(self.workflow.edges):
            path=f"edges.{i}"
            key=(e.from_node,e.from_port,e.to_node,e.to_port)
            if key in seen:
                self.structural.append(Diagnostic("duplicate_edge",path,"duplicate port binding"))
                continue
            seen.add(key)
            if e.from_node not in self.nodes or e.to_node not in self.nodes:
                self.structural.append(Diagnostic("missing_endpoint",path,"unknown node"))
                continue
            if e.from_node==e.to_node:
                self.structural.append(Diagnostic("self_loop",path,"self connection"))
                continue
            self.graph.add_edge(e.from_node,e.to_node)
            self.predecessors[e.to_node].add(e.from_node)
            self.successors[e.from_node].add(e.to_node)
            if e.from_node not in self.specs or e.to_node not in self.specs:
                continue
            source={p.name:p for p in self.specs[e.from_node].outputs}
            target={p.name:p for p in self.specs[e.to_node].inputs if not p.external}
            if e.from_port not in source or e.to_port not in target:
                self.structural.append(Diagnostic("invalid_port",path,"expected output-to-input named port"))
                continue
            if e.to_port in self.incoming[e.to_node]:
                self.structural.append(Diagnostic("multiple_drivers",path,"input already connected"))
                continue
            a,b=source[e.from_port],target[e.to_port]
            if not set(a.kinds)&set(b.kinds) or (a.dtypes and b.dtypes and not set(a.dtypes)&set(b.dtypes)):
                self.structural.append(Diagnostic("port_type_mismatch",path,"incompatible declared kind/dtype"))
                continue
            self.incoming[e.to_node][e.to_port]=e
        try:
            self.order=stable_topological(self.nodes,self.successors)
        except CycleError:
            cycle=nx.find_cycle(self.graph)
            witness=[cycle[0][0]]+[e[1] for e in cycle]
            self.structural.append(Diagnostic("cycle","edges","directed cycle: "+" -> ".join(witness)))
            self.order=[]
        for n in self.order:
            if n not in self.specs:
                continue
            spec,params=self.specs[n],self.params[n]
            inputs={}
            for port,e in self.incoming[n].items():
                schema=self.output_schemas.get((e.from_node,e.from_port))
                inputs[port]=schema
                if schema is not None:
                    try:
                        next(p for p in spec.inputs if p.name==port).accept(schema)
                    except ValueError as exc:
                        self.structural.append(Diagnostic("port_schema_mismatch",f"nodes.{n}.inputs.{port}",str(exc)))
            for p in sorted(required_inputs(spec,params)-set(inputs)):
                self.incomplete.append(Diagnostic("missing_input",f"nodes.{n}.inputs.{p}","required input is unresolved"))
            try:
                outputs=infer_outputs(spec,params,inputs)
                for port,schema in outputs.items():
                    self.output_schemas[n,port]=schema
            except ValueError as exc:
                self.structural.append(Diagnostic("scientific_contract",f"nodes.{n}.inputs",str(exc)))
        self.targets=[]
        seen_targets=set()
        for i,t in enumerate(self.workflow.targets):
            key=(t.node,t.port)
            if key in seen_targets or t.node not in self.specs or t.port not in {p.name for p in self.specs[t.node].outputs}:
                self.structural.append(Diagnostic("invalid_target",f"targets.{i}","duplicate or unknown output"))
            else:
                self.targets.append(t)
                seen_targets.add(key)

    def select(self,targets=None):
        if self.structural:
            raise GraphError(self.structural)
        requested=self.workflow.targets if targets is None else targets
        chosen=[]
        seen=set()
        for item in requested:
            t=OutputRef.model_validate(item.document() if isinstance(item,OutputRef) else item)
            key=(t.node,t.port)
            if key in seen or t.node not in self.specs or t.port not in {p.name for p in self.specs[t.node].outputs}:
                raise GraphError([Diagnostic("invalid_target","targets","duplicate or unknown selected output")])
            seen.add(key)
            chosen.append(key)
        if len(chosen)>1000:
            raise GraphError([Diagnostic("target_limit","targets","too many selected outputs")])
        if not chosen:
            raise GraphError([Diagnostic("empty_target","targets","select at least one output")])
        closure=reach([n for n,p in chosen],self.predecessors)
        missing=[d for d in self.incomplete if d.path.split(".")[1] in closure]
        if missing:
            raise GraphError(missing)
        order=tuple(n for n in self.order if n in closure)
        bindings=tuple(sorted((e.from_node,e.from_port,e.to_node,e.to_port)
            for n in order for e in self.incoming[n].values()))
        return Selection(tuple(sorted(chosen)),order,bindings)

    def impact(self,nodes):
        if any(n not in self.nodes for n in nodes):
            raise ValueError("unknown changed node")
        return [n for n in self.order if n in reach(nodes,self.successors)]

    def inputs_for(self,node):
        return {p:self.output_schemas.get((e.from_node,e.from_port)) for p,e in self.incoming[node].items()}

    def candidates(self,node,port):
        if node not in self.specs or port not in {p.name for p in self.specs[node].outputs}:
            raise ValueError("unknown source output")
        source=next(p for p in self.specs[node].outputs if p.name==port)
        schema=self.output_schemas.get((node,port))
        result=[]
        for other,spec in sorted(self.specs.items()):
            if other==node or nx.has_path(self.graph,other,node):
                continue
            for target in spec.inputs:
                if target.external or target.name in self.incoming[other] or not set(source.kinds)&set(target.kinds):
                    continue
                if source.dtypes and target.dtypes and not set(source.dtypes)&set(target.dtypes):
                    continue
                try:
                    if schema is not None:target.accept(schema)
                    inputs=self.inputs_for(other)
                    inputs[target.name]=schema
                    infer_outputs(spec,self.params[other],inputs)
                except ValueError:
                    continue
                result.append({"node":other,"port":target.name})
        return result

def validate(wf):
    index=GraphIndex(wf)
    return [d.document() for d in index.structural+index.incomplete]
