import pytest
import numpy as np
from aetherworkflow.registry import invoke,Value
from aetherworkflow.contracts import Node,Schema
from aetherworkflow.artifacts import decode

def op(id,params,inputs):
    result=invoke(Node(id="n",operation_id=id,parameters=params),inputs)
    return {k:Value(ref.schema_,decode(ref,raw),ref,raw) for k,(ref,raw) in result.items()}
def test_csv_pipeline():
    cols=[{"name":"row_id","dtype":"int64"},{"name":"v","dtype":"int64","nullable":True},{"name":"text","dtype":"utf8"}]
    raw=b"row_id,v,text\n1,10,=1+1\n2,,literal\n3,30,test\n9007199254740993,40,end\n"
    x=op("table.csv",{"columns":cols},{"raw":Value(Schema(kind="raw",dtype="bytes"),raw)})["table"]
    assert x.data["v"].to_pylist()==[10,None,30,40]
    assert x.data["text"][0].as_py()=="=1+1"
    f=op("table.filter",{"column":"row_id","predicate":"ge","value":3},{"table":x})["table"]
    assert f.data["row_id"].to_pylist()==[3,9007199254740993]
    assert f.data["v"].to_pylist()==[30,40]
    z=op("table.select",{"row_ids":[9007199254740993,1]},{"table":x})["table"]
    assert z.data["row_id"].to_pylist()==[1,9007199254740993]
    p=op("table.project",{"columns":["row_id","v"]},{"table":f})["table"]
    a=op("table.extract",{"column":"v"},{"table":p})["values"]
    assert a.data.tolist()==[30,40] and a.schema.axes[0].labels==[3,9007199254740993]
    with pytest.raises(ValueError):op("table.extract",{"column":"v"},{"table":x})
    lit=op("table.literal",{"columns":cols,"rows":[[1,None,"=1+1"]]}, {})["table"]
    assert lit.data["v"].to_pylist()==[None]

def test_array_and_units():
    x=Value(Schema(kind="array",dtype="int64",shape=[4]),np.array([1,2,3,4],dtype=np.int64))
    assert op("array.reshape",{"shape":[2,2]},{"values":x})["values"].data.tolist()==[[1,2],[3,4]]
    assert op("array.select",{"indices":[3,1]},{"values":x})["values"].data.tolist()==[4,2]
    with pytest.raises(ValueError):op("array.reshape",{"shape":[2,3]},{"values":x})
    for src,dst,kind,value,expected in [("cm","m","length",100.,1.),("degC","K","absolute_temperature",0.,273.15),("delta_degC","delta_K","delta_temperature",10.,10.)]:
        v=Value(Schema(kind="scalar",dtype="float64",unit=src,quantity_kind=kind),value)
        assert op("scalar.convert",{"target_unit":dst},{"value":v})["value"].data==pytest.approx(expected)
    with pytest.raises(ValueError):op("scalar.convert",{"target_unit":"K"},{"value":v})
