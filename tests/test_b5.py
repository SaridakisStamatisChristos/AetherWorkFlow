import itertools
import json
import random
import subprocess
import sys
import time
import pytest
from aetherworkflow import Workflow,Node,Edge,OutputRef
from aetherworkflow.graph import stable_topological,CycleError,GraphIndex
from aetherworkflow.planner import compile_workflow
from aetherworkflow.canonical import canonical

def oracle_valid(order,edges):
    p={n:i for i,n in enumerate(order)}
    return all(p[a]<p[b] for a,b in edges)
def independent_ancestors(edges,targets):
    closure=set(targets)
    while True:
        nxt=closure|{a for a,b in edges if b in closure}
        if nxt==closure:return closure
        closure=nxt

def test_exhaustive_four_node_graphs():
    nodes=list("abcd")
    possible=[(a,b) for a in nodes for b in nodes if a!=b]
    permutations=list(itertools.permutations(nodes))
    dags=0
    for mask in range(1<<len(possible)):
        edges=[e for i,e in enumerate(possible) if mask>>i&1]
        succ={n:set() for n in nodes}
        for a,b in edges:succ[a].add(b)
        expected=next((p for p in permutations if oracle_valid(p,edges)),None)
        if expected is None:
            with pytest.raises(CycleError):stable_topological(nodes,succ)
        else:
            assert tuple(stable_topological(nodes,succ))==expected
            dags+=1
    assert dags==543

def test_random_typed_dag_and_mutation():
    rng=random.Random(926)
    for _ in range(20):
        nodes=[Node(id=f"n{i:02}",operation_id="scalar.literal",parameters={"value":i}) for i in range(4)]
        edges=[]
        for i in range(4,20):
            name=f"n{i:02}"
            nodes.append(Node(id=name,operation_id="scalar.add"))
            a,b=rng.choices(nodes[:-1],k=2)
            edges.extend(Edge(from_node=x.id,from_port="value",to_node=name,to_port=p) for x,p in [(a,"left"),(b,"right")])
        graph=Workflow(nodes=nodes,edges=edges)
        selected=GraphIndex(graph).select([OutputRef(node="n19",port="value")])
        pairs=[(e.from_node,e.to_node) for e in edges]
        expected=independent_ancestors(pairs,["n19"])
        assert set(selected.order)==expected
        induced=[(a,b) for a,b in pairs if b in expected]
        assert oracle_valid(selected.order,induced)
        assert not oracle_valid(tuple(reversed(selected.order)),induced)
        assert set(selected.order[1:])!=expected

def test_1000_nodes_5000_edges():
    nodes=[Node(id=f"n{i:04}",operation_id="scalar.literal",parameters={"value":i}) for i in range(166)]
    edges=[]
    for i in range(166,999):
        name=f"n{i:04}"
        nodes.append(Node(id=name,operation_id="scalar.sum6"))
        for j,p in enumerate("abcdef"):
            edges.append(Edge(from_node=f"n{i-1-j:04}",from_port="value",to_node=name,to_port=p))
    nodes.append(Node(id="n0999",operation_id="scalar.add"))
    edges.extend([Edge(from_node="n0998",from_port="value",to_node="n0999",to_port="left"),Edge(from_node="n0000",from_port="value",to_node="n0999",to_port="right")])
    assert len(nodes)==1000 and len(edges)==5000
    w=Workflow(nodes=nodes,edges=edges,targets=[OutputRef(node=n.id,port="value") for n in nodes])
    start=time.perf_counter()
    p=compile_workflow(w)
    elapsed=time.perf_counter()-start
    assert len(p.order)==1000
    assert oracle_valid(p.order,[(e.from_node,e.to_node) for e in edges])
    print(f"bounded compiler 1000 nodes / 5000 edges: {elapsed:.6f}s; digest {p.id}")

def test_plan_across_process(tmp_path):
    w=Workflow(nodes=[Node(id="a",operation_id="scalar.literal",parameters={"value":2})],targets=[OutputRef(node="a",port="value")])
    path=tmp_path/"workflow.json";path.write_bytes(canonical(w.document()))
    cmd=[sys.executable,"-m","aetherworkflow.cli","--root",str(tmp_path/"project"),"plan",str(path)]
    a=json.loads(subprocess.check_output(cmd))
    b=json.loads(subprocess.check_output(cmd))
    assert a==b
