import math
import numpy as np
import pytest
from aetherworkflow.registry import invoke,Value
from aetherworkflow.contracts import Node,Schema,Axis
from aetherworkflow.artifacts import decode

def op(id,p,i):
    return {k:Value(r.schema_,decode(r,b)) for k,(r,b) in invoke(Node(id="n",operation_id=id,parameters=p),i).items()}
def arr(v,unit="1",kind="dimensionless",axes=None):
    a=np.asarray(v,dtype=np.float64)
    return Value(Schema(kind="array",dtype="float64",shape=list(a.shape),unit=unit,quantity_kind=kind,axes=axes or []),a)
def scalar(v):
    return Value(Schema(kind="scalar",dtype="int64"),v)
def test_math():
    assert op("scalar.multiply",{},{"left":scalar(5),"right":scalar(4)})["value"].data==20
    a=arr([1,2,3]);b=arr([2,3,4])
    assert op("array.multiply",{},{"left":a,"right":b})["values"].data.tolist()==[2,6,12]
    assert op("array.reduce",{"axis":0},{"values":a})["result"].data==6
    with pytest.raises(ValueError):op("array.multiply",{},{"left":a,"right":arr([1,2])})
    with pytest.raises(ValueError):op("scalar.multiply",{},{"left":scalar(2**62),"right":scalar(4)})
    assert op("diagnostic.assert",{},{"actual":scalar(9007199254740993),"reference":scalar(9007199254740993)})["diagnostic"].data["passed"]
    with pytest.raises(ValueError):op("diagnostic.assert",{"atol":100.0},{"actual":scalar(9007199254740993),"reference":scalar(9007199254740992)})
def test_linear():
    r=Axis(name="row",labels=["r1","r2"]);c=Axis(name="column",labels=["x1","x2"])
    a=arr([[4,1],[2,3]],axes=[r,c]);x=arr([1,2],axes=[c])
    b=op("matrix.matvec",{},{"matrix":a,"vector":x})["values"]
    assert b.data.tolist()==[6,8] and b.schema.axes==[r]
    solved=op("matrix.solve",{},{"matrix":a,"rhs":b})
    assert solved["values"].data.tolist()==pytest.approx([1,2])
    assert solved["values"].schema.axes==[c]
    residual=math.hypot(4*solved["values"].data[0]+solved["values"].data[1]-6,2*solved["values"].data[0]+3*solved["values"].data[1]-8)
    assert solved["residual"].data==pytest.approx(residual,abs=1e-10)
    for matrix in [[[1,2],[2,4]],[[1,0],[0,1e-14]]]:
        with pytest.raises(ValueError):op("matrix.solve",{},{"matrix":arr(matrix),"rhs":arr([1,2])})
def test_integration_ode():
    t=arr([0,1,2,3],"s","time")
    assert op("numeric.trapezoid",{},{"time":t,"values":arr([1,3,5,7])})["value"].data==pytest.approx(12)
    t=arr([0,1,2,3,4],"s","time")
    for rate in [0.,0.5]:
        y=op("ode.decay",{"rate_per_s":rate,"initial":2.},{"time":t})["values"]
        assert y.data.tolist()==pytest.approx([2*math.exp(-rate*x) for x in range(5)],abs=1e-8,rel=1e-6)
    with pytest.raises(ValueError):op("ode.decay",{"rate_per_s":.5,"initial":2.},{"time":arr([0,2,1],"s","time")})
