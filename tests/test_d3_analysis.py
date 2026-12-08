import cmath,math
import numpy as np
import pytest
from aetherworkflow.registry import invoke,Value
from aetherworkflow.contracts import Node,Schema,Axis
from aetherworkflow.artifacts import decode
from aetherworkflow.seeds import resolved_seed

def op(id,p,i,seed=None):
    return {k:Value(r.schema_,decode(r,b),r,b) for k,(r,b) in invoke(Node(id="n",operation_id=id,parameters=p),i,seed).items()}
def arr(v,axis=None):
    a=np.asarray(v,dtype=np.float64);return Value(Schema(kind="array",dtype="float64",shape=list(a.shape),axes=[axis] if axis else []),a)
def test_stats():
    a=arr([1,2,3,4])
    for ddof,var in [(1,5/3),(0,1.25)]:
        out=op("stats.describe",{"ddof":ddof},{"values":a})
        assert out["mean"].data==2.5 and out["variance"].data==pytest.approx(var)
    with pytest.raises(ValueError):op("stats.describe",{"ddof":1},{"values":arr([1])})
    h=op("stats.histogram",{"edges":[0.,2.,4.]},{"values":a})
    assert h["counts"].data.tolist()==[1,3] and h["edges"].data.tolist()==[0,2,4]
    o=op("stats.ols",{},{"x":arr([0,1,2,3]),"y":arr([1,3,5,7])})
    assert o["slope"].data==pytest.approx(2) and o["intercept"].data==pytest.approx(1) and o["residual"].data<1e-10
    with pytest.raises(ValueError):op("stats.ols",{},{"x":arr([1,1]),"y":arr([2,3])})
@pytest.mark.parametrize("n",[63,64])
def test_fft_direct(n):
    samples=[3*math.cos(2*math.pi*5*j/n)+2+((-1)**j if n%2==0 else 0) for j in range(n)]
    axis=Axis(name="time",unit="s",labels=[j/n for j in range(n)])
    out=op("signal.fft",{},{"values":arr(samples,axis)})
    expected=[]
    for k in range(n//2+1):
        z=sum(v*cmath.exp(-2j*math.pi*k*j/n) for j,v in enumerate(samples))
        expected.append(abs(z)/n*(1 if k==0 or (n%2==0 and k==n//2) else 2))
    assert out["amplitude"].data.tolist()==pytest.approx(expected,abs=1e-12)
    assert out["frequency"].data[5]==pytest.approx(5)
    assert out["amplitude"].data[5]==pytest.approx(3)
    d=out["diagnostic"].data
    assert d["time_energy"]==pytest.approx(sum(v*v for v in samples)) and d["frequency_energy"]==pytest.approx(d["time_energy"])
    with pytest.raises(ValueError):op("signal.fft",{},{"values":arr([1,2,3],Axis(name="time",unit="s",labels=[0.,1.,3.]))})
def test_uniform_and_chart():
    seed=resolved_seed(42,"n","random.uniform")
    a=op("random.uniform",{"count":32},{},seed)["values"]
    b=op("random.uniform",{"count":32},{},seed)["values"]
    assert a.reference==b.reference and np.all((a.data>=0)&(a.data<1))
    with pytest.raises(ValueError):op("random.uniform",{"count":32,"low":2.,"high":1.},{},seed)
    out=op("chart.numeric",{},{"values":a})
    assert out["image"].data.startswith(b"\x89PNG")
    assert out["table"].data["value"].to_pylist()==a.data.tolist()
    assert out["diagnostic"].data["source_semantic_digest"]==a.reference.semantic_digest
