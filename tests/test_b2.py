import pytest
import numpy as np
from aetherworkflow import Workflow,Node,Edge,Workspace,Schema
from aetherworkflow.graph import GraphIndex
from aetherworkflow.registry import invoke,Value
from aetherworkflow.artifacts import decode

def arr(id,values,unit="1",quantity_kind="dimensionless",labels=None):
    schema={"kind":"array","dtype":"float64","shape":[len(values)],"unit":unit,"quantity_kind":quantity_kind}
    if labels is not None:
        schema["axes"]=[{"name":"x","labels":labels}]
    return Node(id=id,operation_id="array.literal",parameters={"schema":schema,"values":values})
def edge(a,b,port="values",source="values"):
    return Edge(from_node=a,from_port=source,to_node=b,to_port=port)
def test_two_ports_one_predecessor():
    w=Workflow(nodes=[arr("a",[1.,2.]),Node(id="b",operation_id="array.add")],edges=[edge("a","b","left"),edge("a","b","right")])
    g=GraphIndex(w)
    assert not g.structural and not g.incomplete
    assert g.predecessors["b"]=={"a"} and set(g.incoming["b"])=={"left","right"}

@pytest.mark.parametrize("other",[arr("c",[2.]),arr("c",[2.,3.],"m","length"),arr("c",[2.,3.],labels=["x","y"])])
def test_no_implicit_scientific_conversion(other):
    w=Workflow(nodes=[arr("a",[1.,2.]),other,Node(id="b",operation_id="array.add")],edges=[edge("a","b","left"),edge("c","b","right")])
    assert any(d.code=="scientific_contract" for d in GraphIndex(w).structural)

def test_bad_edges_and_draft():
    a=arr("a",[1.,2.])
    c=arr("c",[2.,3.])
    b=Node(id="b",operation_id="array.scale",parameters={"factor":2})
    for e,code in [(edge("b","b"),"self_loop"),(edge("a","missing"),"missing_endpoint"),(edge("a","b","not_an_input"),"invalid_port")]:
        assert code in {d.code for d in GraphIndex(Workflow(nodes=[a,b],edges=[e])).structural}
    assert "multiple_drivers" in {d.code for d in GraphIndex(Workflow(nodes=[a,b,c],edges=[edge("a","b"),edge("c","b")])).structural}
    g=GraphIndex(Workflow(nodes=[a,b]))
    assert g.incomplete and not g.structural
    assert g.candidates("a","values")==[{"node":"b","port":"values"}]

def test_explicit_transform():
    s=Schema(kind="array",dtype="float64",shape=[2],unit="cm",quantity_kind="length")
    ref,raw=invoke(Node(id="u",operation_id="array.convert",parameters={"target_unit":"m"}),{"values":Value(s,np.array([100.,250.]))})["values"]
    assert ref.schema_.unit=="m"
    np.testing.assert_allclose(decode(ref,raw),[1.,2.5])
    with pytest.raises(ValueError):
        invoke(Node(id="u",operation_id="array.convert",parameters={"target_unit":"s"}),{"values":Value(s,np.array([100.,250.]))})
    with pytest.raises(ValueError):
        invoke(Node(id="c",operation_id="array.cast",parameters={"dtype":"int64"}),{"values":Value(s,np.array([1.5,2.]))})
