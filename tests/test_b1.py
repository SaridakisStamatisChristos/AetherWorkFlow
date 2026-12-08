from dataclasses import replace
import numpy as np
import pytest
from aetherworkflow.contracts import Node,Schema
from aetherworkflow.artifacts import decode
from aetherworkflow.registry import REGISTRY,Value,resolve,invoke,invoke_spec,build_registry,inventory

def test_registered_execution():
    n=Node(id="grid",operation_id="array.linspace",parameters={"start":0.0,"stop":2.0,"count":3})
    ref,raw=invoke(n,{})["values"]
    assert decode(ref,raw).tolist()==[0.,1.,2.]
    scale=Node(id="scale",operation_id="array.scale",parameters={"factor":2})
    q,b=invoke(scale,{"values":Value(ref.schema_,decode(ref,raw))})["values"]
    assert decode(q,b).tolist()==[0.,2.,4.]
    assert [s["id"] for s in inventory()]==sorted(REGISTRY)

def test_unknown_and_extra():
    for op,params in [("fake.code",{}),("scalar.literal",{"value":2,"unexpected":1}),("scalar.literal",{"value":True,"dtype":"int64"})]:
        with pytest.raises(ValueError):
            resolve(Node(id="a",operation_id=op,parameters=params))
    with pytest.raises(ValueError):
        build_registry([REGISTRY["scalar.literal"]]*2)

def test_invalid_output_and_seed():
    spec,p=resolve(Node(id="a",operation_id="scalar.literal",parameters={"value":2}))
    bad=replace(spec,compute=lambda p,i,s:{"value":Value(Schema(kind="scalar",dtype="int64"),True)})
    with pytest.raises(ValueError):
        invoke_spec(bad,p,{})
    with pytest.raises(ValueError):
        invoke_spec(replace(spec,seed_policy="required"),p,{})
    with pytest.raises(ValueError):
        invoke_spec(spec,p,{},seed=3)
