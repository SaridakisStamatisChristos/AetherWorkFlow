import pytest
import networkx as nx
import random
from aetherworkflow import Workflow,Node,Edge,OutputRef
from aetherworkflow.graph import GraphIndex,GraphError,stable_topological,CycleError

def scale(n):
    return Node(id=n,operation_id="array.scale",parameters={"factor":2})
def source(n):
    return Node(id=n,operation_id="array.linspace",parameters={"start":0.0,"stop":2.0,"count":3})
def e(a,b,p="values"):
    return Edge(from_node=a,from_port="values",to_node=b,to_port=p)
def target(n):
    return OutputRef(node=n,port="values")

def test_diamond_and_closure():
    nodes=[source("s"),scale("a"),scale("b"),Node(id="m",operation_id="array.add"),scale("unconnected")]
    edges=[e("s","a"),e("s","b"),e("a","m","left"),e("b","m","right")]
    w=Workflow(nodes=nodes,edges=edges)
    g=GraphIndex(w)
    assert g.select([target("m")]).order==("s","a","b","m")
    assert g.select([target("a")]).order==("s","a")
    assert g.impact(["a"])==["a","m"]
    assert g.select([target("m")])==GraphIndex(Workflow(nodes=list(reversed(nodes)),edges=list(reversed(edges)))).select([target("m")])
    with pytest.raises(GraphError):g.select([])
    with pytest.raises(GraphError):g.select([target("unconnected")])

def test_disconnected_cycle():
    w=Workflow(nodes=[source("s"),scale("a"),scale("b")],edges=[e("a","b"),e("b","a")])
    g=GraphIndex(w)
    cycle=next(d for d in g.structural if d.code=="cycle")
    witness=cycle.message.split(": ",1)[1].split(" -> ")
    assert witness[0]==witness[-1]
    assert all(g.graph.has_edge(a,b) for a,b in zip(witness,witness[1:]))
    with pytest.raises(GraphError):g.select([target("s")])

def test_random_kahn_reference():
    rng=random.Random(713)
    for size in range(1,20):
        nodes=[f"n{i}" for i in range(size)]
        for _ in range(5):
            shuffled=nodes[:];rng.shuffle(shuffled)
            g=nx.DiGraph();g.add_nodes_from(nodes)
            for i,a in enumerate(shuffled):
                for b in shuffled[i+1:]:
                    if rng.random()<0.2:g.add_edge(a,b)
            actual=stable_topological(nodes,{n:set(g.successors(n)) for n in nodes})
            assert actual==list(nx.lexicographical_topological_sort(g))
