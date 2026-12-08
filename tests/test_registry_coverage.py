"""Every production registry operation executes at least one actual success fixture."""
import math
import numpy as np
import pytest
from aetherworkflow.contracts import Node,Schema,Axis
from aetherworkflow.registry import REGISTRY,Value,invoke
from aetherworkflow.artifacts import decode,encode
from aetherworkflow.seeds import resolved_seed

def test_every_registered_operation():
    observed=set()
    def call(op,params=None,inputs=None,seed=None):
        out=invoke(Node(id="n",operation_id=op,parameters=params or {}),inputs or {},seed)
        observed.add(op)
        return {k:Value(r.schema_,decode(r,b),r,b) for k,(r,b) in out.items()}
    def scalar(v,unit="1",kind="dimensionless"):
        return Value(Schema(kind="scalar",dtype="int64" if type(v) is int else "float64",unit=unit,quantity_kind=kind),v)
    def array(v,dtype="float64",unit="1",kind="dimensionless",axes=None):
        a=np.asarray(v,dtype=dtype)
        return Value(Schema(kind="array",dtype=dtype,shape=list(a.shape),unit=unit,quantity_kind=kind,axes=axes or []),a)
    def data(out,port="value"):return out[port].data
    assert data(call("diagnostic.identity",{"value":"Δ"}))=="Δ"
    assert data(call("text.literal",{"value":"Δ"}))=="Δ"
    assert data(call("scalar.literal",{"value":7}))==7
    a=array([1,2],"int64");b=array([3,4],"int64")
    ref,raw=encode(a.data,a.schema)
    source=call("artifact.source",{"ref":ref.document()},{"artifact":Value(a.schema,a.data,ref,raw)})["artifact"]
    assert source.reference==ref
    assert data(call("array.literal",{"schema":a.schema.document(),"values":[1,2]}),"values").tolist()==[1,2]
    assert data(call("array.linspace",{"start":0.,"stop":2.,"count":3}),"values").tolist()==[0,1,2]
    assert data(call("array.scale",{"factor":2},{"values":a}),"values").tolist()==[2,4]
    assert data(call("scalar.convert",{"target_unit":"m"},{"value":scalar(250.,"cm","length")}))==pytest.approx(2.5)
    assert data(call("array.convert",{"target_unit":"m"},{"values":array([100,250],unit="cm",kind="length")}),"values").tolist()==pytest.approx([1.,2.5])
    assert data(call("array.cast",{"dtype":"float64"},{"values":a}),"values").tolist()==[1.,2.]
    labelled=array([1,2],"int64",axes=[Axis(name="x",labels=["a","b"])])
    aligned=call("array.align",{"labels":["b","a"]},{"values":labelled})["values"]
    assert aligned.data.tolist()==[2,1] and aligned.schema.axes[0].labels==["b","a"]
    assert data(call("array.add",inputs={"left":a,"right":b}),"values").tolist()==[4,6]
    assert data(call("array.reshape",{"shape":[1,2]},{"values":a}),"values").tolist()==[[1,2]]
    assert data(call("array.select",{"indices":[1]},{"values":a}),"values").tolist()==[2]
    assert data(call("scalar.add",inputs={"left":scalar(2),"right":scalar(3)}))==5
    assert data(call("scalar.sum6",inputs={p:scalar(i+1) for i,p in enumerate("abcdef")}))==21
    for op in ("random.normal","random.uniform"):
        seed=resolved_seed(42,"n",op)
        x=call(op,{"count":32},seed=seed)["values"]
        y=call(op,{"count":32},seed=seed)["values"]
        assert x.reference==y.reference and x.data.shape==(32,)
        if op=="random.uniform":assert np.all((x.data>=0)&(x.data<1))
    cols=[{"name":"row_id","dtype":"int64"},{"name":"v","dtype":"int64","nullable":True}]
    table=call("table.literal",{"columns":cols,"rows":[[1,10],[2,20]]})["table"]
    csv=call("table.csv",{"columns":cols},{"raw":Value(Schema(kind="raw",dtype="bytes"),b"row_id,v\n1,10\n2,20\n")})["table"]
    assert table.data.equals(csv.data,check_metadata=True)
    assert data(call("table.select",{"row_ids":[2]},{"table":table}),"table")["v"].to_pylist()==[20]
    assert data(call("table.filter",{"column":"row_id","predicate":"ge","value":2},{"table":table}),"table")["v"].to_pylist()==[20]
    assert data(call("table.project",{"columns":["row_id"]},{"table":table}),"table").column_names==["row_id"]
    assert data(call("table.extract",{"column":"v"},{"table":table}),"values").tolist()==[10,20]
    assert data(call("scalar.multiply",inputs={"left":scalar(2),"right":scalar(3)}))==6
    assert data(call("array.multiply",inputs={"left":a,"right":b}),"values").tolist()==[3,8]
    assert data(call("array.reduce",{"axis":0},{"values":a}),"result")==3
    matrix=array([[4,1],[2,3]])
    rhs=call("matrix.matvec",inputs={"matrix":matrix,"vector":array([1,2])})["values"]
    assert rhs.data.tolist()==[6,8]
    solved=call("matrix.solve",inputs={"matrix":matrix,"rhs":rhs})
    assert solved["values"].data.tolist()==pytest.approx([1,2])
    assert solved["residual"].data<=1e-10
    t=array([0,1,2,3],unit="s",kind="time")
    assert data(call("numeric.trapezoid",inputs={"time":t,"values":array([1,3,5,7])}))==pytest.approx(12)
    assert data(call("ode.decay",{"initial":2.,"rate_per_s":.5},{"time":t}),"values").tolist()==pytest.approx([2*math.exp(-.5*i) for i in range(4)],rel=1e-6,abs=1e-8)
    assert data(call("diagnostic.assert",inputs={"actual":a,"reference":a}),"diagnostic")["passed"]
    s=array([1,2,3,4])
    stats=call("stats.describe",{"ddof":1},{"values":s})
    assert stats["mean"].data==2.5 and stats["variance"].data==pytest.approx(5/3)
    assert data(call("stats.histogram",{"edges":[0.,2.,4.]},{"values":s}),"counts").tolist()==[1,3]
    fit=call("stats.ols",inputs={"x":array([0,1,2,3]),"y":array([1,3,5,7])})
    assert fit["intercept"].data==pytest.approx(1) and fit["slope"].data==pytest.approx(2)
    signal=array([3*math.cos(2*math.pi*5*j/64) for j in range(64)],axes=[Axis(name="time",unit="s",labels=[j/64 for j in range(64)])])
    spectrum=call("signal.fft",inputs={"values":signal})
    assert spectrum["frequency"].data[5]==5 and spectrum["amplitude"].data[5]==pytest.approx(3)
    chart=call("chart.numeric",inputs={"values":s})
    assert chart["image"].data.startswith(b"\x89PNG") and chart["table"].data["value"].to_pylist()==[1.,2.,3.,4.]
    assert chart["image"].schema.conventions["source_semantic_digest"]==chart["diagnostic"].data["source_semantic_digest"]
    assert observed==set(REGISTRY)
    print("Registry successful operation coverage",len(observed),sorted(observed))
