import pytest
from aetherworkflow.canonical import loads, canonical, digest
from aetherworkflow.contracts import Workflow, Node, Schema, Layout, Axis

@pytest.mark.parametrize("data", ['{"x":1,"x":2}', '{"x":NaN}', '{"x":1e999}', '['*1000+'0'+']'*1000])
def test_bad_json(data):
    with pytest.raises(ValueError):
        loads(data)

def test_canonical_identity():
    assert canonical({"b":1,"a":-0.0}) == b'{"a":-0.0,"b":1}'
    assert digest(1) != digest(1.0)
    assert digest(-0.0) != digest(0.0)
    x = {"large":9007199254740993,"unicode":"Δ","null":None}
    assert loads(canonical(x)) == x

def test_workflow_identity():
    a = Node(id="a",operation_id="scalar.literal")
    b = Node(id="b",operation_id="scalar.literal")
    w = Workflow(nodes=[a,b])
    assert w.semantic_digest == Workflow(nodes=[b,a],metadata={"label":"changed"}).semantic_digest
    assert w.semantic_digest != Workflow(nodes=[a]).semantic_digest
    assert Layout(node_positions={"a":[1.0,2.0]}).node_positions["a"] == [1,2]
    with pytest.raises(ValueError):
        Workflow(nodes=[a,a])

@pytest.mark.parametrize("shape", [[1000000,2],[-1],[1,2,3], [True]])
def test_shape(shape):
    with pytest.raises(ValueError):
        Schema(kind="array",dtype="float64",shape=shape)

def test_axis():
    with pytest.raises(ValueError):
        Schema(kind="array",dtype="float64",shape=[3],axes=[Axis(name="x",labels=[1,2])])
